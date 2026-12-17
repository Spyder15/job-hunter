#!/usr/bin/env python3
"""Reads job-alert emails (LinkedIn, Naukri, Foundit, Indeed, Glassdoor, Instahyre, ...)
from your own Gmail over IMAP and merges the jobs into alerts.json.

No scraping of the job sites: it only reads alert emails those sites already send you.
Password: a Gmail *App Password* stored in the macOS Keychain, never in this folder:
  security add-generic-password -a mundrapriyanshu15@gmail.com -s jobhunter-gmail -T /usr/bin/security -w
Run:  python3 gmail_alerts.py [days]     (default: last 3 days)
"""
import email, imaplib, json, re, subprocess, sys
from datetime import datetime
from email.header import decode_header, make_header
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).parent
ALERTS = HERE / "alerts.json"
USER = "mundrapriyanshu15@gmail.com"
SENDERS = ["linkedin.com", "naukri.com", "foundit.in", "monsterindia.com", "indeed.com", "glassdoor.com",
           "glassdoor.co.in", "instahyre.com", "cutshort.io", "wellfound.com", "hirist.tech", "iimjobs.com",
           "apna.co", "shine.com", "timesjobs.com", "himalayas.app", "workindia.in"]

# (source name, regex on the decoded href, canonical link builder)
PATTERNS = [
    ("LinkedIn", re.compile(r"linkedin\.com/(?:comm/)?jobs/view/(\d{6,})"), lambda m: f"https://www.linkedin.com/jobs/view/{m.group(1)}/"),
    ("Naukri", re.compile(r"(naukri\.com/job-listings-[\w-]+?-\d{9,})"), lambda m: f"https://www.{m.group(1)}"),
    ("Foundit", re.compile(r"(?:foundit\.in|monsterindia\.com)/(?:job|seeker/job-details)[^\s\"'<>]*?(\d{7,})"), lambda m: f"https://www.foundit.in/job/{m.group(1)}"),
    ("Indeed", re.compile(r"indeed\.com/[^\s\"'<>]*?jk=([0-9a-f]{16})"), lambda m: f"https://in.indeed.com/viewjob?jk={m.group(1)}"),
    ("Glassdoor", re.compile(r"glassdoor\.[\w.]+/[^\s\"'<>]*?(?:jobListingId|jl)=(\d+)"), lambda m: f"https://www.glassdoor.co.in/partner/jobListing.htm?jobListingId={m.group(1)}"),
    ("Instahyre", re.compile(r"instahyre\.com/job-(\d+)[\w-]*"), lambda m: f"https://www.instahyre.com/job-{m.group(1)}/"),
    ("Wellfound", re.compile(r"wellfound\.com/jobs/(\d+)[\w-]*"), lambda m: f"https://wellfound.com/jobs/{m.group(1)}"),
    ("Cutshort", re.compile(r"cutshort\.io/job/([\w-]+)"), lambda m: f"https://cutshort.io/job/{m.group(1)}"),
    ("Hirist", re.compile(r"hirist\.tech/j/([\w-]+)"), lambda m: f"https://www.hirist.tech/j/{m.group(1)}"),
    ("iimjobs", re.compile(r"iimjobs\.com/j/([\w-]+)"), lambda m: f"https://www.iimjobs.com/j/{m.group(1)}"),
]
NOT_TITLE = re.compile(r"^(view|apply|see|easy apply|save|share|unsubscribe|more|jobs?|details|know more|"
                       r"view job|view all|apply now|see all|search|\W*)$", re.I)

# Fit from the title alone (alert emails rarely carry the description).
HIGH_RE = re.compile(r"\b(ai|llm|gen\s?ai|generative|agent\w*|ml|machine learning|full[\s-]?stack|rag|applied ai)\b", re.I)
ROLE_RE = re.compile(r"\b(software|backend|back[\s-]end|python|node|react|platform|founding|sde|swe|forward deployed|solutions engineer|typescript|mern)\b", re.I)
ENG_RE = re.compile(r"\b(engineer|developer|sde|swe|architect|programmer)\b", re.I)
BAD_RE = re.compile(r"\b(intern|internship|trainee|fresher|principal|director|vp|head|manager|sales|business|"
                    r"analyst|support|android|ios|qa|test|tester|sdet|recruit|hr|marketing|accountant|teacher|"
                    r"salesforce|sap|mainframe|embedded|hardware|co-?founder)\b", re.I)

def fit(title):
    if BAD_RE.search(title) or not ENG_RE.search(title): return "Low"
    if HIGH_RE.search(title): return "High"
    return "Medium" if ROLE_RE.search(title) else "Low"

def password():
    import os
    if os.environ.get("GMAIL_APP_PASSWORD"): return os.environ["GMAIL_APP_PASSWORD"].replace(" ", "")
    try:
        r = subprocess.run(["security", "find-generic-password", "-a", USER, "-s", "jobhunter-gmail", "-w"],
                           capture_output=True, text=True)
    except FileNotFoundError:  # not a Mac (GitHub Actions)
        return None
    return r.stdout.strip() if r.returncode == 0 else None

class Links(HTMLParser):
    """Collects every text chunk in order; anchors remember which chunks belong to them."""
    def __init__(self):
        super().__init__(); self.texts, self.anchors, self.cur = [], [], None
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.cur = {"href": dict(attrs).get("href") or "", "start": len(self.texts)}
        elif tag in ("br", "p", "div", "td", "tr", "li") and self.cur is None:
            self.texts.append("\n")
    def handle_endtag(self, tag):
        if tag == "a" and self.cur is not None:
            self.cur["end"] = len(self.texts); self.anchors.append(self.cur); self.cur = None
    def handle_data(self, data):
        t = re.sub(r"\s+", " ", data).strip()
        if t: self.texts.append(t)

def deep_unquote(u):
    for _ in range(4):
        n = unquote(unescape(u))
        if n == u: break
        u = n
    return u

def parse_html(html):
    p = Links()
    try: p.feed(html)
    except Exception: pass
    jobs = {}
    for a in p.anchors:
        href = deep_unquote(a["href"])
        for src, rx, mk in PATTERNS:
            m = rx.search(href)
            if not m: continue
            link = mk(m)
            text = " ".join(t for t in p.texts[a["start"]:a["end"]] if t != "\n").strip()
            j = jobs.setdefault(link, {"link": link, "via": f"{src} alert", "title": "", "after": []})
            if text and not NOT_TITLE.match(text) and 4 < len(text) < 120 and len(text) > len(j["title"]):
                j["title"] = text
                # The lines right after the title are usually "Company · Location" or "Company", "Location".
                after = [t for t in p.texts[a["end"]:a["end"] + 8] if t != "\n" and not NOT_TITLE.match(t)]
                j["after"] = after[:3]
            break
    out = []
    for j in jobs.values():
        if not j["title"]: continue
        after = j.pop("after")
        company, location = "", ""
        if after:
            parts = re.split(r"\s+[·•|]\s+", after[0])
            company = parts[0]
            location = parts[1] if len(parts) > 1 else (after[1] if len(after) > 1 else "")
        if re.search(r"[{};]|@media", company): company = ""
        j.update(company=company[:60], location=location[:60])
        out.append(tidy(j))
    return out

def tidy(j):
    """Glassdoor packs 'Company 3.7 ★ Title City ₹5L - ₹10L' into one link text."""
    m = re.match(r"(.+?)\s+\d\.\d\s*★\s*(.+)", j["title"])
    if m:
        j["company"], rest = m.group(1).strip(), m.group(2)
        j["title"] = re.split(r"\s+₹", rest)[0].strip()
    j["title"] = re.split(r"\s+₹", j["title"])[0].strip()
    if re.search(r"[{};]|@media", j.get("company", "")): j["company"] = ""
    return j

def body_html(msg):
    html, text = None, None
    for part in msg.walk():
        ct = part.get_content_type()
        if ct not in ("text/html", "text/plain") or part.get("Content-Disposition", "").startswith("attachment"): continue
        try: s = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
        except Exception: continue
        if ct == "text/html" and html is None: html = s
        if ct == "text/plain" and text is None: text = s
    if html is None and text:  # plain-text alerts: turn bare URLs into anchors
        html = re.sub(r"(https?://\S+)", r'<a href="\1">\1</a>', text)
    return html or ""

def main(days=3):
    pw = password()
    if not pw:
        print("gmail_alerts: no App Password in Keychain (service 'jobhunter-gmail'), skipping", file=sys.stderr)
        return 0
    M = imaplib.IMAP4_SSL("imap.gmail.com")
    M.login(USER, pw)
    M.select('"[Gmail]/All Mail"', readonly=True)
    query = f'newer_than:{days}d {{{" ".join("from:" + s for s in SENDERS)}}} -category:social'
    typ, data = M.uid("SEARCH", "X-GM-RAW", '"' + query.replace('"', "") + '"')
    uids = data[0].split() if typ == "OK" and data and data[0] else []
    found = []
    for uid in uids[-300:]:
        typ, d = M.uid("FETCH", uid, "(X-GM-THRID RFC822)")
        if typ != "OK" or not d or not isinstance(d[0], tuple): continue
        thrid = re.search(rb"X-GM-THRID (\d+)", d[0][0])
        msg = email.message_from_bytes(d[0][1])
        subject = str(make_header(decode_header(msg.get("Subject", ""))))
        sender = str(make_header(decode_header(msg.get("From", ""))))
        try: date = parsedate_to_datetime(msg["Date"]).strftime("%Y-%m-%d")
        except Exception: date = datetime.now().strftime("%Y-%m-%d")
        jobs = parse_html(body_html(msg))
        for j in jobs:
            j.update(date=date, fit=fit(j["title"]), exp="")
        if not jobs and thrid and re.search(r"job|opening|hiring|role|vacanc|position", subject, re.I):
            # Links hidden behind trackers: point to the email itself.
            src = next((s.split(".")[0].title() for s in SENDERS if s in sender.lower()), "Email")
            jobs = [dict(link=f"https://mail.google.com/mail/?authuser={USER}#all/{int(thrid.group(1)):x}",
                         via=f"{src} email", title=subject[:110], company="", location="", date=date,
                         fit=fit(subject), exp="", note="Email kholo, wahan apply link hai")]
        found += jobs
    M.logout()

    old = json.loads(ALERTS.read_text()) if ALERTS.exists() else []
    have = {a["link"] for a in old}
    have_titles = {(a.get("company", "").lower(), a.get("title", "").lower()) for a in old}
    new = []
    for j in found:
        key = (j["company"].lower(), j["title"].lower())
        if j["link"] in have or (j["company"] and key in have_titles): continue
        have.add(j["link"]); have_titles.add(key); new.append(j)
    ALERTS.write_text(json.dumps(old + new, indent=1, ensure_ascii=False))
    hi = sum(1 for j in new if j["fit"] == "High")
    print(f"gmail_alerts: {len(uids)} alert emails, {len(found)} jobs, {len(new)} new ({hi} High) -> alerts.json", file=sys.stderr)
    return len(new)

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
