# Job Hunter

Yeh personal tool resume ke hisaab se India aur Remote ki **Full Stack / AI Engineer** jobs roz apne aap dhundhta hai. Har job ko score karta hai, Excel aur dashboard mein dikhata hai, aur ek click mein company ka application form bhar deta hai.

> **Submit hamesha tu khud dabata hai.** Tool form bharta hai, kabhi submit nahi karta, aur kisi ko email bhi nahi bhejta.

---

## 1. Roz ka use (sabse zaroori)

1. **`start.command`** pe double-click kar. Dashboard browser mein khul jayega: **http://127.0.0.1:8765**
2. Left panel **"Meri details"** mein ek baar apni details bhar de: LinkedIn, GitHub, location, CTC, notice period. Yeh browser mein save rehti hain.
3. Har job card pe yeh buttons hain:
   - **⚡ Auto-fill form**: company ka form naye browser window mein khulta hai aur apne aap bhar jata hai.
     - 🟩 hara border: field bhar diya gaya
     - 🟨 peela border: required field jo tujhe khud bharna hai
     - Ek baar check kar, phir **Submit khud daba**.
   - **Open ↗**: job page kholta hai. Naukri, LinkedIn aur Foundit wali jobs pe sirf yahi button hota hai, wahan unka apna apply button use kar.
   - **Copy cover letter**: sirf top 10 jobs pe, jinke cover letters bane hain.
   - **Maine site pe submit kar diya**: apply karne ke baad daba, card kat jayega. Galti se daba diya toh **Undo** daba.
4. Header mein **"Updated …"** batata hai ki list aakhri baar kab refresh hui.

Saari jobs ki poori list **`jobs.xlsx`** mein hai. Usme **Status** aur **Notes** column tu khud bhar sakta hai, agle run mein yeh mitenge nahi.

---

## 2. Roz apne aap kya hota hai

Mac har din **subah 9 baje** `hunt.py` chalata hai. Agar Mac us waqt so raha ho, toh jagne ke baad chalta hai.

```
hunt.py
 ├─ 1. gmail_alerts.py   → Gmail ke job alert emails padhta hai (LinkedIn, Naukri, Foundit, Indeed, …)
 ├─ 2. Company boards    → companies.txt ki 213 companies (Greenhouse, Lever, Ashby, Workable, SmartRecruiters)
 ├─ 3. Remote feeds      → Himalayas, Remotive, RemoteOK, Jobicy
 ├─ 4. HN Who is hiring  → Hacker News ka is mahine ka hiring thread
 ├─ 5. Adzuna India      → (optional, key chahiye) India ki job sites ka data
 ├─ 6. Filter + Score    → sirf matching roles rakhta hai, unhe number deta hai
 ├─ 7. jobs.xlsx         → Excel update (purane Status/Notes safe rehte hain)
 ├─ 8. make_dashboard.py → apply.html (dashboard) dobara banata hai
 └─ 9. Mac notification  → "X nayi company jobs + Y alerts"
```

Log file: `last_run.log`. Schedule ki setting: `~/Library/LaunchAgents/com.jobhunter.daily.plist`.

---

## 3. Har file ka kaam

| File | Kaam |
|---|---|
| `hunt.py` | Main script: sources se jobs lata hai, filter aur score karta hai, `jobs.xlsx` likhta hai |
| `sources_extra.py` | Workable, SmartRecruiters, Remotive, RemoteOK, Jobicy, HN aur Adzuna ke fetchers |
| `gmail_alerts.py` | Gmail (IMAP) se job alert emails padh ke `alerts.json` mein jobs jodta hai |
| `companies.txt` | Company boards ki list, har line `kind slug` |
| `make_dashboard.py` | `jobs.xlsx`, `alerts.json` aur `cover_letters.md` se `apply.html` banata hai |
| `autofill_server.py` | Local server (port 8765): dashboard dikhata hai aur ⚡ Auto-fill chalata hai |
| `start.command` | Server chalu karta hai (agar band ho) aur dashboard kholta hai |
| `jobs.xlsx` | Sheet **Jobs**: company boards wali jobs. Sheet **Email alerts**: Gmail alerts wali jobs |
| `alerts.json` | Email alerts se nikli jobs (fit: High / Medium / Low) |
| `cover_letters.md` | Top 10 jobs ke cover letters |
| `jd/` | Top jobs ke poore job descriptions |
| `apply.html` | Dashboard, apne aap banta hai. Ise haath se edit mat kar |
| `.browser-profile/` | Auto-fill wale Chrome ka alag profile. Login yaad rakhta hai |

---

## 4. Code kaise kaam karta hai

### 4.1 Jobs kahan se aati hain
- **Company boards** (`companies.txt`): har company ka public job API, wahi jo unki careers website khud use karti hai.
  - `gh` = Greenhouse, `lv` = Lever, `ab` = Ashby, `wk` = Workable, `sr` = SmartRecruiters
  - Saari 213 companies 12 threads mein parallel check hoti hain, roz lagbhag 17,000 jobs.
- **Remote feeds**: Himalayas, Remotive, RemoteOK aur Jobicy ke public APIs. Din mein ek baar chalte hain, jo inki limits ke andar hai.
- **HN Who is hiring**: Hacker News ka official API. Har comment ki pehli line (`Company | Role | Location`) se job nikalta hai.
- **Gmail alerts**: LinkedIn, Naukri, Foundit wagairah jo alert emails bhejte hain, unke andar ke job links padhta hai. Tracking links ko decode karke saaf apply link banata hai. Agar link na mile toh Gmail thread ka link deta hai.
- **Adzuna India** (optional): official API, free key ke saath.

> Naukri, LinkedIn aur Foundit ki website **scrape nahi** ki jaati. Yeh unke rules ke khilaaf hai aur account ban ho sakta hai. Unka data sirf unke alert emails se aata hai.

### 4.2 Filter (`keep()` in `hunt.py`)
Job tabhi rakhi jaati hai jab yeh teeno shartein poori hon:
- Title mein **engineer / developer / SDE / SWE / architect** ho, **aur** software / full stack / backend / AI / ML / LLM / python / node / platform jaisa koi word ho.
- Title mein **intern, manager, staff, principal, director, sales, QA, android, iOS, Salesforce, SAP** jaisa word **na** ho.
- Location **India** ki koi city ho, APAC ho, ya poori duniya ke liye remote ho.

### 4.3 Score (`score()` in `hunt.py`)

**Plus points:**
- **Skills match:** job description mein LLM, RAG, agents, LangChain, Python, Node, NestJS, React, TypeScript, MongoDB, Postgres, AWS, Docker wagairah ho toh har skill ke points.
- **Title mein AI/LLM/ML/agent:** +10
- **Full stack:** +8
- **Senior / SDE2 / lead:** +4
- **India location:** +3

**Experience requirement:**

| Kitne saal maange hain | Points |
|---|---|
| 8 ya zyada | −25 |
| 7 | −12 |
| 6 ya kam | +5 |

**Minus points (weak fit):** Terraform, Scala, Spark, Java, pre-sales, customer-facing, Master's degree required, iPaaS.

Score jitna zyada, job utni upar. Dashboard pe top 40 "To apply" jobs dikhti hain.

### 4.4 Email alert fit (`gmail_alerts.py`)
Alert emails mein job description nahi hota, isliye fit sirf title se tay hota hai:
- **High:** engineer/developer ke saath AI, LLM, GenAI, agent, ML ya full stack ho
- **Medium:** software, backend, python, node, react, platform jaisa role ho
- **Low:** manager, sales, analyst, support, intern, fresher jaisa role, ya engineering role hi na ho

Dashboard pe sirf High aur Medium dikhti hain.

### 4.5 ⚡ Auto-fill (`autofill_server.py`)
1. Dashboard button dabane pe `POST /fill` bhejta hai, saath mein job link, teri details aur cover letter.
2. Server sirf `127.0.0.1` se aur ek random token ke saath request maanta hai, taaki koi aur website ise chala na sake.
3. Ek **Playwright** Chrome window (alag profile) form kholta hai:
   - **Greenhouse:** form ka seedha embed URL kholta hai
   - **Lever:** link ke aage `/apply`
   - **Ashby:** link ke aage `/application`
4. Har field ka label padh ke sahi jawab bharta hai: naam, email, phone, LinkedIn, GitHub, location, current company, CTC, notice, experience, relocate.
5. Resume PDF upload karta hai, aur cover letter box mein letter daalta hai.
6. Kuch common sawaalon ke jawab pehle se set hain. Galat lage toh Submit se pehle badal dena:
   - India mein kaam karne ka authorization: Yes
   - Visa sponsorship chahiye: No
   - Pehle is company mein kaam kiya: No
   - AI tools use karte ho: Yes
   - Team lead / mentor kiya hai: Yes
7. Bhare hue fields hare, aur khaali required fields peele kar deta hai. **Submit kabhi nahi dabata.**

---

## 5. Ek baar ka setup (optional, par zaroori faayde ke liye)

### Gmail alerts chalu karna
1. **myaccount.google.com/apppasswords** khol. 2-Step Verification on hona chahiye. "job hunter" naam se password bana, 16 letters ka milega.
2. Terminal mein:
   ```
   security add-generic-password -a mundrapriyanshu15@gmail.com -s jobhunter-gmail -T /usr/bin/security -w
   ```
   Password maangega, woh 16 letters wala paste kar. Yeh Mac ke Keychain mein safe rehta hai, folder mein nahi.
3. LinkedIn, Naukri aur Foundit pe sahi job alerts bana:
   - Roles: **AI Engineer, Full Stack Engineer, Senior Software Engineer, GenAI Engineer**
   - Experience: 4-6 saal
   - Location: India aur Remote
   - Frequency: daily

### Adzuna (India job sites ka data)
1. **developer.adzuna.com** pe free sign up kar. App ID aur App Key milegi.
2. Terminal mein:
   ```
   security add-generic-password -s jobhunter-adzuna -a me -T /usr/bin/security -w
   ```
   Password ki jagah `APPID:APPKEY` paste kar (beech mein colon).

---

## 6. Haath se chalana / badalna

```bash
cd ~/Desktop/job-hunter
python3 hunt.py              # abhi ke abhi poora hunt chalao
python3 gmail_alerts.py 7    # sirf Gmail alerts, pichle 7 din ke
python3 make_dashboard.py    # sirf dashboard dobara banao
```

- **Nayi company jodni hai:** `companies.txt` mein line daal, jaise `gh razorpay` ya `lv cred`. Slug company ke careers link mein hota hai, jaise `boards.greenhouse.io/<slug>` ya `jobs.lever.co/<slug>`.
- **Skills ya role badalne hain:** `hunt.py` mein upar `SKILLS`, `ROLE_RE` aur `EXCLUDE_RE` badal.
- **Roz ka time badalna hai:** `~/Library/LaunchAgents/com.jobhunter.daily.plist` mein `Hour` badal, phir:
  ```
  launchctl unload ~/Library/LaunchAgents/com.jobhunter.daily.plist
  launchctl load ~/Library/LaunchAgents/com.jobhunter.daily.plist
  ```

---

## 7. Dikkat aaye toh

| Dikkat | Kya kare |
|---|---|
| Dashboard nahi khul raha | `start.command` pe double-click kar |
| Auto-fill button nahi dikh raha | Woh sirf Greenhouse, Lever aur Ashby links pe aata hai, aur sirf jab dashboard `http://127.0.0.1:8765` se khula ho, file ke roop mein nahi |
| Location ki dropdown khaali reh gayi | Suggestion list se city khud chun le |
| Nayi jobs nahi aa rahi | `last_run.log` dekh, ya `python3 hunt.py` khud chala |
| "no App Password in Keychain" | Section 5 ka Gmail setup kar |
| Roz wala run nahi chal raha | Home folder ka `~/job-hunter` shortcut delete mat karna, schedule usi se chalta hai |

---

## 8. Rules (jaan-boojh ke rakhe gaye)
- **Submit sirf tu dabata hai.** Tool kabhi khud application submit nahi karta, aur bina poochhe email nahi bhejta.
- Naukri, LinkedIn aur Foundit pe **bot login ya auto-apply nahi** hota, account ban ka risk hai.
- techreferrals.in automation mein shaamil nahi hai, kyunki unki terms automated scraping mana karti hain.
- Passwords sirf macOS Keychain mein rehte hain, kisi file mein nahi.

**Requirements:** macOS, Python 3.9+, Google Chrome. Python packages: `requests`, `openpyxl`, `playwright`.
