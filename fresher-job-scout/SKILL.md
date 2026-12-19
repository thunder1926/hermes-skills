---
name: fresher-job-scout
description: Find and verify live fresher/entry-level job openings.
version: 0.1.0
author: Ayush Kumar (thunder1926), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [jobs, career, entry-level, verification, web-scraping]
    related_skills: []
---

# fresher-job-scout Skill

Find full-time fresher / entry-level / new-grad openings and verify each one is still open on the company's own careers page before listing it. Outputs a table with company, role, location, work mode, experience, link, posted/closing date, and checked-on date.

Does NOT apply to jobs, does NOT edit resumes, and never uses linkedin.com.

## When to Use

- User asks for "fresher jobs", "entry-level openings", "new grad roles", "graduate positions"
- User wants verified, still-open listings (not stale board scrapes)
- User needs a shortlist to review manually before applying

Don't use for:
- Internships, co-ops, apprenticeships, or roles requiring 2+ years experience
- Applying to jobs or tailoring resumes (ask first)
- LinkedIn scraping (prohibited by LinkedIn ToS)
- Senior or mid-level roles

## Prerequisites

- Python 3.9+ with `requests`, `beautifulsoup4`, `lxml`, `pandas`
- Config file at `~/.config/fresher-job-scout/config.yaml` (created on first run) with:
  - `locations`: list of preferred cities/regions (e.g., ["Bangalore", "Hyderabad", "Remote"])
  - `roles`: list of target role keywords (e.g., ["Software Engineer", "ML Engineer", "Data Engineer", "Backend Developer"])
  - `remote_ratio`: max remote jobs per 10 results (default: 2)
  - `job_boards`: list of board base URLs to search (see `references/job-sources.md`)
  - `seen_file`: path to `jobs_seen.csv` (default: `~/.local/share/fresher-job-scout/jobs_seen.csv`)
- Internet access to job boards and company career pages

Install deps:
```bash
pip install requests beautifulsoup4 lxml pandas
```

## Quick Reference

| Action | Command |
|--------|---------|
| Run search (interactive config) | `python -m fresher_job_scout` |
| Run with CLI args | `python -m fresher_job_scout --locations "Bangalore,Hyderabad" --roles "SWE,ML" --limit 20` |
| Verify a single URL | `python scripts/check_open.py "https://careers.company.com/job/123"` |
| Reset seen file | `rm ~/.local/share/fresher-job-scout/jobs_seen.csv` |

## Procedure

1. **Load config** — Read `~/.config/fresher-job-scout/config.yaml`. If missing, prompt user for locations, roles, and create it.
   *Completion: config dict populated with locations, roles, remote_ratio, job_boards, seen_file.*

2. **Load seen jobs** — Read `jobs_seen.csv` (columns: `job_id`, `company`, `role`, `url`, `first_seen`, `last_seen`, `status`).
   *Completion: set of seen job_ids loaded; new entries will be appended.*

3. **Search each job board** — For each board in `job_boards`:
   - Build search query from `roles` + `locations` + "fresher" OR "entry level" OR "new grad" OR "0-1 years"
   - Fetch listing page (respect `robots.txt`, add polite delay 2-3s between requests)
   - Parse job cards: extract title, company, location snippet, posting date, job detail URL
   - Filter: keep only full-time; drop if title/description contains "intern", "internship", "co-op", "2+ years", "3+ years", "senior", "lead", "principal", "staff"
   - Classify work mode: onsite/hybrid/remote from location text
   *Completion: raw candidate list per board, filtered for fresher full-time.*

4. **Enforce remote ratio** — Sort candidates: onsite/hybrid first, then remote. Keep at most `remote_ratio` remote jobs per 10 total.
   *Completion: candidate list respects remote cap.*

5. **Dedupe against seen** — Drop any candidate whose `job_id` (hash of company+role+url) exists in `jobs_seen.csv` with status ≠ "closed".
   *Completion: only new/previously-unseen jobs remain.*

6. **Verify each candidate on company careers page** — For each candidate:
   - Follow detail URL to company career site (not the job board)
   - Run `scripts/check_open.py` on the final URL
   - If check returns `live=True` and apply button found: keep, record `checked_on = today`
   - If check returns `live=False` or error/no-apply: drop, record `checked_on = today`, status="closed" in seen file
   *Completion: every listed job verified live on company site with apply button present.*

7. **Update seen file** — Append new entries to `jobs_seen.csv` with `first_seen=today`, `last_seen=today`, `status="live"`. Update `last_seen` for re-seen live jobs.
   *Completion: seen file current.*

8. **Output table** — Print markdown table:
   | Company | Role | Location | Work Mode | Experience | Link | Posted/Closing | Checked On |
   |---------|------|----------|-----------|------------|------|----------------|------------|
   *Completion: table rendered to stdout; user can copy-paste.*

9. **Ask before resume suggestions** — If user asks "should I apply?" or "tailor my resume", respond: "I can suggest resume tweaks — want me to?" and wait for yes.
   *Completion: no unsolicited resume edits.*

## Pitfalls

- **Some companies use ATS subdomains** (Keka, Greenhouse, Lever, Workable, BambooHR) → `check_open.py` handles these.
- **SMEs may only post on job boards** without a dedicated career page → if company page returns 404/500 but job board page has live apply button, keep with note "board-only".
- **Mixed experience in single posting** (e.g., AvancerPI shows 0-2, 1-3, 3-6) → filter by minimum experience mentioned; drop if min ≥ 2 years.
- **HTTP 500 on career page** (Jayam) → correctly flagged as closed/unreachable.
- **Instahyre/Cutshort are job boards, not company pages** → follow "Apply on company site" link if present; else verify board page directly.
- **Posted/closing dates often missing** → record "unknown" in table; use board's relative date if available.

## Verification

- Run skill with `--limit 5` and confirm:
  1. Output table has 7 columns + header
  2. Every row's Link opens a company career page (not job board) with an Apply button
  3. No row contains "intern", "2+ years", "senior" in Role
  4. Remote jobs ≤ 2 per 10 rows
  5. `jobs_seen.csv` updated with new entries and `checked_on` = today
  6. `scripts/check_open.py` run manually on a known-closed URL returns `live=False`