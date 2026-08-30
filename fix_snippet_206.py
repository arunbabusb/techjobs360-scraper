"""Deploy the TechJobs360 WordPress snippet (code-snippets snippet #206).

WHAT CHANGED IN v4.0.0 — AND WHY
--------------------------------
The previous version of this snippet injected its own JobPosting block into
<head> on every singular post. That block was the single largest policy
liability on the site, and it is now gone entirely rather than patched:

  * hiringOrganization.name fell back to the literal string
    "TechJobs360 Verified Employer". Google requires hiringOrganization to be
    the company offering the position; naming ourselves is Misrepresentation
    under the job posting content policies (false affiliation / unauthorised
    posting), which is manual-action territory.

  * hiringOrganization.sameAs was hardcoded to home_url('/') — so even when a
    real company name WAS resolved, the markup pointed at techjobs360.com as
    that employer's own identity.

  * directApply was hardcoded true. directApply means the application can be
    completed on our page without intermediate steps. Every job page's only
    apply link goes offsite to the employer's ATS, so the claim was false on
    every page, and Google verifies it by fetching the page.

  * It used the post's featured image as hiringOrganization.logo — our stock
    art presented as the employer's logo.

  * validThrough was posted+90 days here but posted+45 days in
    techjobs360_pipeline.py, so the two blocks on the same page disagreed.

techjobs360_pipeline.generate_rich_seo_job_content() already emits a correct,
complete JobPosting for every job it publishes: real employer name, real ATS
URL as sameAs, directApply False, and baseSalary only when the employer
actually stated one. That markup needs no help from here. A second JobPosting
block on the same page can only contradict it.

So this snippet no longer emits JobPosting at all. What it does emit —
breadcrumbs — now verifies that each crumb's target actually exists before
linking to it. The old version built crumb 3 as /category/<company-slug>/
unconditionally; none of those terms exist, so every job page shipped a
BreadcrumbList whose item 404s (invalid structured data) plus two matching
dead links in the body.

Also fixed here:
  * Ad label "Sponsored Opportunity" -> "Advertisement". The old label is not
    an approved AdSense label and, on a jobs site, reads as though the ad were
    a job opening — the encouraging-accidental-clicks pattern AdSense enforces
    against.
  * Placeholder ad slot IDs (9876543210 / 5555555555) removed. They rendered
    an "Advertisement" caption above a permanently blank box. A missing slot
    now suppresses the whole unit instead.
  * /job-dashboard/ and friends are now noindex — a logged-in user surface
    that renders empty for crawlers had no business in the index or sitemap.
  * Google News sitemap no longer receives job postings. Google News does not
    accept job listings; the sitemap was 133 job postings and zero articles.
  * WordPress core's wp-sitemap.xml is disabled (the SEO plugin's
    sitemap_index.xml is the canonical one) and /sitemap.xml now 301s to it
    instead of serving a 103KB HTML body under a 404 status.
  * Duplicate <title> and <meta name="robots"> tags are de-duplicated. Two SEO
    plugins are both writing the document head; see DUPLICATE HEAD TAGS below.
  * Baseline security headers (HSTS, nosniff, frame-ancestors, referrer
    policy), none of which were being sent.

DUPLICATE HEAD TAGS — READ THIS
-------------------------------
The head de-duplication below is a stopgap, not the fix. Two SEO plugins are
both emitting <title> and <meta name="robots">, and the real repair is to turn
one of them off in wp-admin. Until someone does that, this buffers the head and
keeps only the first of each duplicated tag, which is what a browser and every
crawler already do — so the behaviour is unchanged, the markup is just valid.
Remove TJ360_DEDUPE_HEAD (set it false) once a single SEO plugin owns the head.
"""

import base64
import json
import os
import urllib.error
import urllib.request

wp_url = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com").rstrip("/")
user = os.getenv("TECHJOBS_WP_USERNAME", "admin")
pwd = os.getenv("TECHJOBS_WP_APP_PASSWORD", "")
if not pwd:
    raise SystemExit("Set TECHJOBS_WP_APP_PASSWORD in your environment — do not hardcode credentials in this file.")
auth_str = base64.b64encode(f"{user}:{pwd}".encode("utf-8")).decode("utf-8")

php_code = r"""/**
 * Plugin Name: TechJobs360 SEO, Breadcrumbs & Ad Placement
 * Description: Verified breadcrumb structured data, compliant AdSense placement, crawl hygiene and security headers. Emits no JobPosting markup — the publishing pipeline owns that.
 * Version: 4.2.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// Set to false once a single SEO plugin owns the document head (see the
// DUPLICATE HEAD TAGS note in fix_snippet_206.py).
if (!defined('TJ360_DEDUPE_HEAD')) define('TJ360_DEDUPE_HEAD', true);

// ============================================================
// 1. BREADCRUMB STRUCTURED DATA (verified targets only)
// ============================================================
// NOTE: This deliberately emits NO JobPosting markup. techjobs360_pipeline.py
// writes a correct JobPosting into the post body at publish time. A second
// block here could only contradict it — which is exactly what v3.2.0 did.

/**
 * Resolve the employer name for a post, or '' when unknown.
 * Never invents a placeholder: an unknown employer must stay unknown rather
 * than becoming "TechJobs360 Verified Employer".
 */
function tj360_company_for(int $post_id): string {
    $comp = get_post_meta($post_id, '_company_name', true)
         ?: get_post_meta($post_id, 'fsp_employer', true);
    if (!$comp) {
        $title = get_the_title($post_id);
        if (strpos($title, ' at ') !== false) {
            $parts = explode(' at ', $title);
            $comp  = trim(end($parts));
        }
    }
    return is_string($comp) ? trim($comp) : '';
}

/**
 * Return a term archive URL only if the term actually exists.
 *
 * The previous version linked /category/<slug>/ unconditionally. Every one of
 * those 404s — including the hardcoded /category/software-engineer/ and the
 * misspelled /category/fresheres/ — which made the BreadcrumbList invalid and
 * put two dead links in the body of roughly 360 pages.
 */
function tj360_term_url_if_exists(string $name): string {
    if ($name === '') return '';
    foreach (['category', 'job_listing_category'] as $tax) {
        if (!taxonomy_exists($tax)) continue;
        $term = get_term_by('name', $name, $tax) ?: get_term_by('slug', sanitize_title($name), $tax);
        if ($term && !is_wp_error($term)) {
            $link = get_term_link($term);
            if (!is_wp_error($link)) return $link;
        }
    }
    return '';
}

add_action('wp_head', 'tj360_inject_breadcrumbs', 1);
function tj360_inject_breadcrumbs(): void {
    if (!is_singular(['post', 'job_listing'])) return;
    global $post;
    if (!$post) return;

    $items = [
        ['@type' => 'ListItem', 'position' => 1, 'name' => 'Home',      'item' => home_url('/')],
        ['@type' => 'ListItem', 'position' => 2, 'name' => 'Tech Jobs', 'item' => home_url('/jobs/')],
    ];

    // Only add the employer crumb when its archive genuinely exists.
    $comp = tj360_company_for($post->ID);
    $comp_url = tj360_term_url_if_exists($comp);
    if ($comp_url !== '') {
        $items[] = [
            '@type'    => 'ListItem',
            'position' => 3,
            'name'     => $comp . ' Jobs',
            'item'     => $comp_url,
        ];
    }

    $items[] = [
        '@type'    => 'ListItem',
        'position' => count($items) + 1,
        'name'     => get_the_title($post->ID),
        'item'     => get_permalink($post->ID),
    ];

    $breadcrumb_schema = [
        '@context'        => 'https://schema.org',
        '@type'           => 'BreadcrumbList',
        'itemListElement' => $items,
    ];

    echo "\n<!-- TechJobs360 breadcrumbs -->\n";
    echo '<script type="application/ld+json">'
       . json_encode($breadcrumb_schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)
       . "</script>\n";
}

// ============================================================
// 2. ADSENSE PLACEMENT & INTERNAL LINKS
// ============================================================

/**
 * Build one AdSense unit, or '' when no real slot ID is configured.
 *
 * v3.2.0 shipped placeholder defaults ('9876543210', '5555555555'), so an
 * unconfigured site rendered an "Advertisement" caption above a permanently
 * empty bordered box on every page. A missing slot now suppresses the unit.
 */
function tj360_ad_unit(string $option_key, string $format): string {
    $slot = trim((string) get_option($option_key, ''));
    if ($slot === '') return '';

    $pub_id = 'ca-pub-8459363476525914';

    // "Advertisement" is one of AdSense's approved labels. The previous
    // "Sponsored Opportunity" was not, and on a jobs site it implied the ad
    // itself was a job opening — which is the accidental-click pattern the
    // program policies prohibit.
    return '<div class="tj-ad-wrap tj360-ad-slot" style="margin:24px 0;text-align:center;min-height:90px;padding:12px;">
        <span style="display:block;font-size:10px;letter-spacing:1px;color:#5C6373;text-transform:uppercase;margin-bottom:6px;font-weight:700;">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . esc_attr($pub_id) . '"
             data-ad-slot="' . esc_attr($slot) . '"
             data-ad-format="' . esc_attr($format) . '"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';
}

add_filter('the_content', 'tj360_inject_ads_and_internal_links', 25);
function tj360_inject_ads_and_internal_links($content) {
    if (!is_singular(['post', 'job_listing']) || is_admin() || !in_the_loop() || !is_main_query()) {
        return $content;
    }
    global $post;
    if (!$post) return $content;

    $ad_top    = tj360_ad_unit('tjads_slot_display', 'auto');
    $ad_bottom = tj360_ad_unit('tjads_slot_article', 'rectangle,horizontal');

    // Internal links: only emit a chip whose target resolves. An empty company
    // previously produced a "More  Jobs" chip pointing at a 404.
    $chips = [];
    $comp     = tj360_company_for($post->ID);
    $comp_url = tj360_term_url_if_exists($comp);
    if ($comp_url !== '') {
        $chips[] = '<a href="' . esc_url($comp_url) . '" class="tj360-chip">More ' . esc_html($comp) . ' Jobs</a>';
    }
    $chips[] = '<a href="' . esc_url(home_url('/jobs/')) . '" class="tj360-chip">All India Tech Drives</a>';

    foreach (['software-engineering' => 'Software Engineer Roles',
              'freshers'             => '2026 Batch Freshers'] as $slug => $label) {
        $url = tj360_term_url_if_exists($slug);
        if ($url !== '') {
            $chips[] = '<a href="' . esc_url($url) . '" class="tj360-chip">' . esc_html($label) . '</a>';
        }
    }
    $chips[] = '<a href="https://t.me/techjobs360" target="_blank" rel="noopener" class="tj360-chip tj360-chip-tg">Join Telegram Alerts</a>';

    $internal_links = '<div class="tj360-seo-hubs" style="margin:30px 0 20px;padding:20px;background:#EEF2FF;border-radius:12px;border-left:4px solid #4F46E5;">
        <h4 style="margin:0 0 12px;font-size:16px;color:#0F172A;font-weight:700;">Explore More Tech Drives &amp; Off-Campus Jobs</h4>
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;">' . implode('', $chips) . '</div>
    </div>
    <style>.tj360-chip{background:#fff;color:#4F46E5;padding:6px 14px;border-radius:20px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #C7D2FE;display:inline-flex;align-items:center;}
    .tj360-chip-tg{background:#0284c7;color:#fff;border-color:#0284c7;}</style>';

    return $ad_top . $content . $ad_bottom . $internal_links;
}

// ============================================================
// 3. CRAWL HYGIENE
// ============================================================

/**
 * Keep user-surface and utility pages out of the index.
 * /job-dashboard/ was indexable AND in the sitemap while rendering empty for
 * any logged-out crawler.
 */
add_filter('wp_robots', 'tj360_noindex_utility_pages');
function tj360_noindex_utility_pages(array $robots): array {
    $noindex_slugs = ['job-dashboard', 'job-submitted', 'post-a-job', 'jobs-dashboard', 'cart', 'checkout'];
    if (is_page($noindex_slugs) || is_search() || is_404()) {
        $robots['noindex'] = true;
        $robots['follow']  = true;
        unset($robots['index']);
    }
    return $robots;
}

/** Core's wp-sitemap.xml duplicates the SEO plugin's sitemap_index.xml. */
add_filter('wp_sitemaps_enabled', '__return_false');

/**
 * 301 a drafted duplicate to the copy that survived.
 *
 * dedupe_job_urls.py drafted 59 duplicate URLs (software-engineer-at-cisco-2,
 * ai-engineer-2, ...). Drafting removes them from the index, but it also makes
 * them 404 for anyone holding the old link, which is worse than the duplicate
 * was. This recovers the link equity by sending them to their survivor.
 *
 * Deliberately a RULE, not the 59-entry map the script emits, so it also covers
 * any suffixed URL created before the slug guard landed, with nothing to
 * maintain.
 *
 * The safety property that makes this sound: it only ever fires on a 404, and
 * only when the un-suffixed slug resolves to something published. A live post
 * always wins. That matters because "technical-support-engineer-2" is a real,
 * distinct requisition, not a collision suffix — it is published, so it never
 * reaches this code, and it keeps its own URL.
 */
add_action('template_redirect', 'tj360_redirect_drafted_duplicates', 1);
function tj360_redirect_drafted_duplicates(): void {
    if (!is_404()) return;

    $path = trim(strtok($_SERVER['REQUEST_URI'] ?? '', '?'), '/');
    if ($path === '' || strpos($path, '/') !== false) return;

    // Only slugs that look like a WordPress collision suffix: name-2 ... name-12.
    if (!preg_match('/^(.+)-(\d{1,2})$/', $path, $m)) return;
    $base   = $m[1];
    $suffix = (int) $m[2];
    if ($suffix < 2 || $suffix > 12) return;
    // Leave years alone: "in-hand-salary-2026-2" must not collapse to a year.
    if (preg_match('/\d{4}$/', $base)) return;

    foreach (['post', 'job_listing'] as $post_type) {
        $found = get_posts([
            'name'             => $base,
            'post_type'        => $post_type,
            'post_status'      => 'publish',
            'numberposts'      => 1,
            'suppress_filters' => false,
        ]);
        if (!empty($found)) {
            wp_redirect(get_permalink($found[0]->ID), 301);
            exit;
        }
    }
}

/**
 * /sitemap.xml served a full 103KB HTML page under a 404 status — a textbook
 * soft 404 on the one URL crawlers probe by convention.
 */
add_action('template_redirect', 'tj360_sitemap_redirect', 0);
function tj360_sitemap_redirect(): void {
    $path = strtok($_SERVER['REQUEST_URI'] ?? '', '?');
    if ($path === '/sitemap.xml' || $path === '/sitemap-index.xml') {
        wp_redirect(home_url('/sitemap_index.xml'), 301);
        exit;
    }
}

/**
 * Google News does not accept job postings. The news sitemap was 133 job
 * postings and zero articles, which is a removal signal for the whole surface.
 *
 * NOTE: v4.0.0 of this snippet used wpseo_* filters here. This site runs
 * RANK MATH, not Yoast (confirmed from the rankmath/v1 REST namespaces and the
 * main-sitemap.xsl stylesheet), so those filters never fired and the news
 * sitemap was unchanged after deploy. These are Rank Math's documented hooks.
 *
 * Jobs are published as regular `post` records carrying a _company_name meta
 * key, so post type alone cannot separate them — the meta key is the reliable
 * discriminator, with the job_listing CPT excluded outright.
 */
function tj360_is_job_post($post_id): bool {
    if (get_post_type($post_id) === 'job_listing') return true;
    if (get_post_meta($post_id, '_company_name', true)) return true;
    if (get_post_meta($post_id, 'fsp_employer', true)) return true;
    return false;
}

/** True when the request being served is the news sitemap specifically. */
function tj360_is_news_sitemap_request(): bool {
    $uri = $_SERVER['REQUEST_URI'] ?? '';
    return strpos($uri, 'news-sitemap') !== false;
}

/**
 * rank_math/sitemap/entry fires for every URL before it is added. Returning a
 * falsy value drops it. Scoped to the news sitemap so job pages stay in the
 * regular post sitemap, where they belong — they should be indexed, just not
 * submitted to Google News.
 */
add_filter('rank_math/sitemap/entry', 'tj360_drop_jobs_from_news_sitemap', 10, 3);
function tj360_drop_jobs_from_news_sitemap($url, $type, $object) {
    if (!tj360_is_news_sitemap_request()) return $url;
    if ($type !== 'post') return $url;
    $post_id = is_object($object) ? ($object->ID ?? 0) : 0;
    if ($post_id && tj360_is_job_post($post_id)) {
        return false;
    }
    return $url;
}

/** Keep the job_listing CPT out of the news sitemap entirely. */
add_filter('rank_math/sitemap/exclude_post_type', 'tj360_exclude_jobs_post_type', 10, 2);
function tj360_exclude_jobs_post_type($exclude, $type) {
    if ($type === 'job_listing' && tj360_is_news_sitemap_request()) return true;
    return $exclude;
}

/**
 * Expose the job meta the maintenance scripts need over the REST API.
 *
 * WordPress does not return unregistered (and underscore-prefixed, therefore
 * protected) meta in REST responses. expire_closed_jobs.py filtered posts on
 * _company_name and so saw an empty meta object on every post — its first live
 * run reported "Checking 0 published job posts" and did nothing at all.
 * auth_callback keeps these readable but not writable by unprivileged users.
 */
add_action('init', 'tj360_register_job_meta');
function tj360_register_job_meta(): void {
    foreach (['_company_name', '_job_location', '_apply_url', '_source_ats', '_valid_through', '_job_closed'] as $key) {
        register_post_meta('post', $key, [
            'show_in_rest'  => true,
            'single'        => true,
            'type'          => 'string',
            'auth_callback' => function () { return current_user_can('edit_posts'); },
        ]);
    }
}

/**
 * Stopgap: two SEO plugins are both writing <title> and <meta name="robots">.
 * Keep the first of each; the real fix is disabling one plugin in wp-admin.
 */
if (TJ360_DEDUPE_HEAD) {
    add_action('template_redirect', function (): void {
        if (is_admin() || is_feed() || wp_doing_ajax()) return;
        ob_start('tj360_dedupe_head_tags');
    }, 1);
}
function tj360_dedupe_head_tags(string $html): string {
    $head_end = stripos($html, '</head>');
    if ($head_end === false) return $html;

    $head = substr($html, 0, $head_end);
    $rest = substr($html, $head_end);

    // Keep only the first <title>.
    $seen_title = false;
    $head = preg_replace_callback('#<title\b[^>]*>.*?</title>#is', function ($m) use (&$seen_title) {
        if ($seen_title) return '';
        $seen_title = true;
        return $m[0];
    }, $head);

    // Keep only the first <meta name="robots">.
    $seen_robots = false;
    $head = preg_replace_callback('#<meta\s+[^>]*name=(["\'])robots\1[^>]*>#is', function ($m) use (&$seen_robots) {
        if ($seen_robots) return '';
        $seen_robots = true;
        return $m[0];
    }, $head);

    return $head . $rest;
}

// ============================================================
// 4. SECURITY HEADERS & PRECONNECTS
// ============================================================
add_action('send_headers', 'tj360_security_headers');
function tj360_security_headers(): void {
    if (is_admin()) return;
    header('X-Content-Type-Options: nosniff');
    header('Referrer-Policy: strict-origin-when-cross-origin');
    header('X-Frame-Options: SAMEORIGIN');
    if (is_ssl()) {
        header('Strict-Transport-Security: max-age=31536000; includeSubDomains');
    }
}

add_action('wp_head', 'tj360_speed_dns_prefetch', 0);
function tj360_speed_dns_prefetch(): void {
    echo '<link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin>' . "\n";
    echo '<link rel="preconnect" href="https://googleads.g.doubleclick.net" crossorigin>' . "\n";
    echo '<link rel="dns-prefetch" href="https://pagead2.googlesyndication.com">' . "\n";
    echo '<link rel="dns-prefetch" href="https://api.indexnow.org">' . "\n";
}
"""


def main() -> int:
    payload = json.dumps({"code": php_code, "active": True}).encode("utf-8")
    req = urllib.request.Request(
        f"{wp_url}/wp-json/code-snippets/v1/snippets/206",
        data=payload,
        headers={
            "Authorization": f"Basic {auth_str}",
            "Content-Type": "application/json; charset=utf-8",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            data = json.loads(res.read().decode("utf-8"))
            print("Snippet 206 updated to v4.2.0. Active:", data.get("active"))
            return 0
    except urllib.error.HTTPError as e:
        # Never echo the request URL here: it is built from credentials-adjacent
        # config and ends up in CI logs.
        print(f"Deploy failed (HTTP {e.code}): {e.read().decode('utf-8', 'replace')[:400]}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
