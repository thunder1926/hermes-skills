# fresher-job-scout

Find and verify live fresher/entry-level full-time job openings. Outputs a verified table you can trust.

## What It Does

- Searches Indian job boards (Naukri, Instahyre, Cutshort, Wellfound, Freshersworld) for fresher/entry-level roles
- Filters: full-time only, 0–1 years experience, no internships, no senior roles
- Verifies each posting on the **company's own careers page** (not the job board)
- Drops closed/expired/error pages and postings with no apply button
- Enforces remote ratio: max 2 remote per 10 results (prefers onsite/hybrid)
- Deduplicates against `jobs_seen.csv` so you only see new opportunities
- Outputs a clean Markdown table: Company | Role | Location | Work Mode | Experience | Link | Posted/Closing | Checked On

## Install

```bash
# 1. Clone or copy the skill folder
cp -r fresher-job-scout ~/.hermes/skills/fresher-job-scout

# 2. Install Python dependencies
pip install requests beautifulsoup4 lxml pandas

# 3. First run creates config at ~/.config/fresher-job-scout/config.yaml
python -m fresher_job_scout
```

## Quick Start

```bash
# Interactive (prompts for locations, roles)
python -m fresher_job_scout

# With CLI args
python -m fresher_job_scout \
  --locations "Bangalore,Hyderabad,Pune" \
  --roles "Software Engineer,ML Engineer,Backend Developer,Data Engineer" \
  --limit 20

# Verify a single URL manually
python scripts/check_open.py "https://careers.company.com/job/123"
```

## Config File

Created at `~/.config/fresher-job-scout/config.yaml` on first run:

```yaml
locations:
  - Bangalore
  - Hyderabad
  - Remote
roles:
  - Software Engineer
  - ML Engineer
  - Backend Developer
  - Data Engineer
  - DevOps Engineer
remote_ratio: 2          # max remote per 10 results
job_boards:
  - https://www.naukri.com
  - https://instahyre.com
  - https://cutshort.io
  - https://wellfound.com
  - https://www.freshersworld.com
seen_file: ~/.local/share/fresher-job-scout/jobs_seen.csv
```

## Example Output

| Company | Role | Location | Work Mode | Experience | Link | Posted/Closing | Checked On |
|---------|------|----------|-----------|------------|------|----------------|------------|
| EverestIMS | Associate Software Engineer | Bengaluru | Onsite | 0-1 years | https://everestims.keka.com/careers/jobdetails/139169 | 2026-12-18 / unknown | 2026-12-19 |
| Inspired Infotech | Associate AI Engineer (Fresher) | Hyderabad | Onsite | 0-1 years | https://inspiredinfotech.com/jobs/associate-ai-engineer-fresher-hyderabad.html | 2026-12-15 / 2026-12-31 | 2026-12-19 |
| Merida Tech Minds | Flutter Developer Fresher | Bengaluru | Onsite | 0 years | https://cutshort.io/job/Flutter-Developer-Fresher... | 2026-12-10 / unknown | 2026-12-19 |

## Verification Script

`scripts/check_open.py` checks if a job URL is live:

```bash
# Single URL
python scripts/check_open.py "https://company.com/careers/job/123"
# Output: LIVE  https://...  Reason: ok  Checked: 2026-12-19

# Batch from file (one URL per line)
python scripts/check_open.py --batch urls.txt --json
# Output: JSON array with live/closed status
```

Exit codes: 0 = all live, 1 = any closed, 2 = any error.

## How Verification Works

1. Fetches the URL (follows redirects, 15s timeout)
2. Scans page text for closed keywords: "closed", "expired", "no longer accepting", "position filled", "applications are closed", etc.
3. Looks for apply button via CSS selectors and text patterns
4. Returns `live: true` only if page loads (2xx), no closed keywords, **and** apply button found

## Limitations

- **No LinkedIn** — ToS prohibits automated access
- **Job board HTML changes** — selectors in `references/job-sources.md` need occasional updates
- **Anti-bot** — Cloudflare/CAPTCHAs may block some boards; polite delays help
- **SME career pages** — small companies may only post on job boards; skill accepts board page if company page 404s but board has live apply button
- **Mixed experience postings** — some listings show multiple roles (0-2, 1-3, 3-6); filtered by minimum experience
- **Dates often missing** — posted/closing dates show "unknown" when not parseable
- **India-focused boards** — add more boards in config for other regions

## Files

```
fresher-job-scout/
├── SKILL.md                    # Main skill (this teaches the agent)
├── scripts/
│   └── check_open.py          # URL verification script
└── references/
    └── job-sources.md         # Board selectors, search patterns, rate limits
```

## Contributing

See [Hermes Skills Hub contribution guide](#hermes-skills-hub-contribution) below.

## License

MIT