<div align="center">
  <img src="assets/logo.svg" width="150" height="150" alt="Job Hunter logo" />
  <h1>Job Hunter</h1>
  <p>Roz subah 9 baje India + Remote ki <b>Full Stack / AI Engineer</b> jobs apne aap dhundhta hai, score karta hai, aur ek click mein apply form bhar deta hai.</p>

  [![Daily job hunt](https://github.com/Spyder15/job-hunter/actions/workflows/daily.yml/badge.svg)](https://github.com/Spyder15/job-hunter/actions/workflows/daily.yml)
  ![Python](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
  ![Platform](https://img.shields.io/badge/platform-Web%20%2B%20macOS-brightgreen)
  ![Companies](https://img.shields.io/badge/companies-213-6366f1)
  ![Sources](https://img.shields.io/badge/sources-9-a855f7)
  [![Deployed on Vercel](https://img.shields.io/badge/deployed%20on-Vercel-000?logo=vercel)](https://job-hunter-kappa-lyart.vercel.app)

  <p>
    <a href="https://job-hunter-kappa-lyart.vercel.app">Live Dashboard</a> •
    <a href="GUIDE.md">Guide</a> •
    <a href="https://github.com/Spyder15/job-hunter/actions/workflows/daily.yml">Abhi refresh karo</a>
  </p>

  <a href="https://job-hunter-kappa-lyart.vercel.app">
    <img src="https://img.shields.io/badge/Open%20Dashboard-Aaj%20ki%20jobs-6366f1?style=for-the-badge&logo=vercel&logoColor=white" alt="Open Dashboard" width="300"/>
  </a>
</div>

---

Job Hunter ek personal job-search robot hai. Har subah yeh **213 company career pages, 4 remote job sites, Hacker News aur Gmail ke job alerts** (LinkedIn, Naukri, Foundit, Glassdoor) check karta hai. Phir sirf woh roles rakhta hai jo resume se match karte hain, unhe score karta hai, aur ek saaf dashboard pe daal deta hai. Wahan se ek click mein apply ho jata hai.

![Job Hunter dashboard](assets/dashboard.png)

Mera goal simple hai: **roz ki job hunting 2 ghante se 10 minute pe laana**, bina kisi job site ke rules tode. Submit hamesha insaan karta hai, bot nahi.

## Features

- 🔎 **9 sources, roz apne aap**: Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Himalayas, Remotive, RemoteOK, Jobicy, HN Who is hiring, plus Gmail alerts
- 🎯 **Smart scoring**: LLM, RAG, agents, Python, Node, React jaisi skills pe points. 8+ saal maangne wali, Java-heavy ya pre-sales roles pe minus
- ✉️ **LinkedIn / Naukri / Foundit alerts**: Gmail ke alert emails se jobs nikaalta hai, tracking links ko saaf apply link mein badalta hai
- ⚡ **One-click Auto-fill**: Greenhouse, Lever aur Ashby forms mein naam, email, phone, LinkedIn, resume aur cover letter apne aap bhar deta hai
- 📄 **Cover letters**: top 10 jobs ke liye har role ke hisaab se likhe hue cover letters
- ☁️ **Mac band ho tab bhi chalta hai**: GitHub Actions roz 9:00 IST pe chalta hai aur Vercel site apne aap update hoti hai
- 📱 **Phone pe bhi**: search, filters (Top 10, Company sites, Email alerts, Nayi), dark mode, submit progress
- 🔒 **Privacy first**: public site pe phone ya email nahi hote, passwords sirf GitHub secrets aur Mac Keychain mein

<table>
  <tr>
    <td><img src="assets/dashboard-dark.png" alt="Dark mode" /></td>
    <td width="30%"><img src="assets/dashboard-phone.png" alt="Phone view" /></td>
  </tr>
  <tr>
    <td align="center">Dark mode</td>
    <td align="center">Phone</td>
  </tr>
</table>

## Kaise kaam karta hai

```mermaid
flowchart LR
    S[Company boards<br/>Remote APIs<br/>HN Who is hiring<br/>Gmail alerts] --> H[hunt.py<br/>filter + score]
    G[GitHub Actions<br/>roz 9:00 IST] --> H
    H --> D[make_dashboard.py]
    D --> R[GitHub repo]
    R --> V[Vercel website]
    R --> M[Mac dashboard<br/>Auto-fill]
```

## Get Started

### Roz ka use
Bas **[Live Dashboard](https://job-hunter-kappa-lyart.vercel.app)** khol, job pe **Open ↗** daba, apply kar, phir **✓ Submit kar diya** daba. List roz subah apne aap update hoti hai.

### ⚡ Auto-fill (Mac)
`start.command` pe double-click kar. Yeh latest jobs GitHub se pull karta hai, local server chalu karta hai aur dashboard kholta hai:

- **⚡ Auto-fill** dabate hi form bhar jata hai.
- Hare fields bhar diye gaye hain, peele fields tujhe bharne hain.
- Check karke **Submit khud daba**.

### Turant refresh
[Actions → Daily job hunt](https://github.com/Spyder15/job-hunter/actions/workflows/daily.yml) → **Run workflow**. 1-2 minute mein site update ho jati hai.

### Local chalana
```shell
git clone https://github.com/Spyder15/job-hunter && cd job-hunter
pip3 install requests openpyxl playwright && python3 -m playwright install chromium
python3 hunt.py
```

## Sources

| Source | Kya milta hai |
| --- | --- |
| Greenhouse, Lever, Ashby, Workable, SmartRecruiters | 213 companies ke career pages (MongoDB, Databricks, Sarvam, Swiggy, Razorpay jaisi) |
| Himalayas, Remotive, RemoteOK, Jobicy | Remote jobs jo India se kar sakte hain |
| HN Who is hiring | Har mahine startups ke founding / engineer roles |
| Gmail alerts | LinkedIn, Naukri, Foundit, Glassdoor, Indeed, Wellfound ke job alerts |
| Adzuna India *(optional)* | India ki job sites ka data, free API key se |

## Requirements

- Website: koi bhi browser (phone ya laptop)
- Auto-fill: macOS, Python 3.9+, Google Chrome

## Documentation

- [GUIDE.md](GUIDE.md): poora system kaise kaam karta hai (filter, score, auto-fill, setup, troubleshooting)
- [companies.txt](companies.txt): company boards ki list. Nayi company jodne ke liye ek line daal
- [.github/workflows/daily.yml](.github/workflows/daily.yml): roz ka schedule

## Rules

Yeh tool jaan-boojh ke yeh kaam **nahi** karta:
- Khud application submit nahi karta
- Bina poochhe email nahi bhejta
- Naukri, LinkedIn ya Foundit pe bot login ya scraping nahi karta. Unka data sirf unke alert emails se aata hai.

## Acknowledgments

- [Playwright](https://playwright.dev): form auto-fill
- [openpyxl](https://openpyxl.readthedocs.io) and [Requests](https://requests.readthedocs.io): Excel aur APIs
- Public job APIs: [Greenhouse](https://developers.greenhouse.io/job-board.html), [Lever](https://github.com/lever/postings-api), [Ashby](https://developers.ashbyhq.com), [Himalayas](https://himalayas.app/api), [Remotive](https://remotive.com/api-documentation), [RemoteOK](https://remoteok.com/api), [Jobicy](https://jobicy.com/jobs-rss-feed), [HN Algolia](https://hn.algolia.com/api)
- [GitHub Actions](https://github.com/features/actions) and [Vercel](https://vercel.com): roz ka automation aur hosting

---

<div align="center">Made with ❤️ by Priyanshu Mundra</div>
