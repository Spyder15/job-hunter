#!/usr/bin/env python3
"""One-time: renders public/og.png (1200x627 link preview) and public/logo.png from assets/logo.svg."""
from pathlib import Path
from playwright.sync_api import sync_playwright
H = Path(__file__).parent
logo = (H / "assets" / "logo.svg").read_text()
def sized(n): return logo.replace('width="256" height="256"', f'width="{n}" height="{n}"', 1)
card = f"""<html><body style="margin:0;width:1200px;height:627px;font-family:Inter,-apple-system,system-ui,sans-serif;
background:radial-gradient(1200px 600px at 85% -10%,#7c3aed55,transparent),radial-gradient(900px 500px at -10% 110%,#db277744,transparent),#0b1020;color:#fff;display:flex;align-items:center">
<div style="padding:0 80px;display:flex;gap:56px;align-items:center">
 <div style="filter:drop-shadow(0 20px 40px #0008)">{sized(260)}</div>
 <div>
  <div style="font-size:30px;font-weight:600;color:#c4b5fd;letter-spacing:.02em">JOB HUNTER</div>
  <div style="font-size:62px;font-weight:800;line-height:1.08;letter-spacing:-.02em;margin:14px 0 22px">The AI agent that<br>job-hunts while<br>you sleep.</div>
  <div style="font-size:26px;color:#cbd5e1;line-height:1.4">18,000 jobs scanned daily · scored to your resume<br>⚡ one-click auto-fill · <b style="color:#fff">you hit Submit</b></div>
 </div></div></body></html>"""
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1200, "height": 627}); pg.set_content(card); pg.wait_for_timeout(300)
    pg.screenshot(path=str(H / "public" / "og.png"))
    pg = b.new_page(viewport={"width": 512, "height": 512}, device_scale_factor=1)
    pg.set_content(f'<body style="margin:0;background:transparent">{sized(512)}</body>'); pg.wait_for_timeout(200)
    pg.screenshot(path=str(H / "public" / "logo.png"), omit_background=True)
    b.close()
print("ok")
