# TechJobs360 — Job Category Improvements

A study of how jobs surface under each **category** on techjobs360.com (the
`/jobs/` "Browse all jobs" archive, the homepage *Browse by Category* cards and
the Job-Categories sidebar facet), and the fixes applied so the taxonomy reads
the way the best boards' do.

---

## 1. What the live site looked like (the study)

Pulling the live `/jobs/` Category facet and the homepage today, the top buckets
were:

| Category (as shown live)    | Jobs |
|-----------------------------|------|
| Other Tech                  | 2,484 |
| Software Engineering        | 1,789 |
| Project Management          | 1,616 |
| DevOps & SRE                | 1,499 |
| Data & AI                   | 1,298 |
| Backend Development         | 752  |
| QA & Testing                | 686  |
| Full Stack Development      | 598  |
| Fresher & Entry-Level       | 565  |
| **Genai**                   | 455  |
| …                           |      |

Two things stood out against best-practice job-board taxonomies (Naukri,
LinkedIn, Indeed all keep clean, properly-cased category labels and a small
"Other"):

1. **An ugly auto-cased label.** The GenAI category rendered as **"Genai"** — a
   WordPress title-case of its `genai` slug — sitting right in the top 10. The
   scraper's canonical label is `GenAI & LLM`, but once a term exists the code
   reused its id and never corrected the live name.
2. **"Other Tech" was the single largest category (2,484).** Common, clearly
   classifiable titles — *Network Engineer*, *Systems / Database Administrator*,
   *Security Architect*, *Data Architect*, *.NET / Rust / Scala Developer*,
   *Technical Project Manager* — were missing from the keyword sets and so fell
   through to the catch-all (or the generic *Software Engineering* bucket)
   instead of a specific, browsable category.

---

## 2. Fixes

### 2a. Heal canonical category display names (`Genai → GenAI & LLM`)

`CANONICAL_CATEGORY_NAMES` (in `job_scraper.py`) is a single source of truth
mapping every assignable **slug → the label it should show** (leaf roles, the
Fresher/Off-Campus tags, and the umbrella parents).

- `_rename_job_category_if_stale()` PATCHes a term's name when the live name
  differs from canonical. **Only the visible label changes — slug, term id and
  archive URL are untouched**, so every existing link keeps working.
- It runs in two places, so names heal without a dedicated migration:
  - **Per assignment** — `_get_or_create_job_category_id()` reconciles the name
    the first time it resolves a category in a run.
  - **Bulk, site-wide** — `normalize_category_names()` sweeps the whole
    taxonomy and is called from `ensure_category_hierarchy()`, which already
    runs on every scrape **and** in the weekly *Apply Category Hierarchy*
    workflow. So `Genai → GenAI & LLM` (and any other auto-cased term like
    `Qa Testing → QA & Testing`) is corrected on the next run with no new job.

### 2b. Expand role keywords to shrink "Other Tech"

`ROLE_KEYWORDS` gained high-confidence, mostly multi-word title phrases that
route common real titles to the right category:

- **Backend:** `.net / c# / c++ / scala / rust / django / rails / laravel /
  spring boot developer`
- **Frontend:** `next.js / nextjs / svelte developer`, `ui developer`
- **DevOps & SRE:** `network engineer`, `systems / system / linux / database
  administrator`, `cloud operations`, `release engineer`, `observability engineer`
- **Cybersecurity:** `security architect`, `iam engineer`, `grc analyst`,
  `vulnerability management`, `incident response`, `cloud security engineer`,
  `devsecops`
- **Data & AI:** `data architect`, `decision scientist`, `deep learning engineer`
- **UI/UX Design:** `design systems`, `service designer`, `motion designer`
- **Project Management:** `technical project manager`, `agile coach`,
  `release train engineer`
- **Full Stack / Software:** `mern/mean stack`, `software development engineer`,
  `member of technical staff`

These are **additive and safe**: `classify_job()` scores a title-phrase match at
+6 (vs. the `MIN_ROLE_SCORE` of 3) and breaks ties by `ROLE_PRIORITY`, so the
new phrases only *add* precision — they can't pull a job that doesn't contain
them, and existing classifications are unchanged (covered by regression tests).

---

## 3. Rolling it out to the existing backlog

New and re-scraped jobs pick up the better routing automatically. To apply
everything to the **live backlog**:

1. **Names:** trigger the **Apply Category Hierarchy** workflow (or wait for its
   weekly run / the next scrape) — `normalize_category_names()` heals every
   mis-cased term.
2. **Re-classification:** run **Backfill Job Categories** / **Categorise Live
   WordPress Jobs**, which reuse `classify_job()`, so backlog jobs move out of
   *Other Tech* into the now-matched specific categories. Categories are merged,
   never removed, so this stays idempotent.

## 4. Tests

`test_categories.py` — offline, no credentials needed:

```
python3 test_categories.py
```

Covers the new routing cases, regression cases for existing buckets, full
canonical-name coverage of every assignable slug, the `genai → GenAI & LLM`
mapping, and that the rename helper is a no-op when the name already matches.
