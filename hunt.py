#!/usr/bin/env python3
"""Job hunter: pulls openings from public job-board APIs, keeps India/remote-India
roles that fit the resume, scores them, and writes jobs.xlsx.

Sources (all official public APIs meant for listing jobs):
  - Greenhouse, Lever, Ashby company boards (companies.txt)
  - Himalayas remote jobs API
Run:  python3 hunt.py
"""
import json, re, sys, time, warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

warnings.filterwarnings("ignore")
import requests
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = Path(__file__).parent
OUT = HERE / "jobs.xlsx"
UA = {"User-Agent": "job-hunter/1.0"}

# ---------- what we want ----------
ROLE_RE = re.compile(
    r"\b(software|full[\s-]?stack|backend|back[\s-]end|ai|ml|machine learning|llm|genai|"
    r"gen ai|applied|platform|python|node|react|founding|sde|swe|forward deployed|"
    r"solutions engineer|agent)\b", re.I)
ENGINEER_RE = re.compile(r"\b(engineer|developer|sde|swe|architect)\b", re.I)
EXCLUDE_RE = re.compile(
    r"\b(intern|internship|trainee|apprentice|principal|director|vp|head of|manager|"
    r"staff|distinguished|android|ios|embedded|firmware|hardware|sales|account exec|"
    r"recruit|qa|test engineer|sdet|security analyst|network|salesforce|sap|mainframe|"
    r"intern)\b", re.I)
INDIA_RE = re.compile(
    r"india|bengaluru|bangalore|mumbai|pune|hyderabad|delhi|gurgaon|gurugram|noida|"
    r"chennai|kolkata|ahmedabad|jaipur|kochi|chandigarh|indore|apac|asia", re.I)
REMOTE_GLOBAL_RE = re.compile(r"remote.*(anywhere|worldwide|global)|^remote$|anywhere", re.I)

SKILLS = {  # keyword -> weight, matched against title + description
    "llm": 6, "genai": 5, "generative ai": 5, "rag": 5, "retrieval": 3, "agent": 4,
    "agentic": 5, "langchain": 4, "llamaindex": 4, "langgraph": 4, "openai": 4,
    "anthropic": 4, "claude": 3, "prompt": 3, "vector": 3, "embedding": 3,
    "pinecone": 3, "mcp": 3, "python": 4, "fastapi": 3, "node": 3, "nestjs": 3,
    "express": 2, "typescript": 3, "react": 3, "next.js": 3, "nextjs": 3,
    "full stack": 4, "full-stack": 4, "fullstack": 4, "backend": 3, "microservice": 2,
    "mongodb": 2, "postgres": 2, "sql": 1, "redis": 2, "aws": 2, "gcp": 2,
    "google cloud": 2, "docker": 2, "kubernetes": 1, "event-driven": 2, "kafka": 1,
    "fintech": 1, "payments": 1,
}

def clean(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()

def get(url, **kw):
    try:
        r = requests.get(url, headers=UA, timeout=25, **kw)
        return r.json() if r.ok else None
    except Exception:
        return None

# ---------- sources ----------
def greenhouse(slug):
    d = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", params={"content": "true"})
    for j in (d or {}).get("jobs", []):
        import html as h
        yield dict(company=slug, title=j["title"], location=(j.get("location") or {}).get("name", ""),
                   url=j["absolute_url"], posted=j.get("updated_at", "")[:10],
                   desc=clean(h.unescape(j.get("content", ""))), source="Greenhouse")

def lever(slug):
    d = get(f"https://api.lever.co/v0/postings/{slug}", params={"mode": "json"})
    for j in d if isinstance(d, list) else []:
        cat = j.get("categories") or {}
        loc = ", ".join(cat.get("allLocations") or [cat.get("location", "")])
        ts = j.get("createdAt")
        yield dict(company=slug, title=j["text"], location=f"{loc} {j.get('workplaceType','')}".strip(),
                   url=j["hostedUrl"], posted=datetime.fromtimestamp(ts/1000, timezone.utc).strftime("%Y-%m-%d") if ts else "",
                   desc=clean(j.get("descriptionPlain", "") + " " + j.get("additionalPlain", "")), source="Lever")

def ashby(slug):
    d = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    for j in (d or {}).get("jobs", []):
        locs = [j.get("location", "")] + [s.get("location", "") for s in j.get("secondaryLocations") or []]
        if j.get("isRemote"): locs.append("Remote")
        yield dict(company=slug, title=j["title"], location=", ".join(filter(None, locs)),
                   url=j.get("jobUrl", ""), posted=(j.get("publishedAt") or "")[:10],
                   desc=clean(j.get("descriptionPlain") or j.get("descriptionHtml", "")), source="Ashby")

def himalayas():
    out, offset = [], 0
    while offset < 1000:
        d = get("https://himalayas.app/jobs/api", params={"limit": 20, "offset": offset})
        jobs = (d or {}).get("jobs", [])
        if not jobs: break
        for j in jobs:
            restr = j.get("locationRestrictions") or []
            loc = ", ".join(restr) if restr else "Remote (worldwide)"
            pub = j.get("pubDate")
            out.append(dict(company=j.get("companyName", ""), title=j.get("title", ""), location=loc,
                            url=j.get("applicationLink") or j.get("guid", ""),
                            posted=datetime.fromtimestamp(pub, timezone.utc).strftime("%Y-%m-%d") if isinstance(pub, (int, float)) else str(pub or "")[:10],
                            desc=clean(j.get("description", "") + " " + j.get("excerpt", "")), source="Himalayas"))
        offset += 20
        time.sleep(0.3)
    return out

# ---------- filter + score ----------
def keep(j):
    t, loc = j["title"], j["location"]
    if not (ENGINEER_RE.search(t) and ROLE_RE.search(t)) or EXCLUDE_RE.search(t):
        return False
    return bool(INDIA_RE.search(loc) or REMOTE_GLOBAL_RE.search(loc.strip()))

def score(j):
    text = f"{j['title']} {j['title']} {j['desc']}".lower()
    s = sum(w for k, w in SKILLS.items() if re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", text))
    t = j["title"].lower()
    if re.search(r"\b(ai|llm|genai|ml|agent|applied)\b", t): s += 10
    if re.search(r"full[\s-]?stack", t): s += 8
    if re.search(r"senior|sde[\s-]?(2|ii|3)|lead", t): s += 4
    if INDIA_RE.search(j["location"]): s += 3
    d = j["desc"].lower()
    # required experience: "8+ years", "5-8 years", "minimum 6 years" -> lower bound
    req = [int(a) for a in re.findall(r"(\d{1,2})\s*(?:\+|plus)?\s*(?:[-\u2013to]+\s*\d{1,2}\s*)?\+?\s*years?(?:\s+of)?(?:\s+\w+){0,4}\s+experience", d)]
    req = [r for r in req if 2 <= r <= 15]
    if req:
        need = max(req)
        if need >= 8: s -= 25
        elif need >= 7: s -= 12
        elif need <= 6: s += 5
    for k, w in {"terraform": -6, "scala": -4, "spark": -3, "java ": -3, "pre-sales": -8,
                 "customer-facing": -4, "graduate degree": -5, "salesforce": -3, "ipaas": -4}.items():
        if k in d: s += w
    hits = [k for k in SKILLS if re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", text)]
    return s, ", ".join(hits[:10])

# ---------- output (keeps your Status/Notes across runs) ----------
COLS = ["Score", "Company", "Title", "Location", "Posted", "Source", "Matched skills", "Apply link", "Status", "Notes", "First seen"]

def load_existing():
    if not OUT.exists(): return {}
    ws = load_workbook(OUT).active
    hdr = [c.value for c in ws[1]]
    return {r[hdr.index("Apply link")]: dict(zip(hdr, r)) for r in ws.iter_rows(min_row=2, values_only=True) if r[0] is not None}

def write(rows):
    old = load_existing()
    today = datetime.now().strftime("%Y-%m-%d")
    wb = Workbook(); ws = wb.active; ws.title = "Jobs"
    ws.append(COLS)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F4E78")
    seen = set()
    for j in rows:
        prev = old.get(j["url"], {})
        seen.add(j["url"])
        ws.append([j["score"], j["company"], j["title"], j["location"], j["posted"], j["source"], j["hits"],
                   j["url"], prev.get("Status") or "To apply", prev.get("Notes") or "", prev.get("First seen") or today])
    for url, prev in old.items():   # keep rows you've already worked on even if the job closed
        if url not in seen and (prev.get("Status") or "To apply") != "To apply":
            ws.append([prev.get(c) for c in COLS])
    for i, w in enumerate([7, 18, 48, 30, 11, 11, 45, 60, 12, 30, 11], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    add_alerts_sheet(wb)
    wb.save(OUT)
    return len([r for r in rows if r["url"] not in old])

ALERT_COLS = ["Fit", "Company", "Title", "Location", "Experience", "Found via", "Date", "Link", "Status", "Notes"]

def add_alerts_sheet(wb):
    """Jobs pulled from Gmail job-alert emails live in alerts.json (Claude updates it).
    Status/Notes you type in the 'Email alerts' sheet are kept across runs."""
    f = HERE / "alerts.json"
    if not f.exists(): return
    old = {}
    if OUT.exists():
        owb = load_workbook(OUT)
        if "Email alerts" in owb.sheetnames:
            ows = owb["Email alerts"]; hdr = [c.value for c in ows[1]]
            old = {r[hdr.index("Link")]: dict(zip(hdr, r)) for r in ows.iter_rows(min_row=2, values_only=True) if r[0]}
    ws = wb.create_sheet("Email alerts")
    ws.append(ALERT_COLS)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="7B2C2C")
    order = {"High": 0, "Medium": 1, "Low": 2}
    for a in sorted(json.loads(f.read_text()), key=lambda a: (order.get(a["fit"], 3), a["date"])):
        prev = old.get(a["link"], {})
        ws.append([a["fit"], a["company"], a["title"], a["location"], a.get("exp", ""), a["via"], a["date"],
                   a["link"], prev.get("Status") or "To apply", prev.get("Notes") or a.get("note", "")])
    for i, w in enumerate([8, 26, 45, 24, 11, 18, 11, 60, 12, 40], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions

def main():
    try:
        import gmail_alerts
        alerts_new = gmail_alerts.main(3)
    except Exception as e:
        print(f"gmail_alerts failed: {e}", file=sys.stderr); alerts_new = 0
    boards = [l.split() for l in (HERE / "companies.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
    import sources_extra as X
    fns = {"gh": greenhouse, "lv": lever, "ab": ashby, "wk": X.workable, "sr": X.smartrecruiters}
    def run(b):
        kind, slug = b[0], b[1]
        try: return list(fns[kind](slug))
        except Exception: return []
    with ThreadPoolExecutor(12) as ex:
        results = list(ex.map(run, boards))
    jobs = [j for r in results for j in r]
    print(f"Company boards: {sum(1 for r in results if r)}/{len(boards)} live, {len(jobs)} jobs", file=sys.stderr)
    h = himalayas(); print(f"Himalayas: {len(h)} jobs", file=sys.stderr)
    jobs += h
    for name, fn in X.FEEDS:
        try: got = fn()
        except Exception as e: got = []; print(f"{name} failed: {e}", file=sys.stderr)
        print(f"{name}: {len(got)} jobs", file=sys.stderr); jobs += got
    picked, seen = [], set()
    for j in jobs:
        key = (j["company"].lower(), j["title"].lower())
        if key in seen or not keep(j): continue
        seen.add(key)
        j["score"], j["hits"] = score(j)
        picked.append(j)
    picked.sort(key=lambda j: -j["score"])
    new = write(picked)
    print(f"Matched {len(picked)} roles ({new} new) -> {OUT}", file=sys.stderr)
    import subprocess
    if sys.platform == "darwin": subprocess.run(["osascript", "-e", f'display notification "{new} nayi company jobs + {alerts_new} LinkedIn/Naukri/Foundit alerts" with title "Job Hunter"'], check=False)
    for j in picked[:25]:
        print(f"{j['score']:>3}  {j['company'][:18]:<18} {j['title'][:55]:<55} {j['location'][:30]}")

if __name__ == "__main__":
    main()
    import subprocess
    subprocess.run([sys.executable, str(HERE / "make_dashboard.py")], check=False)  # refresh apply.html
