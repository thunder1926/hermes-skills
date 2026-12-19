# Job Board Sources for fresher-job-scout

Reference list of job boards, search patterns, and CSS selectors for parsing.
Update selectors when boards change their HTML.

## Primary Boards (India-focused, fresher-friendly)

| Board | Base URL | Search Path | Notes |
|-------|----------|-------------|-------|
| Naukri | `https://www.naukri.com` | `/fresher-jobs` | Strong fresher section; pagination via `?page=` |
| Instahyre | `https://instahyre.com` | `/fresher-jobs` | Curated, less spam; requires login for full details |
| Cutshort | `https://cutshort.io` | `/jobs?experience=0` | Good for startup roles; filters by exp |
| Wellfound (AngelList) | `https://wellfound.com` | `/jobs?experience=entry` | Startup-focused; remote-heavy |
| Freshersworld | `https://www.freshersworld.com` | `/jobs` | Dedicated fresher portal; high volume |
| LinkedIn | **EXCLUDED** | — | **Do not use** — ToS prohibits automated access |

## Company Career Pages (direct, high signal)

Search pattern: `site:careers.company.com "fresher" OR "entry level" OR "new grad" OR "0-1 years"`

Common career subdomains:
- `careers.company.com`
- `jobs.company.com`
- `company.com/careers`
- `company.com/jobs`
- `boards.greenhouse.io/company`
- `company.bamboohr.com/jobs`
- `company.workable.com/jobs`
- `apply.workable.com/company`
- `company.lever.co`
- `jobs.lever.co/company`
- `company.recruitee.com`

## CSS Selectors by Board (update when broken)

### Naukri (`naukri.com`)
```python
# Job cards on listing page
cards = soup.select("div.srp-jobtuple-wrapper, article.jobTuple")
for card in cards:
    title = card.select_one("a.title, h3.title")?.get_text(strip=True)
    company = card.select_one("a.subTitle, span.companyName")?.get_text(strip=True)
    location = card.select_one("span.locWdth, .location")?.get_text(strip=True)
    exp = card.select_one("span.expwdth, .experience")?.get_text(strip=True)
    date_posted = card.select_one("span.job-post-day, .jobTupleFooter")?.get_text(strip=True)
    detail_url = card.select_one("a.title, h3.title a")?["href"]
```

### Instahyre (`instahyre.com`)
```python
cards = soup.select("div.job-card, .job-listing-item")
# Requires login for detail URL; use company name + title to search company careers page
```

### Cutshort (`cutshort.io`)
```python
cards = soup.select("div.JobCard, .job-card")
title = card.select_one("h3.job-title, .job-title")?.get_text(strip=True)
company = card.select_one(".company-name, .company")?.get_text(strip=True)
location = card.select_one(".location, .job-location")?.get_text(strip=True)
detail_url = card.select_one("a.job-link")?["href"]
```

### Wellfound (`wellfound.com`)
```python
cards = soup.select("div.job-card, .styles_jobCard__")
title = card.select_one("h3.title, .job-title")?.get_text(strip=True)
company = card.select_one(".company-name, .startup-name")?.get_text(strip=True)
location = card.select_one(".location, .job-location")?.get_text(strip=True)
detail_url = card.select_one("a.job-link")?["href"]
```

### Freshersworld (`freshersworld.com`)
```python
cards = soup.select("div.job-container, .job-list-item")
title = card.select_one("h3, .job-title")?.get_text(strip=True)
company = card.select_one(".company-name, .company")?.get_text(strip=True)
location = card.select_one(".location, .job-location")?.get_text(strip=True)
detail_url = card.select_one("a.apply-link, a.job-link")?["href"]
```

## Greenhouse / Lever / Workable / BambooHR (company ATS)

These share patterns. On company career page listing:
```python
# Greenhouse
cards = soup.select("div.opening, .job-post")
# Lever
cards = soup.select("div.posting, .posting")
# Workable
cards = soup.select("li.job, .job-listing")
# BambooHR
cards = soup.select("div.job-listing, .opening")
```

Detail page apply button selectors (used by `check_open.py`):
```python
APPLY_SELECTORS = [
    'a[href*="apply"]', 'button:contains("Apply")',
    '#apply-button', '.apply-button', '[data-qa="apply-button"]',
    'form[action*="apply"]'
]
```

## Search Query Templates

Build per-board query from config `roles` + `locations`:

```
# Naukri
https://www.naukri.com/{role}-jobs-in-{location}?experience=0

# Instahyre
https://instahyre.com/jobs?role={role}&location={location}&experience=0

# Cutshort
https://cutshort.io/jobs?role={role}&location={location}&experience=0

# Wellfound
https://wellfound.com/jobs?role={role}&location={location}&experience=entry

# Freshersworld
https://www.freshersworld.com/jobs/jobsearch/{role}-jobs-in-{location}
```

Replace spaces with `-` in role/location. Iterate over cross product of roles × locations.

## Rate Limits & Politeness

- Delay 2–3 seconds between requests to same domain
- Respect `robots.txt` (check `/robots.txt` before scraping)
- Rotate User-Agent from a small pool
- Stop on 429/403; back off exponentially
- Max 50 requests per domain per run

## Known Limitations

- Naukri/Instahyre often require login for full detail → use company name + title to find company career page directly
- Wellfound blocks aggressive scraping → use sparingly
- Freshersworld has lots of consultancy/agency postings → filter by company domain (prefer direct company careers)
- Many startup career pages are Greenhouse/Lever/Workable → `check_open.py` handles these well