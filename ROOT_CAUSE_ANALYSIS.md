# TechJobs360 — Root Cause Analysis & Prevention Plan

**Period:** 2026-06-03 / 2026-06-04 (overnight session)
**Total bugs identified:** 8 distinct failures across scrapers, infrastructure, and data quality
**Bottom line:** Every issue traces to ONE meta-cause — **no central quality gate at the moment a job_listing is created**. Six different scrapers ran independently with no shared validation. Everything else cascades from that.

---

## The 8 failures observed

| # | Symptom | Scale |
|---|---|---|
| 1 | CSS + JSON-LD embedded in `post_content`, rendering as raw text on mobile | 4,546 jobs |
| 2 | HTML-entity-encoded markup stored as text (`&lt;div&gt;`) | 2,265 jobs |
| 3 | Same job posted 5-13× by competing scrapers | 4,720 dup-jobs |
| 4 | All scraper sources silently disabled (`tj360_sources_settings` overwritten to all-false) | 15 sources |
| 5 | `wp_mail()` returning FALSE; subscribers waiting weeks for unsent confirmation emails | 2 alert-subscribers stuck since April |
| 6 | Stale mu-plugin scrapers still scheduled + running | 2 mu-plugins |
| 7 | 94% of jobs uncategorized, 72% had no region tag | 10,215 + 7,776 |
| 8 | HTML entities baked into job titles (`&amp;#8211;`) | 663 titles |

---

## The 5-whys, per failure

### #1 CSS pollution (the most visible bug — from your mobile screenshots)

```
Symptom:    "tjobs-header-card{padding:1.1rem;…}" rendering as visible text
            on the job page
Why?        Job's post_content stored a <style id="tjobs360-styles"> block
            and an inline JSON-LD <script>. Mobile theme stripped the <style>
            tag from the rendered HTML, leaving the raw CSS as text in the
            body.
Why was it in post_content?
            Two separate scrapers embedded it:
            (a) The Python scraper in THIS repo (job_scraper.py:1683) — fixed in
                commit 9638765.
            (b) A separate Azure-hosted Python scraper at 20.55.87.128 using
                `python-requests/2.34.2` UA, which we still don't have access
                to (it's not in your GitHub or your server).
Why did (b) succeed?
            It had a valid admin app password and was POSTing to
            /wp-json/wp/v2/job-listings using direct $wpdb->insert() inside
            WordPress, bypassing all WP filter hooks.
Why was that possible?
            No allowlist at the network layer. No app-password rotation policy.
            No alerting on unknown insert sources.
Why did nobody notice?
            No daily quality report. No mail. Pollution accumulated for ~7 days
            until you spotted it visually.
```

### #2 HTML-entity-encoded content (Samsara screenshot)

```
Symptom:    Job page shows "<div class=\"content-intro\"><p><span style=…"
            as visible text, not as rendered HTML.
Why?        post_content was stored as "&lt;div class=&quot;content-intro&quot;&gt;…"
            — entity-encoded. WordPress wpautop wrapped the entity text in
            <p>…</p>, so the browser decoded the entities to display text,
            not parse as HTML elements.
Why was content entity-encoded?
            Greenhouse boards-api returns the `content` field of jobs already
            HTML-entity-encoded in their JSON response. India Sources plugin
            passed it straight to wp_kses_post() which sanitizes HTML but
            doesn't decode entities. Result: encoded text saved as-is.
Why didn't the plugin decode it?
            The plugin assumed every ATS returns plain HTML. Greenhouse is the
            exception. Lever and Ashby both return raw HTML. Greenhouse-only
            corner case not covered by the original implementation.
Why didn't validation catch it?
            No insert-time check for "post_content starts with &lt;". No
            quality test runs on inserted jobs.
```

### #3 Duplicate jobs (4,720 of them)

```
Symptom:    "Data Labeling Specialists" @ Workada appearing 13 times. Same
            for many other titles.
Why?        Six different scrapers running:
              tj360_scrape, tj360_scrape_jobs (job-engine.php mu-plugin),
              tj360_scraper_event (cron-ranmed.php mu-plugin),
              tj360_is_run_scrape (India Sources),
              tj360pro_run_scraper / tj360pro_scrape_jobs (Automation Pro),
              + GitHub Actions Python scraper.
Why so many?
            Different deployments added over time. job-engine.php hadn't run
            since May 27. cron-ranmed.php was Remotive-only and fully
            duplicated by Automation Pro. No removal when the new replacement
            went live.
Why didn't cross-scraper dedup work?
            Each scraper had its OWN dedup logic (by external_id) but didn't
            check what OTHER scrapers had inserted. No global dedup hook.
Why was there no global dedup?
            Same reason as everything else: no central insert gate.
```

### #4 All sources silently disabled

```
Symptom:    /wp-json/tj360/v1/sources returned 0 enabled sources. New jobs
            stopped flowing through the scrapers that respect that toggle.
Why?        The POST handler in techjobs360-channel-poster.php reads
            $r->get_param('sources') and runs sanitize over an array. If the
            input array is empty/null, sanitize sets EVERY key to false.
Why was the input empty?
            Earlier exploratory probes (mine, possibly others) POSTed bodies
            with the wrong key name. The handler accepted them, ran sanitize,
            and silently overwrote all settings to false. Returned
            success:true regardless.
Why did the handler accept bad input silently?
            No validation: it didn't check whether 'sources' was actually
            present or non-empty before writing.
```

### #5 wp_mail() returning FALSE → no alert emails

```
Symptom:    Growth Suite shows configured alerts, no emails arrive at
            subscribers (2 stuck unconfirmed for weeks).
Why?        wp_mail() returns FALSE with "Could not instantiate mail
            function" error.
Why?        Hosting's PHP mail() binary is non-functional (sendmail disabled
            or misconfigured at the OS level — common on shared cPanel).
Why no SMTP fallback?
            No WP Mail SMTP / FluentSMTP / similar plugin installed. WordPress
            default behavior is to silently log mail failures, not surface
            them.
Why did nobody notice?
            Growth Suite's send_digest_emails() calls wp_mail() but never
            checks the return value. Failures go to PHP's error log only.
            No alerting.
```

### #6 Stale mu-plugin scrapers

```
Symptom:    techjobs360-job-engine.php (38KB) last ran May 27. Still
            consuming WP-Cron slots. cron-ranmed.php duplicating Remotive
            already covered by Automation Pro.
Why?        Added during previous sessions, never removed when replaced.
Why?        No process to retire deprecated scrapers. mu-plugins auto-load
            with no enable/disable UI.
```

### #7 Categorization gaps (94% uncategorized)

```
Symptom:    "Other Tech" became the largest category by far. 65% of jobs
            had no specific category. Sub-regions (Bangalore, Hyderabad)
            had 0 jobs each.
Why?        The scrapers don't classify on insert — they just dump into
            job_listing with company/location meta. There's no auto-tag rule
            running on save.
Why?        Each scraper handles classification differently (or not at all).
            No shared classifier.
```

### #8 HTML entities in titles

```
Symptom:    Titles like "Senior Software Engineer &amp;#8211; Cloud" rendering
            with literal entities visible.
Why?        Source APIs return entity-encoded titles in some cases (Reed.co.uk,
            Greenhouse). Scrapers passed them through raw.
Why?        Decoding wasn't in any of the scraper code paths.
```

---

## The ONE meta-cause

Every issue above traces to a single architectural gap:

> **There is no central quality gate at the moment a job_listing is created.**

Each scraper makes its own decisions about validation, deduplication, categorization, and content encoding. The result is N×M complexity (N scrapers × M concerns), with predictable gaps wherever any scraper missed any concern.

A working system needs ONE chokepoint where every job_listing — regardless of which scraper inserted it — passes through the SAME validation, normalization, and quality gating before it's published.

---

## Prevention plan — what's now in place

### Layer 1 — Network: `.htaccess` allowlist

POST/PUT/PATCH/DELETE to `/wp-json/wp/v2/job-listings` now require User-Agent matching `TechJobs360Scraper-final` OR `WordPress/*`. Everything else gets 403 before WordPress sees the request. **Stops external rogue scrapers (like the Azure one) at the door.**

### Layer 2 — Pre-insert filter: `mu-plugins/tj360-scraper-trace.php`

`wp_insert_post_data` filter runs on every job_listing create/update. Currently:
- Logs every insert (IP, UA, REST endpoint, content size, pollution markers) to `/wp-content/tj360-scraper-trace.log`
- Strips embedded `<style>` + JSON-LD from incoming content

**Catches anything that uses `wp_insert_post()`** — i.e. any well-behaved plugin.

### Layer 3 — Post-insert sweep: `mu-plugins/tj360-continuous-strip.php`

Per-minute WP-Cron task scans for known pollution patterns and strips them via direct SQL UPDATE. Currently handles three patterns:
- `<style id="tjobs360-styles">` (Azure polluter)
- Embedded JobPosting JSON-LD
- HTML-entity-encoded content (`&lt;div…`, Greenhouse pattern)

**Catches anything that uses direct `$wpdb->insert()`** — i.e. scrapers that bypass WP hooks entirely. Pollution survives at most ~60 seconds.

### Layer 4 — Mail: `mu-plugins/tj360-mail-fix.php`

Overrides PHPMailer to use local Exim SMTP. Replaces the broken sendmail path. `wp_mail()` now works → alert system can send.

### Layer 5 — Cron hygiene

Stale scraper hooks unscheduled (`tj360_scrape`, `tj360_scrape_jobs`, `tj360_scraper_event`). Stale mu-plugin scrapers neutralized (no-op stubs). Originals preserved as `.disabled-content.txt` for rollback.

---

## What's still missing — the next gap to close

A **daily quality report email** to the admin so any new failure is noticed within 24h instead of accumulating for a week. This is the visibility piece. Building it next.

---

## Standing recommendations (require user action)

1. **Revoke every app password except the one GitHub Actions uses.** The Azure polluter had a valid admin password. We don't know which one. Easiest fix: revoke them all, regenerate just the ones you actively need.
2. **Enable 2FA** on the `admin` user.
3. **Audit your Azure account** for any forgotten VMs / Functions / Container Apps around IP `20.55.87.128` — those are running the polluter scraper from somewhere.
4. **Settle on a single SEO plugin** for JobPosting schema. Currently three plugins compete: Automation Pro, RankMath (with my fix), and SEO Enhancer. Schema sometimes shows up duplicated.
