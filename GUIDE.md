# Job Hunter: kaise kaam karta hai

Job Hunter roz subah 9 baje (IST) India aur Remote ki Full Stack / AI Engineer jobs apne aap dhundhta hai. Har job ko score karta hai aur website pe daal deta hai.

> **Submit hamesha tu khud karta hai.** Tool form bharta hai, kabhi submit nahi karta, aur kisi ko email nahi bhejta.

## Roz ka use

| Kahan | Link / tarika | Kya kar sakta hai |
| --- | --- | --- |
| Website (phone ya laptop) | [job-hunter-kappa-lyart.vercel.app](https://job-hunter-kappa-lyart.vercel.app) | Jobs dekh, Open ↗ se apply kar, cover letter copy kar, submit mark kar |
| Mac dashboard | `start.command` pe double-click → http://127.0.0.1:8765 | Website wala sab + ⚡ Auto-fill form |
| Excel | `jobs.xlsx` | Saari jobs. Status aur Notes column khud bhar |

1. Left panel "Meri details" ek baar bhar de: LinkedIn, GitHub, location, CTC, notice period. Yeh sirf usi browser mein save hoti hain. Website pe phone aur email jaan-boojh ke khaali rakhe hain.
2. Job card pe yeh buttons hain:
    - **⚡ Auto-fill form** (sirf Mac pe, Greenhouse / Lever / Ashby jobs): naye browser window mein form khulta hai aur bhar jata hai.
        - Hara border: field bhar diya gaya
        - Peela border: required field jo tujhe bharna hai
        - Check karke Submit khud daba.
    - **Open ↗**: job page kholta hai. Naukri, LinkedIn, Foundit wali jobs pe unka apna apply button use kar.
    - **Copy cover letter**: sirf top 10 jobs pe.
    - **Maine site pe submit kar diya**: apply ke baad daba, card kat jayega. Galti hui toh Undo daba.
3. Header ka "Updated …" batata hai list aakhri baar kab bani. Submit marks har browser mein alag save hote hain.

## Roz apne aap kya hota hai

GitHub Actions roz 9:00 IST pe `hunt.py` chalata hai, Mac band ho tab bhi. Nayi list commit hote hi Vercel website update kar deta hai.

```mermaid
flowchart TD
    A[Company boards<br/>213 companies] --> H
    B[Remote job APIs<br/>Himalayas, Remotive...] --> H
    C[HN Who is hiring] --> H
    D[Gmail alerts<br/>LinkedIn, Naukri, Foundit...] --> H
    G[GitHub Actions<br/>roz 9:00 IST] --> H[hunt.py<br/>filter, score, jobs.xlsx]
    H --> M[make_dashboard.py<br/>apply.html + public/index.html]
    M --> R[GitHub repo<br/>nayi list commit]
    R --> V[Vercel<br/>public/ apne aap deploy]
    V --> W[Website<br/>phone/laptop pe apply]
    R -- double-click pe --> S[Mac: start.command<br/>git pull + server]
    S --> X[Mac dashboard<br/>Auto-fill, Submit tu dabata]
```

Mac pe `start.command` wahi list GitHub se pull karta hai, taaki ⚡ Auto-fill bhi latest jobs pe chale. Mac ka purana 9 baje wala run band hai, ab yeh kaam cloud karta hai.

## Har file ka kaam

| File | Kaam |
| --- | --- |
| `hunt.py` | Main script: sab sources se jobs lata hai, filter aur score karta hai, `jobs.xlsx` likhta hai |
| `sources_extra.py` | Workable, SmartRecruiters, Remotive, RemoteOK, Jobicy, HN Who is hiring aur Adzuna ke fetchers |
| `gmail_alerts.py` | Gmail (IMAP) se job alert emails padh ke `alerts.json` mein jobs jodta hai |
| `companies.txt` | 213 company boards ki list, har line `kind slug` |
| `make_dashboard.py` | `apply.html` (Mac ke liye) aur `public/index.html` (website, bina phone/email) banata hai |
| `autofill_server.py` | Mac ka local server (port 8765): dashboard aur ⚡ Auto-fill |
| `start.command` | GitHub se latest jobs pull karta hai, server chalu karta hai, dashboard kholta hai |
| `.github/workflows/daily.yml` | GitHub Actions: roz 9 baje hunt chalata hai aur nayi list commit karta hai |
| `vercel.json`, `.vercelignore` | Vercel sirf `public/` folder live karta hai |
| `jobs.xlsx` | Do sheets: Jobs (company boards) aur Email alerts |
| `alerts.json` | Email alerts se nikli jobs, fit High / Medium / Low |
| `cover_letters.md`, `jd/` | Top 10 jobs ke cover letters aur job descriptions |

## Code kaise kaam karta hai

### Jobs kahan se aati hain

| Source | Kaise | Roz lagbhag |
| --- | --- | --- |
| Company boards (`companies.txt`) | Public job APIs: `gh` Greenhouse, `lv` Lever, `ab` Ashby, `wk` Workable, `sr` SmartRecruiters. 12 parallel threads. | 17,000 jobs, 213 companies |
| Himalayas, Remotive, RemoteOK, Jobicy | Public remote-job APIs, din mein ek baar | 1,150 jobs |
| HN Who is hiring | Hacker News API. Har comment ki pehli line `Company \| Role \| Location` se job nikalta hai | 130 posts |
| Gmail alerts | LinkedIn, Naukri, Foundit, Glassdoor, Indeed, Wellfound ke alert emails. Tracking links decode karke saaf apply link banata hai | 190 emails (pichle 3 din) |
| JSearch (Google for Jobs) | Official API (RapidAPI), free plan 200 requests/month. LinkedIn, Naukri, Foundit, Indeed, Glassdoor ki listings | 6 searches × ~10 jobs |
| Adzuna India | Official API, free key ke saath (abhi set nahi) | — |

Naukri, LinkedIn aur Foundit ki website scrape nahi hoti aur tere account se bot login nahi hota. Yeh unke rules ke khilaaf hai aur account ban ho sakta hai. Unki jobs do jaayaz raaston se aati hain: unke alert emails, aur JSearch API.

### Filter (`keep()` in `hunt.py`)

Job tabhi rakhi jaati hai jab teeno shartein poori hon:

1. Title mein engineer / developer / SDE / SWE / architect ho, **aur** software / full stack / backend / AI / ML / LLM / python / node / platform jaisa word ho.
2. Title mein intern, manager, staff, principal, director, sales, QA, android, iOS, Salesforce, SAP jaisa word **na** ho.
3. Location India ki koi city ho, APAC ho, ya poori duniya ke liye remote ho.

### Score (`score()` in `hunt.py`)

| Cheez | Points |
| --- | --- |
| Har matching skill (LLM, RAG, agents, LangChain, Python, Node, NestJS, React, TypeScript, MongoDB, Postgres, AWS, Docker…) | +1 se +6 |
| Title mein AI / LLM / ML / agent | +10 |
| Full stack title | +8 |
| Senior / SDE2 / lead | +4 |
| India location | +3 |
| Experience 6 saal ya kam maanga | +5 |
| Experience 7 saal maanga | −12 |
| Experience 8+ saal maanga | −25 |
| Terraform, Scala, Spark, Java, pre-sales, customer-facing, Master's required, iPaaS | −3 se −8 |

Score jitna zyada, job utni upar. Website pe yeh jobs dikhti hain:
- Top 40 "To apply" jobs
- Top 10 cover letter wali jobs
- High aur Medium email alerts

### Email alert fit (`gmail_alerts.py`)

Alert emails mein job description nahi hota, isliye fit sirf title se tay hota hai:

- **High:** engineer/developer ke saath AI, LLM, GenAI, agent, ML ya full stack ho
- **Medium:** software, backend, python, node, react, platform jaisa role ho
- **Low:** manager, sales, analyst, support, intern, fresher, co-founder jaisa role, ya engineering role hi na ho. Yeh website pe nahi dikhti, sirf Excel ki "Email alerts" sheet mein hoti hain.

### ⚡ Auto-fill (`autofill_server.py`, sirf Mac)

1. Dashboard `POST /fill` bhejta hai, saath mein job link, teri details aur cover letter. Server sirf `127.0.0.1` se aur ek random token ke saath request maanta hai.
2. Playwright ek alag Chrome profile mein form kholta hai:
    - Greenhouse: form ka embed URL
    - Lever: link ke aage `/apply`
    - Ashby: link ke aage `/application`
3. Har field ka label padh ke jawab bharta hai, resume PDF upload karta hai, aur cover letter daalta hai.
4. Kuch jawab pehle se set hain, galat lage toh Submit se pehle badal dena:
    - Work authorization: Yes
    - Visa sponsorship chahiye: No
    - Pehle is company mein kaam kiya: No
    - AI tools use karte ho: Yes
    - Team lead / mentor kiya hai: Yes
5. Bhare hue fields hare aur khaali required fields peele kar deta hai. Submit kabhi nahi dabata.

## Setup

Gmail alerts chalu hain, kyunki GitHub secret `GMAIL_APP_PASSWORD` set hai. Adzuna aur sahi job alerts abhi baaki hain.

- [x] Gmail App Password bana ke GitHub secret `GMAIL_APP_PASSWORD` mein daala
- [ ] LinkedIn alerts badal: AI Engineer, Full Stack Engineer, Senior Software Engineer, GenAI Engineer. Location India + Remote, frequency daily. Abhi woh Technical Manager, Developer aur co-founder pe hain.
- [ ] Naukri pe Job Alert aur Recommended Jobs on kar (AI Engineer / Full Stack, 4-6 saal)
- [ ] Foundit pe same alert bana
- [ ] JSearch: rapidapi.com pe free account → JSearch API → Subscribe (Basic, free) → apni `X-RapidAPI-Key` copy kar → GitHub secret `JSEARCH_KEY`
- [ ] (Optional) Adzuna: developer.adzuna.com pe free sign up kar, phir GitHub secret `ADZUNA_KEY` mein `APPID:APPKEY` daal

**GitHub secret kaise daalte hain:** [repo ka secrets page](https://github.com/Spyder15/job-hunter/settings/secrets/actions/new) khol → Name likh → Secret mein value paste kar → Add secret.

**Gmail App Password kaise banta hai:** [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) khol (2-Step Verification on hona chahiye) → naam "job hunter" daal → Create → 16 letters ka password milega.

Passwords sirf GitHub secrets aur Mac Keychain mein rehte hain, kisi file mein nahi.

## Haath se chalana ya badalna

**Turant refresh (bina code):** GitHub repo → [Actions → Daily job hunt](https://github.com/Spyder15/job-hunter/actions/workflows/daily.yml) → Run workflow. 1-2 minute mein website update ho jayegi.

**Mac pe commands:**

```bash
cd ~/Desktop/job-hunter
git pull                     # cloud wali latest list lao
python3 hunt.py              # poora hunt abhi chalao
python3 gmail_alerts.py 7    # sirf Gmail alerts, pichle 7 din ke
python3 make_dashboard.py    # sirf dashboard dobara banao
git add -A && git commit -m "update" && git push   # badlav cloud pe bhejo
```

| Badalna hai | Kahan |
| --- | --- |
| Nayi company | `companies.txt` mein line daal, jaise `gh razorpay` ya `lv cred` (slug company ke careers link mein hota hai), phir push kar |
| Skills / roles | `hunt.py` mein `SKILLS`, `ROLE_RE`, `EXCLUDE_RE` |
| Roz ka time | `.github/workflows/daily.yml` mein `cron: "30 3 * * *"`. Yeh UTC mein hai: 3:30 UTC = 9:00 IST |
| Website pe kitni jobs dikhein | `make_dashboard.py` mein `[:40]` |

## Dikkat aaye toh

| Dikkat | Kya kare |
| --- | --- |
| Website purani dikh rahi | Header ka "Updated" dekh. GitHub Actions mein run fail hua ho toh wahan log dikhega, ya Run workflow daba |
| Mac dashboard nahi khul raha | `start.command` pe double-click kar |
| Auto-fill button nahi dikh raha | Woh sirf Mac pe (127.0.0.1:8765) aur sirf Greenhouse, Lever, Ashby links pe aata hai |
| Location dropdown khaali reh gayi | Suggestion list se city khud chun le |
| Email alerts nahi aa rahe | GitHub secret `GMAIL_APP_PASSWORD` check kar. Google pe App Password delete hua ho toh naya bana |
| `git pull` pe conflict | Mac pe `jobs.xlsx` haath se badli ho toh `git checkout jobs.xlsx` karke phir pull kar |

## Rules

- Submit sirf tu dabata hai. Tool kabhi khud application submit nahi karta, aur bina poochhe email nahi bhejta.
- Naukri, LinkedIn aur Foundit pe bot login, scraping ya auto-apply nahi hota, account ban ka risk hai.
- techreferrals.in automation mein shaamil nahi hai, kyunki unki terms automated scraping mana karti hain.
- Website ka link public hai, isliye usme phone, email aur current company nahi hote.
- Passwords sirf GitHub secrets aur Mac Keychain mein rehte hain.

**Requirements:** macOS, Python 3.9+, Google Chrome. Python packages: `requests`, `openpyxl`, `playwright`.
