# Job Board Sources for fresher-job-scout

Reference list of company career pages and public ATS feeds for parsing.
Update selectors when pages change their HTML.

## Boards Dropped

| Board | Reason |
|-------|--------|
| Naukri | robots.txt blocks AI crawlers (GPTBot, ClaudeBot, etc.) with `Disallow: /`. Terms do not clearly permit automated access by a non-browser tool. Dropped. |
| Wellfound | robots.txt disallows `/*?jobId=*` and `/*?jobSlug=*` — job detail URLs are blocked. Dropped. |
| Freshersworld | Complete robots.txt quoted below, but no terms-of-service text with URL could be verified. Dropped per requirement. |
| Instahyre | robots.txt returns 301 redirect; cannot verify automated access policy. Dropped. |
| Cutshort | robots.txt disallows `/view/j/` and `/apply/` — cannot verify job details. Dropped. |
| LinkedIn | ToS prohibits automated access — never used. Dropped. |

### Freshersworld complete robots.txt (`https://www.freshersworld.com/robots.txt`)

```
User-agent: *
Allow:/
Allow:/user/PremiumServices
Allow:/user/password
Allow:/user/register
Allow:/user/p3_login
Allow:/user/login

Disallow:/user/
Disallow:/mobile/
Disallow:/user/register/mail/
Disallow:/in/
Disallow:/private-in/
Disallow:/indeed_jobs/
Disallow:/indeed_jobs
Disallow:/forum
Disallow:/Apply_Status
Disallow:/Get_Job_Apply_Status
Disallow:/GetBranchesBasedOnCourses
Disallow:/start/job-discussion
Disallow:/images
Disallow:/pages
Disallow:/jobspreview/
Disallow:/printpage
Disallow:/content/
Disallow:/member
Disallow:/view
Disallow:/searchbytag/
```

`User-agent: *\nAllow:/` explicitly allows all crawling. However, no terms-of-service text with URL could be found to confirm automated access is permitted. Dropped per requirement.

## Main Sources: Company Career Pages and ATS APIs

Job postings are verified on the employer's own domain or a public ATS job feed. Known ATS domains:

- `greenhouse.io` / `boards.greenhouse.io` — public API at `https://boards-api.greenhouse.io/v1/boards/{company}/jobs/{id}`
- `lever.co` / `jobs.lever.co` — public API at `https://api.lever.co/v0/postings/{company}?mode=json`
- `workable.com` / `apply.workable.com`
- `bamboohr.com`
- `recruitee.com`
- `keka.com`

## Search Pattern

Use web search to find company career pages:

```
site:careers.example.com "fresher" OR "entry level" OR "new grad" OR "0-1 years"
site:jobs.example.com "fresher" OR "entry level"
site:boards.greenhouse.io "fresher" OR "entry level"
site:jobs.lever.co "fresher" OR "entry level"
```

Replace `example.com` with the target employer's domain.

## Rate Limits & Politeness

- Delay 2–3 seconds between requests to the same domain
- Respect `robots.txt` (check `/robots.txt` before fetching)
- Honest User-Agent: `fresher-job-scout/0.1.0` — never spoofs a browser
- Stop on 429/403; back off exponentially
- Max 50 requests per domain per run

## Known Limitations

- JS-rendered career pages (Workday, etc.) often return HTTP 429 or render only via JavaScript. `check_open.py` cannot verify these from static HTML. They return `unreachable` (rate-limited) or `unverified` (no static proof).
- Company career pages vary widely; some block automated access or require login.
- Posted/closing dates often missing — shown as "unknown".