#!/usr/bin/env python3
"""Local auto-fill server for the Apply Dashboard.

Open http://127.0.0.1:8765 and click "⚡ Auto-fill" on a job. A browser window
opens the company's application form (Greenhouse, Lever, Ashby or any form with
labels) and fills in your details, resume and cover letter. It NEVER clicks
Submit: you check the form and submit it yourself.
"""
import json, os, queue, re, secrets, threading, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
PORT = 8765
TOKEN = secrets.token_hex(16)
RESUME = Path.home() / "Desktop" / "Priyanshu_Mundra_Resume.pdf"
PROFILE_DIR = HERE / ".browser-profile"
TMP = HERE / ".tmp"; TMP.mkdir(exist_ok=True)
jobs_q = queue.Queue()

# ---------- URL normalisation ----------
def greenhouse_slugs():
    return [l.split()[1] for l in (HERE / "companies.txt").read_text().splitlines()
            if l.startswith("gh ")]

def normalise(url):
    """Company career pages with ?gh_jid=... -> the Greenhouse-hosted form."""
    m = re.search(r"gh_jid=(\d+)", url)
    if m and "greenhouse.io" not in url:
        jid, host = m.group(1), re.sub(r"^https?://(www\.)?", "", url).split("/")[0]
        for slug in greenhouse_slugs():
            if slug.split("software")[0][:5] in host:
                try:
                    urllib.request.urlopen(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{jid}", timeout=10)
                    return f"https://job-boards.greenhouse.io/embed/job_app?for={slug}&token={jid}"
                except Exception:
                    pass
    if "jobs.lever.co" in url and not url.rstrip("/").endswith("/apply"):
        return url.rstrip("/") + "/apply"
    if "jobs.ashbyhq.com" in url and "/application" not in url:
        return url.rstrip("/") + "/application"
    return url

# ---------- what to type where ----------
def rules(p, letter):
    full = p.get("Full name", "").strip()
    first, _, last = full.partition(" ")
    why = letter or p.get("Why this company (1 line)", "")
    R = [  # (regex on question text, value). First match wins; empty value = leave for you.
        (r"\bfirst name|given name", first),
        (r"\blast name|surname|family name", last),
        (r"full name|^name\b|^name\s*[*✱]?$|your name", full),
        (r"e-?mail", p.get("Email")),
        (r"phone|mobile|contact number", p.get("Phone")),
        (r"linkedin", p.get("LinkedIn URL")),
        (r"github|website|portfolio", p.get("GitHub / Portfolio")),
        (r"current (location|city)|where are you (located|based)|^location|city", p.get("Current location")),
        (r"current company|current employer|current firm|^company$|organi[sz]ation", p.get("Current company", "")),
        (r"^country", "India"),
        (r"legally authori[sz]ed|right to work|work authori[sz]ation", "Yes"),
        (r"require.*(visa|sponsorship)|sponsorship", "No"),
        (r"(currently or have you previously )?worked for .* (in the past|before|previously)|previously (been )?employed (by|at)", "No"),
        (r"notice period|when can you (start|join)|joining", p.get("Notice period")),
        (r"current (ctc|salary|compensation)", p.get("Current CTC (LPA)")),
        (r"expected|salary expectation|desired (salary|compensation)|ctc", p.get("Expected CTC (LPA)")),
        (r"years of (professional )?experience|total experience|how many years", p.get("Total experience")),
        (r"relocat", p.get("Willing to relocate")),
        (r"primary (backend )?(language|stack)|most proficient", "Python and Node.js (TypeScript)"),
        (r"ai tools|ai coding", "Yes"),
        (r"(led|owned).*(architecture|design)|mentor", "Yes"),
        (r"designing schemas|schema design", "Yes"),
        (r"cover letter|why (do you want|are you interested|join|this)|additional information|anything else", why),
    ]
    return [(re.compile(rx, re.I), v) for rx, v in R]

JS_FIELDS = r"""() => {
  const out = [];
  const q = el => {
    let t = (el.labels && el.labels[0] && el.labels[0].innerText) || el.getAttribute('aria-label') || '';
    for (let n = el.parentElement, i = 0; !t.trim() && n && i < 5; n = n.parentElement, i++) {
      const lab = n.querySelector('label, .application-label, legend, [class*=label], [class*=question]');
      if (lab && !lab.contains(el)) t = lab.innerText;
    }
    return (t || el.placeholder || el.name || '').replace(/\s+/g, ' ').trim().slice(0, 160);
  };
  document.querySelectorAll('input, textarea').forEach((el, i) => {
    if (['hidden','submit','button','checkbox','radio','search'].includes(el.type)) return;
    if (el.name === 'g-recaptcha-response' || el.offsetParent === null && el.type !== 'file') return;
    el.setAttribute('data-af', i);
    out.push({i, type: el.type, tag: el.tagName, q: q(el), empty: !el.value,
              combo: el.getAttribute('role') === 'combobox' || !!el.closest('[class*=select__]'),
              required: el.required || /[*✱]/.test(q(el))});
  });
  return out;
}"""

def fill_frame(frame, p, letter, letter_file):
    filled, todo = [], []
    try:
        fields = frame.evaluate(JS_FIELDS)
    except Exception:
        return filled, todo
    R = rules(p, letter)
    resume_done = False
    for f in fields:
        el = frame.locator(f'[data-af="{f["i"]}"]')
        try:
            if f["type"] == "file":
                ql = f["q"].lower()
                if "cover" in ql and letter_file:
                    el.set_input_files(str(letter_file)); filled.append("Cover letter (file)")
                elif not resume_done and ("resume" in ql or "cv" in ql or "attach" in ql):
                    el.set_input_files(str(RESUME)); resume_done = True; filled.append("Resume")
                continue
            if not f["empty"]:
                continue
            val = next((v for rx, v in R if rx.search(f["q"])), None)
            if not val:
                if f["required"]: todo.append(f["q"])
                continue
            if f["combo"]:
                if re.search(r"location|city", f["q"], re.I):
                    val = val.split(",")[0]          # type just the city, pick the first suggestion
                el.click(); el.fill(val); frame.wait_for_timeout(1800); el.press("Enter")
            else:
                el.fill(val)
            el.evaluate("e => e.style.outline = '2px solid #2e7d32'")
            filled.append(f["q"][:50])
        except Exception:
            todo.append(f["q"])
    try:
        frame.evaluate("""() => document.querySelectorAll('[data-af]').forEach(e => {
            if (!e.value && e.type !== 'file' && (e.required || /[*✱]/.test((e.labels&&e.labels[0]&&e.labels[0].innerText)||'')))
              e.style.outline = '3px solid #f9a825'; })""")
    except Exception:
        pass
    return filled, todo

def worker():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx = None
        while True:
            job = jobs_q.get()
            try:
                if ctx is None:
                    kw = dict(user_data_dir=str(PROFILE_DIR), headless=False, viewport=None,
                              args=["--start-maximized"])
                    if Path("/Applications/Google Chrome.app").exists():
                        kw["channel"] = "chrome"
                    ctx = pw.chromium.launch_persistent_context(**kw)
                url = normalise(job["url"])
                page = ctx.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(4000)
                # Greenhouse/Lever job pages sometimes need an "Apply" click to reveal the form
                for label in ["Apply for this job", "Apply now", "Apply"]:
                    btn = page.get_by_role("button", name=label).or_(page.get_by_role("link", name=label)).first
                    if btn.count() and not page.locator("input[type=file]").count():
                        try: btn.click(timeout=3000); page.wait_for_timeout(2500)
                        except Exception: pass
                        break
                letter_file = None
                if job.get("letter"):
                    letter_file = TMP / "cover_letter.txt"; letter_file.write_text(job["letter"])
                filled, todo = [], []
                for fr in page.frames:
                    a, b = fill_frame(fr, job["profile"], job.get("letter", ""), letter_file)
                    filled += a; todo += b
                note = (f"Auto-fill: {len(filled)} fields filled (green). "
                        + (f"{len(todo)} required fields left for you (yellow). " if todo else "")
                        + "Check everything, then click Submit yourself.")
                page.evaluate("""n => { const d = document.createElement('div');
                    d.textContent = n; d.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:2147483647;' +
                    'background:#1F4E78;color:#fff;font:14px system-ui;padding:10px 16px;text-align:center';
                    document.body.appendChild(d); }""", note)
                job["result"] = {"ok": True, "filled": filled, "todo": todo, "url": url}
            except Exception as e:
                if "closed" in str(e).lower():
                    ctx = None   # you closed the browser; open a fresh one next time
                job["result"] = {"ok": False, "error": str(e)[:300]}
            finally:
                job["done"].set()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/apply.html"):
            html = (HERE / "apply.html").read_text().replace("__AF_TOKEN__", TOKEN)
            return self._send(200, html, "text/html; charset=utf-8")
        self._send(404, "{}")

    def do_POST(self):
        # only the dashboard served from this server may trigger a fill
        if self.path != "/fill" or self.headers.get("Origin") not in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self._send(403, '{"error":"forbidden"}')
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if data.get("token") != TOKEN or not str(data.get("url", "")).startswith("https://"):
            return self._send(403, '{"error":"bad token"}')
        job = {"url": data["url"], "profile": data.get("profile", {}), "letter": data.get("letter", ""),
               "done": threading.Event()}
        jobs_q.put(job)
        job["done"].wait(120)
        self._send(200, json.dumps(job.get("result", {"ok": False, "error": "timeout"})))

if __name__ == "__main__":
    threading.Thread(target=worker, daemon=True).start()
    print(f"Apply Dashboard: http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
