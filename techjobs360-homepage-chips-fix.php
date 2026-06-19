<?php
/**
 * Plugin Name: TechJobs360 Homepage Chips Fix
 * Description: Repoints the scrambled homepage quick-filter chips (location / category / skill) AND the "Browse by Category" cards to their correct destinations. Chips were wired to an unrelated keyword search (e.g. "Bengaluru" ran a Python search); category cards used a query param WP Job Manager doesn't recognize (?job_category=) and pointed at slugs that don't exist in the real taxonomy. Rewrites ONLY the two homepage shortcodes' output (cache-friendly, no full-page output buffer), then re-applies the same rewrite at the very end of the_content so no later plugin can revert it. Also adds a dark-mode contrast fix so blog/archive post cards stay readable instead of showing light text on a white card.
 * Version: 3.3.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// The homepage (TJ360 Pro theme) quick-filter chips were wired to a
// misaligned list of keyword searches: every chip's LABEL pointed at
// an unrelated ?search_keywords=... target. Clicking "Bengaluru" ran
// a Python search, "Hyderabad" ran Data Science, "Fresher" ran React,
// and so on. Observed live (label -> stale href -> correct target):
//
//   Bengaluru         /jobs/?search_keywords=Python            -> Bengaluru jobs
//   Hyderabad         /jobs/?search_keywords=Data+Science      -> Hyderabad jobs
//   Remote India      /jobs/?search_keywords=AI+ML             -> India region
//   Fresher Jobs      /jobs/?search_keywords=React             -> fresher category
//   Off-Campus        /jobs/?search_keywords=DevOps            -> off-campus category
//   Software Engineer /jobs/?search_keywords=Cloud             -> Software Engineer
//   Data Science      /jobs/?search_keywords=Renewable+Energy  -> Data Science
//   Internships       /jobs/?search_keywords=Cybersecurity     -> Internship
//
// The "Browse by Category" cards further down have a worse bug: their
// links use ?job_category=, a query param WP Job Manager has never
// recognized (the real one is ?job_listing_category=), so every card
// silently returned the unfiltered "every job" page. On top of that,
// most cards point at slugs (software-dev, data-analytics, design,
// research, networking, fintech, healthtech, renewable-energy) that
// were never created as real "job-categories" terms, so they could
// never have shown a job. tj360_homepage_category_card_rewrites()
// repoints all 12 cards at real, populated terms (keeping each card's
// icon/color slot) and relabels the few whose name no longer matches;
// tj360_category_card_live_counts() fills each card's "N jobs" badge
// from the term's live post count so it never goes stale.
//
// HOW THIS RUNS (and why it is safe for the cache)
// The chips live inside the [tj360_search_hero] shortcode and the
// cards inside [tj360_categories]. We hook 'do_shortcode_tag' and
// rewrite ONLY those two shortcodes' rendered HTML — small fragments,
// no whole-page output buffer. That means it runs WITH LiteSpeed /
// QUIC.cloud page cache (the corrected HTML is cached on first render,
// zero overhead after) and never touches any other URL on the site.
//
// WHY THERE'S A SECOND PASS ON the_content
// One of the other dozen active techjobs360-*/tj360-* plugins on this
// site (SEO/growth/automation helpers — exact one not identified, and
// it doesn't matter which) mutates 3 of the 12 category card labels
// (the ai-ml, cybersecurity and renewable-energy slots) AFTER our
// do_shortcode_tag filter runs, silently reverting just those names
// back to "Remote India" / "Internships" / "Data Science" while
// leaving the (already-fixed) href alone. Both hooks run the identical
// idempotent rewrite at PHP_INT_MAX priority — last filter wins — so
// whichever one fires last on a given request makes no difference, and
// re-running the rewrite on already-correct text is a harmless no-op.
// the_content is a normal WP content filter (not an output buffer), so
// this does not reintroduce the whole-page-buffer/cache problem above.
//
// HOW TO DEPLOY
//   wp-admin -> Plugins -> Add New -> Upload Plugin -> pick the zip
//   -> Install Now -> Activate. Then LiteSpeed Cache -> Toolbox ->
//   Purge All so the homepage is regenerated with the corrected HTML.
//   (Also installable via apply_homepage_chips_fix.py / the matching
//   GitHub Action, but wp-admin upload is the reliable path.)
// ============================================================

// Stale chip URL (path + query)  =>  correct destination. Keyed on the
// path+query so it matches whether the theme renders the href relative
// or absolute, and so chips that need a different base path (category /
// region archives, which live at the site root) can drop "/jobs/".
// Applied with strtr(): one simultaneous pass, no ordering collisions.
function tj360_homepage_chip_rewrites() {
    return array(
        '/jobs/?search_keywords=Python'           => '/jobs/?search_keywords=Bengaluru',
        '/jobs/?search_keywords=Data+Science'     => '/jobs/?search_keywords=Hyderabad',
        '/jobs/?search_keywords=AI+ML'            => '/?job_listing_region=india',
        '/jobs/?search_keywords=React'            => '/?job_listing_category=fresher',
        '/jobs/?search_keywords=DevOps'           => '/?job_listing_category=off-campus',
        '/jobs/?search_keywords=Cloud'            => '/jobs/?search_keywords=Software+Engineer',
        '/jobs/?search_keywords=Renewable+Energy' => '/jobs/?search_keywords=Data+Science',
        '/jobs/?search_keywords=Cybersecurity'    => '/jobs/?search_keywords=Internship',
    );
}

// Each "Browse by Category" card => [stale href path+query, correct
// href path+query, stale <span class="tj-category-card__name">...</span>
// (or null if the label is already correct), correct label HTML].
// Every card keeps its existing icon/color slot; only the href and
// (where needed) the visible name change. Target slugs are real
// "job-categories" terms with live jobs, chosen as the closest match
// to each card's original (fictional or scrambled) slug.
function tj360_homepage_category_card_rewrites() {
    $cards = array(
        array('job_category=software-dev',      'job_listing_category=software-engineering',  'Software Dev',         'Software Engineering'),
        array('job_category=cloud-devops',       'job_listing_category=cloud-devops',           null,                   null),
        array('job_category=data-analytics',     'job_listing_category=data-ai',                'Data &amp; Analytics', 'Data &amp; AI'),
        array('job_category=ai-ml',               'job_listing_category=data-science-ai',        'Remote India',         'Data Science &amp; AI'),
        array('job_category=cybersecurity',       'job_listing_category=security-compliance',    'Internships',          'Security &amp; Compliance'),
        array('job_category=mobile',              'job_listing_category=mobile-development',     'Mobile Dev',           'Mobile Development'),
        array('job_category=design',              'job_listing_category=product-design',         'UI/UX Design',         'Product &amp; Design'),
        array('job_category=renewable-energy',    'job_listing_category=devops-sre',             'Data Science',         'DevOps &amp; SRE'),
        array('job_category=research',            'job_listing_category=backend-development',    'R&amp;D',              'Backend Development'),
        array('job_category=networking',          'job_listing_category=data-engineering',       'Networking',           'Data Engineering'),
        array('job_category=fintech',              'job_listing_category=frontend-development',   'FinTech',              'Frontend Development'),
        array('job_category=healthtech',           'job_listing_category=full-stack-development', 'HealthTech',           'Full Stack Development'),
    );

    $rewrites = array();
    foreach ($cards as list($stale_query, $fixed_query, $stale_name, $fixed_name)) {
        $rewrites["/jobs/?{$stale_query}"] = "/?{$fixed_query}";
        if ($stale_name !== null) {
            $rewrites["<span class=\"tj-category-card__name\">{$stale_name}</span>"] =
                "<span class=\"tj-category-card__name\">{$fixed_name}</span>";
        }
    }
    return $rewrites;
}

/**
 * Shared rewrite pass, applied wherever the chip/card markup might show
 * up. Idempotent: running it again on already-corrected HTML is a no-op,
 * since the stale strtr() keys won't be found a second time.
 */
function tj360_homepage_apply_fixes($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    $rewrites = tj360_homepage_chip_rewrites() + tj360_homepage_category_card_rewrites();
    $html = strtr($html, $rewrites);
    return tj360_category_card_live_counts($html);
}

/**
 * Rewrite ONLY the two homepage shortcodes that render the chips and
 * the category cards. Surgical (small fragments, not the whole page)
 * and cache-friendly: the corrected HTML is what LiteSpeed caches, so
 * there is no per-request output buffer and no other URL is affected.
 */
function tj360_homepage_rewrite_shortcode($output, $tag, $attr) {
    static $targets = array('tj360_search_hero', 'tj360_categories');
    if (!in_array($tag, $targets, true)) {
        return $output;
    }
    return tj360_homepage_apply_fixes($output);
}
add_filter('do_shortcode_tag', 'tj360_homepage_rewrite_shortcode', PHP_INT_MAX, 3);

/**
 * Belt-and-suspenders re-run at the very end of the_content, scoped to
 * the front page's main loop only. See "WHY THERE'S A SECOND PASS"
 * above for why this exists — it guarantees our fix is the last thing
 * to touch the chip/card markup no matter what else on this site is
 * also rewriting category labels.
 */
function tj360_homepage_rewrite_content($content) {
    if (!is_front_page() || !in_the_loop() || !is_main_query()) {
        return $content;
    }
    return tj360_homepage_apply_fixes($content);
}
add_filter('the_content', 'tj360_homepage_rewrite_content', PHP_INT_MAX);

/**
 * Replace each category card's "Explore" / stale job count with the
 * live post count for the term its (already-corrected) href points to.
 * Each card anchor is matched as a self-contained unit bounded by its
 * own </a> (always present a few hundred chars in), so the match can
 * never run away across the document — and it only runs on the small
 * [tj360_categories] fragment, never the full page.
 */
function tj360_category_card_live_counts($html) {
    if (!function_exists('get_term_by') || strpos($html, 'tj-category-card') === false) {
        return $html;
    }
    return preg_replace_callback(
        '#<a\s+href="[^"]*\?job_listing_category=([a-z0-9-]+)"\s+class="tj-category-card"[^>]*>.*?</a>#s',
        function ($m) {
            $term = get_term_by('slug', $m[1], 'job_listing_category');
            $count = ($term && !is_wp_error($term)) ? (int) $term->count : 0;
            $label = $count > 0 ? number_format_i18n($count) . ' jobs' : 'Explore';
            return preg_replace(
                '#(<span class="tj-category-card__count">)[^<]*(</span>)#',
                '${1}' . $label . '${2}',
                $m[0]
            );
        },
        $html
    );
}

// ============================================================
// DARK-MODE READABILITY FOR BLOG / ARCHIVE POST CARDS
// In dark mode the site flips the global text colour to near-white
// (body color #e2e8f0), but Astra's blog/archive post cards
// (.ast-article-post) keep their default WHITE background — so the
// excerpt/body text renders light-on-white and is almost invisible
// (the unreadable "Uncategorized" cards seen on category/blog/search
// pages). Give those cards a dark surface and readable text so they
// match the rest of dark mode. Everything is scoped to
// [data-theme="dark"], so this is a complete no-op in light mode and
// touches nothing else. CSS only — printed once in <head>, no buffer.
// ============================================================
function tj360_darkmode_card_css() {
    echo '<style id="tj360-darkmode-card-fix">'
        . '[data-theme="dark"] .ast-article-post,'
        . '[data-theme="dark"] .ast-article-post .ast-article-inner{'
        . 'background:#1e293b !important;border-color:#334155 !important;}'
        . '[data-theme="dark"] .ast-article-post .entry-content,'
        . '[data-theme="dark"] .ast-article-post .ast-excerpt-container,'
        . '[data-theme="dark"] .ast-article-post .ast-excerpt-container p,'
        . '[data-theme="dark"] .ast-article-post .entry-content p{'
        . 'color:#e2e8f0 !important;}'
        . '[data-theme="dark"] .ast-article-post .entry-meta,'
        . '[data-theme="dark"] .ast-article-post .entry-meta a,'
        . '[data-theme="dark"] .ast-article-post .posted-on,'
        . '[data-theme="dark"] .ast-article-post .posted-on a,'
        . '[data-theme="dark"] .ast-article-post .cat-links,'
        . '[data-theme="dark"] .ast-article-post .cat-links a{'
        . 'color:#94a3b8 !important;}'
        . '</style>';
}
add_action('wp_head', 'tj360_darkmode_card_css', 99);
