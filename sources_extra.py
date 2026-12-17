"""Extra job sources for hunt.py. All are public APIs/feeds meant for listing jobs.

  wk  Workable company boards      (companies.txt: "wk slug")
  sr  SmartRecruiters company boards (companies.txt: "sr CompanyId")
  Remotive, RemoteOK, Jobicy        remote-job APIs (once a day is within their limits)
  HN "Who is hiring?"               this month's thread via the official HN/Algolia API
  Adzuna India                      optional: free key from developer.adzuna.com, stored in Keychain
                                    as service "jobhunter-adzuna", value "APP_ID:APP_KEY"
"""
import html as H, re, subprocess, time
from datetime import datetime, timezone
import requests

UA = {"User-Agent": "job-hunter/1.0 (personal job search)"}

def _get(url, **kw):
    try:
        r = requests.get(url, headers=UA, timeout=25, **kw)
        return r.json() if r.ok else None
    except Exception:
        return None

def _clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", H.unescape(s or ""))).strip()

def workable(slug):
    d = _get(f"https://apply.workable.com/api/v1/widget/accounts/{slug}", params={"details": "true"})
    for j in (d or {}).get("jobs", []):
        loc = ", ".join(filter(None, [j.get("city"), j.get("state"), j.get("country")]))
        if j.get("telecommuting"): loc += " Remote"
        yield dict(company=(d.get("name") or slug), title=j.get("title", ""), location=loc.strip(),
                   url=j.get("url") or j.get("shortlink", ""), posted=(j.get("published_on") or "")[:10],
                   desc=_clean(j.get("description", "")), source="Workable")

def smartrecruiters(cid):
    offset = 0
    while offset < 600:
        d = _get(f"https://api.smartrecruiters.com/v1/companies/{cid}/postings", params={"limit": 100, "offset": offset})
        items = (d or {}).get("content", [])
        for j in items:
            l = j.get("location") or {}
            loc = ", ".join(filter(None, [l.get("city"), l.get("region"), "India" if l.get("country") == "in" else l.get("country")]))
            if l.get("remote"): loc += " Remote"
            yield dict(company=(j.get("company") or {}).get("name", cid), title=j.get("name", ""), location=loc.strip(),
                       url=f"https://jobs.smartrecruiters.com/{cid}/{j.get('id')}", posted=(j.get("releasedDate") or "")[:10],
                       desc=" ".join(filter(None, [(j.get("function") or {}).get("label"), (j.get("experienceLevel") or {}).get("label")])),
                       source="SmartRecruiters")
        if len(items) < 100: break
        offset += 100

def remotive():
    d = _get("https://remotive.com/api/remote-jobs", params={"category": "software-dev"})
    return [dict(company=j.get("company_name", ""), title=j.get("title", ""),
                 location=j.get("candidate_required_location") or "Remote", url=j.get("url", ""),
                 posted=(j.get("publication_date") or "")[:10], desc=_clean(j.get("description", "")), source="Remotive")
            for j in (d or {}).get("jobs", [])]

def remoteok():
    d = _get("https://remoteok.com/api")
    out = []
    for j in (d or [])[1:] if isinstance(d, list) else []:
        out.append(dict(company=j.get("company", ""), title=j.get("position", ""), location=j.get("location") or "Remote",
                        url=j.get("url", ""), posted=(j.get("date") or "")[:10],
                        desc=_clean(j.get("description", "")) + " " + " ".join(j.get("tags") or []), source="RemoteOK"))
    return out

def jobicy():
    out = []
    for geo in ("apac", "anywhere", "india"):
        d = _get("https://jobicy.com/api/v2/remote-jobs", params={"count": 100, "geo": geo, "industry": "dev"})
        for j in (d or {}).get("jobs", []):
            out.append(dict(company=j.get("companyName", ""), title=_clean(j.get("jobTitle", "")),
                            location=j.get("jobGeo") or "Remote", url=j.get("url", ""), posted=(j.get("pubDate") or "")[:10],
                            desc=_clean(j.get("jobDescription", "")), source="Jobicy"))
        time.sleep(1)
    return out

def hn_whoishiring():
    s = _get("https://hn.algolia.com/api/v1/search_by_date", params={"tags": "story,author_whoishiring", "hitsPerPage": 6})
    story = next((h for h in (s or {}).get("hits", []) if "who is hiring" in h.get("title", "").lower()), None)
    if not story: return []
    item = _get(f"https://hn.algolia.com/api/v1/items/{story['objectID']}") or {}
    month = (story.get("created_at") or "")[:10]
    out = []
    for c in item.get("children", []):
        text = c.get("text") or ""
        first = _clean(text.split("<p>")[0])
        parts = [p.strip() for p in first.split("|")]
        if len(parts) < 2: continue
        loc = next((p for p in parts if re.search(r"remote|onsite|on-site|hybrid|india|bangalore|bengaluru|anywhere", p, re.I)), "")
        role = next((p for p in parts[1:] if re.search(r"engineer|developer|sde|swe|architect", p, re.I)), "")
        if not role: continue
        if re.search(r"remote", loc, re.I) and not re.search(r"\b(us|usa|u\.s\.|eu|europe|uk|canada|est|pst|cet)\b", loc, re.I):
            loc = loc + " (anywhere?)"
        out.append(dict(company=parts[0][:60], title=role[:120], location=loc or first[:80],
                        url=f"https://news.ycombinator.com/item?id={c.get('id')}", posted=month,
                        desc=_clean(text), source="HN Who is hiring"))
    return out

def _adzuna_key():
    import os
    if ":" in os.environ.get("ADZUNA_KEY", ""): return os.environ["ADZUNA_KEY"].split(":", 1)
    try:
        r = subprocess.run(["security", "find-generic-password", "-s", "jobhunter-adzuna", "-w"], capture_output=True, text=True)
    except FileNotFoundError:  # not a Mac (GitHub Actions)
        return None
    k = r.stdout.strip()
    return k.split(":", 1) if r.returncode == 0 and ":" in k else None

def adzuna():
    key = _adzuna_key()
    if not key: return []
    out = []
    for what in ("ai engineer", "llm engineer", "full stack engineer", "genai", "senior software engineer python", "node.js developer"):
        for page in (1, 2):
            d = _get(f"https://api.adzuna.com/v1/api/jobs/in/search/{page}",
                     params={"app_id": key[0], "app_key": key[1], "what": what, "results_per_page": 50, "max_days_old": 14})
            for j in (d or {}).get("results", []):
                out.append(dict(company=(j.get("company") or {}).get("display_name", ""), title=_clean(j.get("title", "")),
                                location=(j.get("location") or {}).get("display_name", "") + ", India",
                                url=j.get("redirect_url", ""), posted=(j.get("created") or "")[:10],
                                desc=_clean(j.get("description", "")), source="Adzuna (Naukri/LinkedIn/etc)"))
            time.sleep(0.5)
    return out

def _jsearch_key():
    import os
    if os.environ.get("JSEARCH_KEY"): return os.environ["JSEARCH_KEY"].strip()
    try:
        r = subprocess.run(["security", "find-generic-password", "-s", "jobhunter-jsearch", "-w"], capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None

JSEARCH_QUERIES = ["AI engineer in India", "LLM engineer in India", "GenAI engineer in India",
                   "full stack engineer AI in India", "senior software engineer python node in India", "AI engineer remote India"]

def jsearch():
    """Google for Jobs via the JSearch API (RapidAPI): LinkedIn, Naukri, Foundit, Indeed, Glassdoor listings.
    Free plan = 200 requests/month; 6 queries a day stays under it."""
    key = _jsearch_key()
    if not key: return []
    out = []
    hdr = {"X-RapidAPI-Key": key, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"}
    path = None
    for cand in ("/search-v2", "/search", "/v5/search", "/job-search", "/search-jobs", "/v2/search", "/jobs/search", "/v5/job-search"):
        try:
            rr = requests.get("https://jsearch.p.rapidapi.com" + cand, headers=hdr, timeout=30,
                              params={"query": JSEARCH_QUERIES[0], "country": "in", "date_posted": "3days"})
        except Exception:
            continue
        if "does not exist" not in rr.text[:200]:
            path = cand; print(f"jsearch: using endpoint {cand} (HTTP {rr.status_code})"); break
    if not path:
        print("jsearch: no working endpoint found"); return []
    for q in JSEARCH_QUERIES:
        try:
            r = requests.get("https://jsearch.p.rapidapi.com" + path, timeout=30, headers=hdr,
                             params={"query": q, "num_pages": 1, "date_posted": "3days", "country": "in"})
            if not r.ok: print(f"jsearch: HTTP {r.status_code} for '{q}': {r.text[:300]}")
            d = r.json() if r.ok else {}
        except Exception as e:
            print(f"jsearch: {e}"); d = {}
        items = d.get("data") or []
        if isinstance(items, dict):  # v5 wraps results: {"data": {"jobs": [...], "cursor": ...}}
            items = items.get("jobs") or items.get("items") or items.get("results") or []
        if not items and d: print(f"jsearch: no results for '{q}': {str(d)[:200]}")
        for j in items:
            loc = ", ".join(filter(None, [j.get("job_city"), j.get("job_state"), "India" if j.get("job_country") == "IN" else j.get("job_country")]))
            if j.get("job_is_remote"): loc += " Remote"
            out.append(dict(company=j.get("employer_name") or "", title=j.get("job_title") or "", location=loc.strip() or "India",
                            url=j.get("job_apply_link") or j.get("job_google_link") or "",
                            posted=(j.get("job_posted_at_datetime_utc") or "")[:10], desc=_clean(j.get("job_description") or ""),
                            source=f"{j.get('job_publisher') or 'Google Jobs'} (via JSearch)"))
        time.sleep(1)
    return out

FEEDS = [("JSearch (LinkedIn/Naukri/Foundit)", jsearch), ("Remotive", remotive), ("RemoteOK", remoteok), ("Jobicy", jobicy), ("HN Who is hiring", hn_whoishiring), ("Adzuna India", adzuna)]
