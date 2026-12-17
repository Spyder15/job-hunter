#!/usr/bin/env python3
"""Builds apply.html: a local apply dashboard from jobs.xlsx, alerts.json and cover_letters.md."""
import json, re, html
from pathlib import Path
from openpyxl import load_workbook
H = Path(__file__).parent

# cover letters keyed by link
letters = {}
for block in (H / "cover_letters.md").read_text().split("\n---\n"):
    m = re.search(r"^## \d+\. (.+?)\n(https?://\S+)\n\n(.*)", block.strip(), re.S)
    if m:
        head = m.group(1)
        fit = "⭐ Top 10 · stretch" if "⚠️" in head else "⭐ Top 10 · strong fit"
        head = re.sub(r"\s*(✅|⚠️.*)$", "", head)
        letters[m.group(2)] = (head, m.group(3).strip(), fit)

jobs = []
for link, (head, body, fit) in letters.items():
    jobs.append(dict(title=head, link=link, fit=fit, via="Company site", letter=body))
for a in sorted(json.loads((H / "alerts.json").read_text()), key=lambda a: a.get("date", ""), reverse=True):
    if a["fit"] in ("High", "Medium"):
        jobs.append(dict(title=f'{a["company"]}: {a["title"]} ({a["location"] or "?"})', link=a["link"],
                         fit=a["fit"], via=a["via"], letter="", note=a.get("note", "")))
ws = load_workbook(H / "jobs.xlsx")["Jobs"]
seen = {j["link"] for j in jobs}
for r in list(ws.iter_rows(min_row=2, values_only=True))[:40]:
    if r[7] not in seen and r[8] == "To apply":
        jobs.append(dict(title=f"{r[1]}: {r[2]} ({r[3]})", link=r[7], fit=f"Score {r[0]}", via=r[5], letter=""))

data = json.dumps(jobs)
page = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Apply Dashboard</title>
<style>
body{font:14px/1.5 -apple-system,system-ui,sans-serif;margin:0;background:#f5f6f8;color:#1d1f23}
header{background:#1F4E78;color:#fff;padding:16px 24px;position:sticky;top:0;z-index:2;display:flex;gap:24px;align-items:center}
header h1{font-size:18px;margin:0}#count{opacity:.85}
main{display:grid;grid-template-columns:340px 1fr;gap:20px;padding:20px 24px;max-width:1400px;margin:auto}
.card{background:#fff;border-radius:10px;padding:16px;box-shadow:0 1px 3px #0001;margin-bottom:12px}
.card h3{margin:0 0 6px;font-size:15px}.meta{color:#666;font-size:12px;margin-bottom:10px}
.done{opacity:.45}.done h3{text-decoration:line-through}
button,a.btn{font:inherit;font-size:13px;border:0;border-radius:6px;padding:6px 12px;cursor:pointer;text-decoration:none;display:inline-block;margin:2px 4px 2px 0}
.primary{background:#1F4E78;color:#fff}.ghost{background:#e8edf3;color:#1F4E78}.ok{background:#2e7d32;color:#fff}
aside .card{position:sticky;top:76px}label{display:block;font-size:12px;color:#555;margin-top:8px}
input{width:100%;box-sizing:border-box;padding:6px 8px;border:1px solid #ccd;border-radius:6px;font:inherit}
.row{display:flex;align-items:center;gap:6px}.row input{flex:1}.row button{padding:6px 8px}
details{margin-top:8px}pre{white-space:pre-wrap;font:13px/1.55 inherit;background:#fafbfc;border:1px solid #eee;padding:10px;border-radius:6px}
.tag{font-size:11px;padding:2px 8px;border-radius:10px;background:#eef;color:#335;margin-left:6px}
.toast{position:fixed;bottom:20px;right:20px;background:#222;color:#fff;padding:8px 14px;border-radius:6px;display:none}
</style></head><body>
<header><h1>Apply Dashboard</h1><span style="opacity:.8;font-size:12px">Updated __UPD__</span><span id="count"></span><span style="opacity:.8;font-size:12px">⚡ Auto-fill form bhar deta hai, Submit tu khud dabata hai. Submit ke baad yahan mark kar.</span></header>
<main><aside><div class="card"><h3>Meri details (form mein copy-paste)</h3>
<div class="meta">Ek baar bhar de. Yeh sirf isi browser mein save hoti hain.</div><div id="fields"></div></div></aside>
<section id="list"></section></main><div class="toast" id="t">Copied ✓</div>
<script>
const JOBS = __DATA__;
const F = [["Full name","Priyanshu Mundra"],["Email","mundrapriyanshu15@gmail.com"],["Phone","+91-9211370774"],
 ["LinkedIn URL",""],["GitHub / Portfolio",""],["Current location",""],["Current company","Montmaxreality"],["Total experience","4+ years"],
 ["Current CTC (LPA)",""],["Expected CTC (LPA)",""],["Notice period",""],["Willing to relocate","Yes"],
 ["Why this company (1 line)","I build production LLM, RAG and agent features end to end, and this role is that work at a bigger scale."]];
const st = JSON.parse(localStorage.getItem("applyState")||"{}"); st.f ||= {}; st.done ||= {};
const save = () => localStorage.setItem("applyState", JSON.stringify(st));
const toast = () => { const t=document.getElementById("t"); t.style.display="block"; setTimeout(()=>t.style.display="none",900); };
const copy = s => navigator.clipboard.writeText(s).then(toast);
document.getElementById("fields").innerHTML = F.map(([k,d],i)=>`<label>${k}</label><div class="row">
 <input data-k="${k}" value="${(st.f[k]??d).replace(/"/g,'&quot;')}"><button class="ghost" data-c="${i}">Copy</button></div>`).join("");
document.querySelectorAll("#fields input").forEach(el=>el.oninput=()=>{st.f[el.dataset.k]=el.value;save();});
document.querySelectorAll("#fields button").forEach(b=>b.onclick=()=>copy(b.previousElementSibling.value));
const TOKEN="__AF_TOKEN__", SERVED=/^(127\.0\.0\.1|localhost)$/.test(location.hostname);
const AF = u => SERVED && /greenhouse\.io|gh_jid=|lever\.co|ashbyhq\.com/.test(u);
async function autofill(i, b){
 const j=JOBS[i], profile={}; F.forEach(([k,d])=>profile[k]=st.f[k]??d);
 b.disabled=true; b.textContent="⏳ Form khul raha hai…";
 try{ const r=await (await fetch("/fill",{method:"POST",headers:{"Content-Type":"application/json"},
       body:JSON.stringify({token:TOKEN,url:j.link,profile,letter:j.letter||""})})).json();
   b.textContent = r.ok ? `✓ ${r.filled.length} fields bhare` + (r.todo.length?`, ${r.todo.length} tu bhar`:"") + ". Browser mein check karke Submit kar" : "✗ "+(r.error||"error");
 }catch(e){ b.textContent="✗ Server band hai"; }
 b.disabled=false;
}
function render(){
 const L=document.getElementById("list"); let n=0;
 L.innerHTML = JOBS.map((j,i)=>{ const d=st.done[j.link]; if(d) n++;
  return `<div class="card ${d?'done':''}"><h3>${j.title}<span class="tag">${j.fit}</span></h3>
  <div class="meta">${j.via}${j.note? " · "+j.note:""}</div>
  ${AF(j.link)?`<button class="primary" data-a="${i}">⚡ Auto-fill form</button>`:""}
  <a class="btn ${AF(j.link)?'ghost':'primary'}" href="${j.link}" target="_blank">Open ↗</a>
  ${j.letter?`<button class="ghost" data-l="${i}">Copy cover letter</button>`:""}
  <button class="${d?'ghost':'ok'}" data-d="${i}">${d?'Undo (abhi apply nahi kiya)':'Maine site pe submit kar diya'}</button>
  ${j.letter?`<details><summary>Cover letter dekh</summary><pre>${j.letter.replace(/</g,'&lt;')}</pre></details>`:""}</div>`}).join("");
 document.getElementById("count").textContent = `${n} / ${JOBS.length} submitted (tere mark kiye hue)`;
 L.querySelectorAll("[data-a]").forEach(b=>b.onclick=()=>autofill(b.dataset.a,b));
 L.querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>copy(JOBS[b.dataset.l].letter));
 L.querySelectorAll("[data-d]").forEach(b=>b.onclick=()=>{const k=JOBS[b.dataset.d].link; st.done[k]?delete st.done[k]:st.done[k]=new Date().toISOString().slice(0,10); save(); render();});
}
render();
</script></body></html>"""
import os
from datetime import datetime, timedelta, timezone
upd = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %I:%M %p IST")
(H / "apply.html").write_text(page.replace("__DATA__", data).replace("__UPD__", upd))
# Public copy for Vercel: no phone/email/company prefilled, no Gmail address in links.
web = page.replace("__UPD__", upd).replace("__DATA__", re.sub(r" \\u00b7 \+91-9211370774 \\u00b7 mundrapriyanshu15@gmail\.com", "", re.sub(r"authuser=[^#\"]+", "authuser=0", data)))
for k, v in [('"Priyanshu Mundra"', '""'), ('"mundrapriyanshu15@gmail.com"', '""'), ('"+91-9211370774"', '""'), ('"Montmaxreality"', '""')]:
    web = web.replace(k, v, 1)
web = web.replace("⚡ Auto-fill form bhar deta hai", "⚡ Auto-fill sirf Mac pe (start.command) chalta hai; yahan Open ↗ se apply kar")
(H / "public").mkdir(exist_ok=True)
(H / "public" / "index.html").write_text(web)
print(len(jobs), "jobs,", sum(1 for j in jobs if j["letter"]), "with cover letters")
