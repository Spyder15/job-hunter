#!/usr/bin/env python3
"""Builds the apply dashboard from jobs.xlsx, alerts.json and cover_letters.md.

  apply.html          Mac version (served by autofill_server.py, has ⚡ Auto-fill)
  public/index.html   website version for Vercel (no phone/email prefilled, no Gmail address in links)
"""
import json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from openpyxl import load_workbook

H = Path(__file__).parent
IST = timezone(timedelta(hours=5, minutes=30))
now = datetime.now(IST)
today = now.strftime("%Y-%m-%d")
recent = (now - timedelta(days=2)).strftime("%Y-%m-%d")

def split_head(head):
    """'MongoDB: Software Engineer 3 (Gurugram)' -> company, role, location"""
    m = re.match(r"^(.+?):\s*(.+?)(?:\s*\(([^()]*)\))?$", head.strip())
    return (m.group(1), m.group(2), m.group(3) or "") if m else ("", head, "")

jobs = []
# 1) Top 10 with cover letters
blocks = [b for b in (H / "cover_letters.md").read_text().split("\n---\n")]
for i, block in enumerate(blocks):
    m = re.search(r"^## \d+\. (.+?)\n(https?://\S+)\n\n(.*)", block.strip(), re.S)
    if not m: continue
    head = m.group(1)
    stretch = "⚠️" in head
    company, role, loc = split_head(re.sub(r"\s*(✅|⚠️.*)$", "", head))
    jobs.append(dict(company=company, role=role, loc=loc, link=m.group(2), kind="top",
                     fit="Stretch" if stretch else "Strong fit", level="mid" if stretch else "high",
                     source="Company site", date="", new=False, letter=m.group(3).strip(), note="", rank=1000 - i))

# 2) Email alerts (LinkedIn, Naukri, Foundit, Glassdoor ...)
for a in json.loads((H / "alerts.json").read_text()):
    if a["fit"] not in ("High", "Medium"): continue
    d = a.get("date", "")
    jobs.append(dict(company=a.get("company") or "", role=a["title"], loc=a.get("location") or "", link=a["link"],
                     kind="alert", fit=a["fit"] + " fit", level="high" if a["fit"] == "High" else "mid",
                     source=a["via"].replace(" alert", "").replace(" email", " (email)").replace(" invite", " invite"),
                     date=d, new=d >= recent, letter="", note=a.get("note", ""),
                     rank=(550 if a["fit"] == "High" else 380) + (5 if d >= recent else 0)))

# 3) Company boards (scored in hunt.py), top 40 still "To apply"
ws = load_workbook(H / "jobs.xlsx")["Jobs"]
seen = {j["link"] for j in jobs}
for r in list(ws.iter_rows(min_row=2, values_only=True))[:40]:
    if r[7] in seen or r[8] != "To apply": continue
    score = int(r[0] or 0)
    first = str(r[10] or "")[:10]
    jobs.append(dict(company=str(r[1]), role=str(r[2]), loc=str(r[3] or ""), link=r[7], kind="board",
                     fit=f"Match {score}", level="high" if score >= 40 else "mid" if score >= 25 else "low",
                     source=str(r[5]), date=str(r[4] or "")[:10], new=first == today, letter="", note="",
                     rank=300 + min(score, 99) * 3))

data = json.dumps(jobs, ensure_ascii=False).replace("</", "<\\/")

LOGO = (H / "assets" / "logo.svg").read_text().replace('width="256" height="256"', 'width="__S__" height="__S__"', 1)

page = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Job Hunter · The AI agent that job-hunts while you sleep</title>
<meta name="description" content="18,000 jobs scanned every morning, scored to your resume, one-click auto-fill. The AI does the grunt work, you hit Submit.">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Job Hunter">
<meta property="og:url" content="https://job-hunter-kappa-lyart.vercel.app/">
<meta property="og:title" content="Job Hunter · The AI agent that job-hunts while you sleep">
<meta property="og:description" content="18,000 jobs scanned every morning, scored to your resume, one-click auto-fill. The AI does the grunt work, you hit Submit.">
<meta property="og:image" content="https://job-hunter-kappa-lyart.vercel.app/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="627">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Job Hunter · The AI agent that job-hunts while you sleep">
<meta name="twitter:image" content="https://job-hunter-kappa-lyart.vercel.app/og.png">
<link rel="apple-touch-icon" href="/logo.png">
<link rel="icon" href="data:image/svg+xml,__FAVICON__">
<style>
:root{--bg:#f6f7fb;--card:#fff;--ink:#0f172a;--mute:#64748b;--line:#e5e7eb;--soft:#f1f5f9;--brand:#6366f1;--brand2:#a855f7;
 --good:#059669;--goodbg:#d1fae5;--mid:#b45309;--midbg:#fef3c7;--low:#475569;--lowbg:#e2e8f0;--shadow:0 1px 2px rgba(15,23,42,.06),0 4px 16px rgba(15,23,42,.05)}
@media (prefers-color-scheme:dark){:root{--bg:#0b1020;--card:#121a2e;--ink:#e2e8f0;--mute:#94a3b8;--line:#1e293b;--soft:#1a2440;
 --goodbg:#064e3b;--good:#6ee7b7;--midbg:#4a3410;--mid:#fcd34d;--lowbg:#1e293b;--low:#cbd5e1;--shadow:none}}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 Inter,-apple-system,system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}
a{color:inherit}
.top{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 85%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.bar{max-width:1280px;margin:auto;padding:12px 20px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:18px;letter-spacing:-.01em}
.chip{font-size:12px;color:var(--mute);background:var(--soft);border:1px solid var(--line);padding:3px 10px;border-radius:999px}
.sp{flex:1}
.chip.live{display:inline-flex;align-items:center;gap:6px;color:var(--ink)}.chip.live b{font-variant-numeric:tabular-nums}
.dot{width:8px;height:8px;border-radius:50%;background:#22c55e;box-shadow:0 0 0 0 #22c55e88;animation:pulse 1.8s infinite}
@keyframes pulse{70%{box-shadow:0 0 0 7px #22c55e00}100%{box-shadow:0 0 0 0 #22c55e00}}
.bump{animation:bump .5s}@keyframes bump{40%{transform:scale(1.25);color:var(--brand)}}
.btn{font:inherit;font-size:13px;font-weight:600;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:10px;padding:7px 12px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.btn:hover{border-color:var(--brand)}
.btn.pri{background:linear-gradient(135deg,var(--brand),var(--brand2));color:#fff;border:0}
.btn.ok{background:var(--goodbg);color:var(--good);border-color:transparent}
.btn[disabled]{opacity:.6;cursor:wait}
.wrap{max-width:1280px;margin:auto;padding:20px}
.hero{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:16px}
.hero h1{margin:0;font-size:26px;letter-spacing:-.02em}.hero p{margin:4px 0 0;color:var(--mute)}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;box-shadow:var(--shadow)}
.stat b{display:block;font-size:24px;letter-spacing:-.02em}.stat span{color:var(--mute);font-size:12px}
.prog{height:6px;background:var(--soft);border-radius:9px;margin-top:8px;overflow:hidden}.prog i{display:block;height:100%;background:linear-gradient(90deg,var(--brand),var(--brand2))}
.tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:16px}
.search{flex:1;min-width:220px;position:relative}.search input{width:100%;padding:9px 12px 9px 34px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);font:inherit}
.search:before{content:"⌕";position:absolute;left:12px;top:6px;font-size:18px;color:var(--mute)}
.f{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--card);color:var(--ink);padding:7px 12px;border-radius:999px;cursor:pointer}
.f.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
select.f{padding-right:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px;box-shadow:var(--shadow);display:flex;flex-direction:column;gap:10px;transition:transform .12s,border-color .12s}
.card:hover{transform:translateY(-2px);border-color:color-mix(in srgb,var(--brand) 40%,var(--line))}
.card.done{opacity:.5}.card.done .role{text-decoration:line-through}
.head{display:flex;gap:12px;align-items:flex-start}
.av{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;color:#fff;font-weight:700;flex:none}
.role{font-weight:650;font-size:15px;line-height:1.3}.sub{color:var(--mute);font-size:13px;margin-top:2px}
.pills{display:flex;gap:6px;flex-wrap:wrap}
.p{font-size:11.5px;font-weight:600;padding:2px 9px;border-radius:999px;background:var(--soft);color:var(--mute)}
.p.high{background:var(--goodbg);color:var(--good)}.p.mid{background:var(--midbg);color:var(--mid)}.p.low{background:var(--lowbg);color:var(--low)}
.p.new{background:linear-gradient(135deg,var(--brand),var(--brand2));color:#fff}.p.top{background:#ede9fe;color:#6d28d9}
@media (prefers-color-scheme:dark){.p.top{background:#2e1065;color:#c4b5fd}}
.note{font-size:12.5px;color:var(--mute)}
.acts{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto}
.empty{text-align:center;color:var(--mute);padding:60px 0}
.drawer{position:fixed;inset:0;display:none;z-index:9}.drawer.open{display:block}
.drawer .bg{position:absolute;inset:0;background:rgba(2,6,23,.45)}
.panel{position:absolute;right:0;top:0;bottom:0;width:min(460px,100%);background:var(--card);padding:20px;overflow:auto;box-shadow:-10px 0 30px rgba(0,0,0,.15)}
.panel h2{margin:0 0 4px;font-size:18px}.panel .x{float:right}
label{display:block;font-size:12px;color:var(--mute);margin:12px 0 4px}
.row{display:flex;gap:6px}.row input,textarea{flex:1;width:100%;padding:8px 10px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink);font:inherit}
pre{white-space:pre-wrap;font:13.5px/1.6 inherit;background:var(--bg);border:1px solid var(--line);padding:14px;border-radius:12px}
.toast{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:8px 16px;border-radius:10px;display:none;z-index:10;font-weight:600}
.banner{background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:10px 14px;color:var(--mute);font-size:13px;margin-bottom:16px}
@media (max-width:720px){.search{flex-basis:100%}.f{padding:6px 10px}.stats{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}.hero h1{font-size:21px}}
</style></head><body>
<div class="top"><div class="bar">
 <div class="brand">__LOGO32__ Job Hunter</div>
 <span class="chip live" title="Kitne logon ne website kholi (har browser ek baar gina jata hai)"><i class="dot"></i><b id="vc">…</b> visitors</span>
 <span class="chip">Updated __UPD__</span>
 <span class="sp"></span>
 <button class="btn" id="openProfile">👤 Meri details</button>
</div></div>
<div class="wrap">
 <div class="hero"><div><h1>Aaj ki jobs</h1><p>Full Stack / AI Engineer · India + Remote · roz 9 baje apne aap update</p></div></div>
 <div class="stats">
  <div class="stat"><b id="sTotal">0</b><span>Total jobs</span></div>
  <div class="stat"><b id="sNew">0</b><span>Nayi (2 din)</span></div>
  <div class="stat"><b id="sHigh">0</b><span>Strong / High fit</span></div>
  <div class="stat"><b id="sDone">0</b><span>Submit kar diye</span><div class="prog"><i id="sProg" style="width:0"></i></div></div>
 </div>
 <div class="banner">__AFNOTE__</div>
 <div class="tools">
  <div class="search"><input id="q" placeholder="Company, role ya city dhundh…"></div>
  <button class="f" data-f="all">Sab</button>
  <button class="f" data-f="top">⭐ Top 10</button>
  <button class="f" data-f="board">🏢 Company sites</button>
  <button class="f" data-f="alert">✉️ Email alerts</button>
  <button class="f" data-f="new">✨ Nayi</button>
  <select class="f" id="sort"><option value="best">Best match</option><option value="new">Newest</option><option value="co">Company A-Z</option></select>
  <button class="f" id="hide">Submitted chhupao</button>
 </div>
 <div class="grid" id="list"></div>
</div>
<div class="drawer" id="profile"><div class="bg"></div><div class="panel">
 <button class="btn x" data-close>✕</button><h2>Meri details</h2>
 <div class="note">Ek baar bhar de. Sirf isi browser mein save hoti hain. Auto-fill inhi se form bharta hai.</div>
 <div id="fields"></div></div></div>
<div class="drawer" id="letter"><div class="bg"></div><div class="panel">
 <button class="btn x" data-close>✕</button><h2 id="lTitle">Cover letter</h2><div class="note" id="lSub"></div>
 <p><button class="btn pri" id="lCopy">Copy cover letter</button></p><pre id="lBody"></pre></div></div>
<div class="toast" id="t">Copied ✓</div>
<script>
const JOBS = __DATA__;
const F = [["Full name","Priyanshu Mundra"],["Email","mundrapriyanshu15@gmail.com"],["Phone","+91-9211370774"],
 ["LinkedIn URL",""],["GitHub / Portfolio",""],["Current location",""],["Current company","Montmaxreality"],["Total experience","4+ years"],
 ["Current CTC (LPA)",""],["Expected CTC (LPA)",""],["Notice period",""],["Willing to relocate","Yes"],
 ["Why this company (1 line)","I build production LLM, RAG and agent features end to end, and this role is that work at a bigger scale."]];
const $ = id => document.getElementById(id);
const st = JSON.parse(localStorage.getItem("applyState")||"{}"); st.f ||= {}; st.done ||= {}; st.filt ||= "all";
const save = () => localStorage.setItem("applyState", JSON.stringify(st));
const toast = (m="Copied ✓") => { const t=$("t"); t.textContent=m; t.style.display="block"; setTimeout(()=>t.style.display="none",1100); };
const copy = s => navigator.clipboard.writeText(s).then(()=>toast());
const esc = s => String(s??"").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const TOKEN="__AF_TOKEN__", SERVED=/^(127\.0\.0\.1|localhost)$/.test(location.hostname);
const AF = u => SERVED && /greenhouse\.io|gh_jid=|lever\.co|ashbyhq\.com/.test(u);
const hue = s => [...(s||"?")].reduce((h,c)=>(h*31+c.charCodeAt(0))%360,7);

// profile drawer
$("fields").innerHTML = F.map(([k,d],i)=>`<label>${k}</label><div class="row">${k.startsWith("Why")?`<textarea rows="3" data-k="${k}">${esc(st.f[k]??d)}</textarea>`:`<input data-k="${k}" value="${esc(st.f[k]??d)}">`}<button class="btn" data-c="${i}">Copy</button></div>`).join("");
document.querySelectorAll("#fields [data-k]").forEach(el=>el.oninput=()=>{st.f[el.dataset.k]=el.value;save();});
document.querySelectorAll("#fields [data-c]").forEach(b=>b.onclick=()=>copy(b.previousElementSibling.value));
const open = id => $(id).classList.add("open"), close = () => document.querySelectorAll(".drawer").forEach(d=>d.classList.remove("open"));
$("openProfile").onclick = () => open("profile");
document.querySelectorAll("[data-close],.drawer .bg").forEach(e=>e.onclick=close);
document.addEventListener("keydown", e => { if (e.key==="Escape") close(); });

async function autofill(i, b){
 const j=JOBS[i], profile={}; F.forEach(([k,d])=>profile[k]=st.f[k]??d);
 b.disabled=true; b.textContent="⏳ Form khul raha hai…";
 try{ const r=await (await fetch("/fill",{method:"POST",headers:{"Content-Type":"application/json"},
       body:JSON.stringify({token:TOKEN,url:j.link,profile,letter:j.letter||""})})).json();
   b.textContent = r.ok ? `✓ ${r.filled.length} bhare` + (r.todo.length?`, ${r.todo.length} tu bhar`:"") + " · check karke Submit kar" : "✗ "+(r.error||"error");
 }catch(e){ b.textContent="✗ Server band hai (start.command chala)"; }
 b.disabled=false;
}

function visible(){
 const q = $("q").value.trim().toLowerCase();
 let L = JOBS.map((j,i)=>({...j,i})).filter(j =>
   (st.filt==="all" || (st.filt==="new" ? j.new : j.kind===st.filt)) &&
   (!st.hideDone || !st.done[j.link]) &&
   (!q || `${j.company} ${j.role} ${j.loc} ${j.source}`.toLowerCase().includes(q)));
 const s = $("sort").value;
 L.sort(s==="new" ? (a,b)=>(b.date||"").localeCompare(a.date||"")||b.rank-a.rank : s==="co" ? (a,b)=>a.company.localeCompare(b.company) : (a,b)=>b.rank-a.rank);
 return L;
}
function render(){
 const done = JOBS.filter(j=>st.done[j.link]).length;
 $("sTotal").textContent = JOBS.length; $("sNew").textContent = JOBS.filter(j=>j.new).length;
 $("sHigh").textContent = JOBS.filter(j=>j.level==="high").length; $("sDone").textContent = done;
 $("sProg").style.width = (JOBS.length? done/JOBS.length*100 : 0) + "%";
 document.querySelectorAll("[data-f]").forEach(b=>b.classList.toggle("on", b.dataset.f===st.filt));
 $("hide").classList.toggle("on", !!st.hideDone);
 const L = visible();
 $("list").innerHTML = L.length ? L.map(j => { const d = st.done[j.link], h = hue(j.company);
  return `<div class="card ${d?"done":""}">
   <div class="head"><div class="av" style="background:hsl(${h} 60% 48%)">${esc((j.company||"?").trim()[0]||"?").toUpperCase()}</div>
    <div><div class="role">${esc(j.role)}</div><div class="sub">${esc(j.company||"Company email mein")}${j.loc?" · "+esc(j.loc):""}</div></div></div>
   <div class="pills">${j.kind==="top"?`<span class="p top">⭐ Top 10</span>`:""}<span class="p ${j.level}">${esc(j.fit)}</span>
    <span class="p">${esc(j.source)}</span>${j.new?`<span class="p new">NEW</span>`:""}${j.date?`<span class="p">${esc(j.date)}</span>`:""}${d?`<span class="p high">✓ Submitted ${esc(d)}</span>`:""}</div>
   ${j.note?`<div class="note">${esc(j.note)}</div>`:""}
   <div class="acts">${AF(j.link)?`<button class="btn pri" data-a="${j.i}">⚡ Auto-fill</button>`:""}
    <a class="btn ${AF(j.link)?"":"pri"}" href="${esc(j.link)}" target="_blank" rel="noopener">Open ↗</a>
    ${j.letter?`<button class="btn" data-l="${j.i}">📄 Cover letter</button>`:""}
    <button class="btn ${d?"":"ok"}" data-d="${j.i}">${d?"Undo":"✓ Submit kar diya"}</button></div></div>`; }).join("")
  : `<div class="empty">Koi job nahi mili. Filter ya search badal ke dekh.</div>`;
 document.querySelectorAll("[data-a]").forEach(b=>b.onclick=()=>autofill(b.dataset.a,b));
 document.querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>{ const j=JOBS[b.dataset.l]; $("lTitle").textContent=j.role; $("lSub").textContent=j.company+(j.loc?" · "+j.loc:"");
   $("lBody").textContent=j.letter; $("lCopy").onclick=()=>copy(j.letter); open("letter"); });
 document.querySelectorAll("[data-d]").forEach(b=>b.onclick=()=>{ const k=JOBS[b.dataset.d].link; st.done[k]?delete st.done[k]:st.done[k]=new Date().toISOString().slice(0,10); save(); render(); if(st.done[k]) toast("Badhai! Ek aur apply ho gaya 🎉"); });
}
document.querySelectorAll("[data-f]").forEach(b=>b.onclick=()=>{ st.filt=b.dataset.f; save(); render(); });
$("hide").onclick = () => { st.hideDone=!st.hideDone; save(); render(); };
$("q").oninput = render; $("sort").onchange = render;
render();
// Live visitor counter. Website: same-origin /api/visits (Vercel function). Mac dashboard: Abacus directly, read-only.
// Each browser is counted once; the number refreshes every 5 seconds.
(() => {
 const el = $("vc"), ABACUS = "https://abacus.jasoncameron.dev", NS = "spyder15-job-hunter/visitors";
 let last = null;
 const show = v => { if (typeof v !== "number") return; if (last !== null && v !== last) { el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump"); }
   last = v; el.textContent = v.toLocaleString("en-IN"); };
 const url = hit => SERVED ? `${ABACUS}/get/${NS}` : `/api/visits${hit ? "?hit=1" : ""}`;
 let pendingHit = !SERVED && !localStorage.getItem("jhVisited");  // keep trying until this visitor is counted
 const get = () => { const hit = pendingHit;
   return fetch(url(hit), { cache: "no-store" }).then(r => r.json()).then(d => {
     if (typeof d.value !== "number") throw 0; show(d.value);
     if (hit) { pendingHit = false; localStorage.setItem("jhVisited", "1"); } })
   .catch(() => { if (last === null) el.textContent = "–"; }); };
 get(); setTimeout(() => { if (last === null) get(); }, 2000);
 setInterval(() => { if (!document.hidden) get(); }, 5000);
})();
// Inspect band: right-click, F12, DevTools aur view-source shortcuts block (sirf rokta hai, pakki suraksha nahi)
document.addEventListener("contextmenu", e => e.preventDefault());
document.addEventListener("keydown", e => {
 const k = (e.key || "").toLowerCase(), mod = e.ctrlKey || e.metaKey;
 if (e.key === "F12" || (mod && (e.shiftKey || e.altKey) && ["i","j","c"].includes(k)) || (mod && ["u","s"].includes(k)) || (e.metaKey && e.altKey && k === "u")) {
   e.preventDefault(); e.stopPropagation(); toast("Inspect band hai 🙂");
 }
}, true);
</script></body></html>"""

upd = now.strftime("%d %b %I:%M %p IST")
from urllib.parse import quote
fav = quote(re.sub(r"<!--.*?-->|\n\s*", "", LOGO.replace("__S__", "64")))
page = page.replace("__LOGO32__", LOGO.replace("__S__", "30")).replace("__FAVICON__", fav).replace("__UPD__", upd)
MAC_NOTE = "⚡ Auto-fill form bhar deta hai. Har field check kar, Submit tu khud daba, phir yahan ✓ Submit kar diya daba."
WEB_NOTE = "⚡ Auto-fill sirf Mac pe (start.command) chalta hai. Yahan Open ↗ se apply kar, phir ✓ Submit kar diya daba."

(H / "apply.html").write_text(page.replace("__AFNOTE__", MAC_NOTE).replace("__DATA__", data))

# Public copy for Vercel: no phone/email/company prefilled, no Gmail address in links.
web_data = re.sub(r"authuser=[^#\"]+", "authuser=0", data)
web_data = re.sub(r" · \+91-9211370774 · mundrapriyanshu15@gmail\.com", "", web_data)
web = page.replace("__AFNOTE__", WEB_NOTE).replace("__DATA__", web_data)
for k in ('"Priyanshu Mundra"', '"mundrapriyanshu15@gmail.com"', '"+91-9211370774"', '"Montmaxreality"'):
    web = web.replace(k, '""', 1)
(H / "public").mkdir(exist_ok=True)
(H / "public" / "index.html").write_text(web)
print(len(jobs), "jobs,", sum(1 for j in jobs if j["letter"]), "with cover letters")
