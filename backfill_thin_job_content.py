"""
Backfill thin job posts up to the 3,000-word SEO floor.

techjobs360_pipeline.py now refuses to *publish* any new job post below
MIN_CUSTOM_CONTENT_WORDS (see generate_rich_seo_job_content / publish_job_post), but that
gate only applies going forward. Job posts already live on the site — published
before this change — were written with the old, much shorter template and are
not touched retroactively by that fix.

This script finds existing job posts, measures their current word count, and
regenerates + republishes the ones below the floor using the same
generate_rich_seo_job_content() the live pipeline uses — so a backfilled post
is indistinguishable from a freshly scraped one.

Identifying job posts: the pipeline's own `_company_name` post meta is NOT
exposed by the public WP REST API (WordPress only returns meta keys explicitly
registered with `show_in_rest`), so it can't be used to filter posts remotely.
Instead this script uses the Tier-1 "company" category that resolve_job_categories()
always assigns to every job post — exactly one of tcs-jobs, infosys-jobs,
cognizant-jobs, harman-jobs, google-jobs, amazon-jobs, accenture-jobs, wipro-jobs,
capgemini-jobs, cisco-jobs, oracle-jobs, or the mnc-tech-jobs fallback — which IS
visible via REST as ordinary category terms. If you rename or reorganise those
categories, update JOB_COMPANY_CATEGORY_SLUGS below to match.

SAFETY: this rewrites the content of already-published, live posts. That is a
real, hard-to-reverse action on production content, so:
  - Defaults to --dry-run: reports what WOULD change, writes nothing.
  - Pass --apply to actually PATCH posts.
  - Use --limit N while testing to update only a handful first.
  - Requires the same TECHJOBS_WP_* environment variables as the pipeline.

Usage:
    python backfill_thin_job_content.py                 # dry run, all thin posts
    python backfill_thin_job_content.py --limit 5        # dry run, first 5
    python backfill_thin_job_content.py --apply          # actually update
    python backfill_thin_job_content.py --apply --limit 20
"""
import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.request

from techjobs360_pipeline import (
    WP_URL,
    wp_headers,
    log,
    generate_rich_seo_job_content,
    _visible_word_count,
    MIN_CUSTOM_CONTENT_WORDS,
)


# The Tier-1 category slugs resolve_job_categories() assigns — every job post gets
# exactly one of these, so together they exactly identify "this post is a job post".
JOB_COMPANY_CATEGORY_SLUGS = [
    'tcs-jobs', 'infosys-jobs', 'cognizant-jobs', 'harman-jobs', 'google-jobs',
    'amazon-jobs', 'accenture-jobs', 'wipro-jobs', 'capgemini-jobs', 'cisco-jobs',
    'oracle-jobs', 'mnc-tech-jobs',
]


def get_job_category_ids():
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100&_fields=id,slug")
    with urllib.request.urlopen(req, timeout=20) as res:
        cats = json.loads(res.read())
    ids = [c['id'] for c in cats if c['slug'] in JOB_COMPANY_CATEGORY_SLUGS]
    found_slugs = {c['slug'] for c in cats if c['slug'] in JOB_COMPANY_CATEGORY_SLUGS}
    missing = set(JOB_COMPANY_CATEGORY_SLUGS) - found_slugs
    if missing:
        log(f"  [WARN] These job categories don't exist on the site: {sorted(missing)}")
    return ids


def fetch_job_posts(per_page=100):
    """Page through all published posts in one of the job company categories."""
    category_ids = get_job_category_ids()
    if not category_ids:
        log("  [ERR] No job categories found — cannot identify job posts.")
        return []

    posts = []
    page = 1
    cats_param = ','.join(str(i) for i in category_ids)
    while True:
        url = (
            f"{WP_URL}/wp-json/wp/v2/posts"
            f"?per_page={per_page}&page={page}&status=publish&categories={cats_param}"
            f"&_fields=id,link,title,content"
        )
        req = urllib.request.Request(url, headers=wp_headers())
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                batch = json.loads(res.read())
        except urllib.error.HTTPError as e:
            if e.code == 400 and page > 1:
                break  # past the last page
            raise
        if not batch:
            break
        posts.extend(batch)
        if len(batch) < per_page:
            break
        page += 1
    return posts


def strip_html(text):
    text = re.sub(r'(?is)<script.*?</script>', ' ', text or '')
    text = re.sub(r'(?is)<style.*?</style>', ' ', text)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = html.unescape(text)
    return re.sub(r'\s+', ' ', text).strip()


# Different generations of the content pipeline used different labels for the same
# specifications-card fields (e.g. "Employer / Company:" vs "Hiring Enterprise:").
# Try every known variant so extraction works across all of them.
FIELD_LABEL_VARIANTS = {
    'company': ['Employer / Company:', 'Hiring Enterprise:', 'Employer:', 'Company:'],
    'location': ['Work Location:', 'Primary Location:', 'Location:'],
    'salary': ['Annual CTC Package:', 'Compensation Range:', 'CTC Package:', 'Salary:'],
}


def extract_field(html, label_variants):
    for label_text in label_variants:
        m = re.search(
            re.escape(label_text) + r'.*?<strong[^>]*>(.*?)</strong>',
            html, flags=re.S,
        )
        if m:
            return strip_html(m.group(1))
    return ''


def extract_apply_url(html):
    # Prefer a link whose visible text says "Apply" and points off-site (a real employer
    # portal), since some older posts point their "Apply" CTA at our own /jobs/ page.
    candidates = re.findall(r'<a href="(https?://[^"]+)"[^>]*>([^<]{0,80})</a>', html, flags=re.S)
    off_site = [href for href, text in candidates if 'apply' in text.lower() and 'techjobs360.com' not in href]
    if off_site:
        return off_site[0]
    any_apply = [href for href, text in candidates if 'apply' in text.lower()]
    return any_apply[0] if any_apply else ''


def extract_job_fields(post):
    """Recover company/location/salary/apply_url/description from an existing post's
    rendered HTML, since the pipeline's custom post meta is not exposed via REST."""
    html = post.get('content', {}).get('rendered', '') if isinstance(post.get('content'), dict) else ''
    title = post.get('title', {}).get('rendered', '') if isinstance(post.get('title'), dict) else ''

    company = extract_field(html, FIELD_LABEL_VARIANTS['company'])
    location = extract_field(html, FIELD_LABEL_VARIANTS['location'])
    salary = extract_field(html, FIELD_LABEL_VARIANTS['salary'])
    apply_url = extract_apply_url(html)
    # A generic internal link (e.g. our own /jobs/ page) isn't a useful apply_url —
    # fall back to the post's own permalink instead of preserving a placeholder link.
    if not apply_url or 'techjobs360.com' in apply_url:
        apply_url = post.get('link', '')

    # Best-effort description: look for a lead/summary paragraph near the top of the
    # article (several template generations use different section names for this),
    # else just take the first chunk of visible body text.
    desc_match = re.search(
        r'(?:Role Overview|Executive Summary|Strategic Mission).*?<p[^>]*>(.*?)</p>', html, flags=re.S,
    )
    description = strip_html(desc_match.group(1)) if desc_match else strip_html(html)[:600]

    return {
        'title': strip_html(title),
        'company': company,
        'location': location,
        'salary': salary,
        'apply_url': apply_url,
        'description': description,
    }


def update_post_content(post_id, new_content):
    payload = {'content': new_content}
    req = urllib.request.Request(
        f"{WP_URL}/wp-json/wp/v2/posts/{post_id}",
        data=json.dumps(payload).encode('utf-8'),
        headers=wp_headers(),
        method='POST',  # WP REST API treats POST-to-existing-ID as an update
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--apply', action='store_true', help='Actually update posts (default: dry run, no writes).')
    parser.add_argument('--limit', type=int, default=None, help='Only process the first N thin posts found.')
    args = parser.parse_args()

    log(f"Fetching job posts from {WP_URL} ...")
    posts = fetch_job_posts()
    log(f"Found {len(posts)} job posts (in a Tier-1 company category).")

    thin = []
    for p in posts:
        raw_html = p.get('content', {}).get('rendered', '') if isinstance(p.get('content'), dict) else ''
        wc = _visible_word_count(raw_html)
        if wc < MIN_CUSTOM_CONTENT_WORDS:
            thin.append((p, wc))

    log(f"{len(thin)} of {len(posts)} job posts are below the {MIN_CUSTOM_CONTENT_WORDS}-word SEO floor.")
    if not thin:
        log("Nothing to do.")
        return

    if args.limit:
        thin = thin[:args.limit]
        log(f"Limiting this run to the first {len(thin)} thin post(s).")

    mode = "APPLY (writing changes)" if args.apply else "DRY RUN (no changes will be written)"
    log(f"Mode: {mode}")

    updated, failed = 0, 0
    for p, old_wc in thin:
        post_id = p['id']
        job = extract_job_fields(p)

        new_content = generate_rich_seo_job_content(job)
        new_wc = _visible_word_count(new_content)

        log(f"  [{post_id}] '{job['title'][:60]}' — {old_wc} -> {new_wc} words"
            + ("" if args.apply else "  (dry run, not written)"))

        if args.apply:
            try:
                update_post_content(post_id, new_content)
                updated += 1
            except Exception as e:
                log(f"    [ERR] Failed to update post {post_id}: {e}")
                failed += 1

    if args.apply:
        log(f"Done. Updated {updated} post(s), {failed} failure(s).")
    else:
        log(f"Dry run complete. {len(thin)} post(s) would be updated. Re-run with --apply to write changes.")


if __name__ == "__main__":
    sys.exit(main())
