<?php
/**
 * Plugin Name: TechJobs360 Homepage Chips Fix
 * Description: Repoints the homepage quick-filter chips and "Browse by Category" cards to their correct destinations/labels, and fixes dark-mode contrast on blog/archive post cards. Anchors every fix on a stable identifier (the chip's label, the card's URL slug) rather than an exact snapshot of the broken HTML, and applies it via a front-page-only output buffer so it always wins no matter how the homepage assembles its markup.
 * Version: 3.4.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY v3.4.0
// v3.2.0/v3.3.0 hooked 'do_shortcode_tag' (for [tj360_search_hero] /
// [tj360_categories]) and 'the_content', both at PHP_INT_MAX, keyed on
// the EXACT stale HTML observed at the time. Live re-verification after
// the v3.3.0 rollout showed neither hook ever fired on the real
// homepage render — the corrected HTML never made it to the page at
// all, fresh or cached. The homepage's hero/category markup isn't
// reachable through do_shortcode() or the_content() the way it was
// assumed to be (most likely the front-page template calls the render
// functions directly). On top of that, the exact "stale" strings had
// already drifted (e.g. the "Data Science" chip's bad href changed
// from one wrong target to another), so a fix keyed to one frozen
// snapshot would keep breaking anyway.
//
// v3.4.0 fixes both problems:
//   1. Anchor every rewrite on something that does NOT drift: each
//      chip is identified by its own visible LABEL (not its broken
//      href), each category card by the URL SLUG in its href (not its
//      broken label). We overwrite the other half unconditionally, so
//      it self-heals regardless of what the current wrong value is.
//   2. Apply it via a front-page-only output buffer, started as early
//      as possible (template_redirect, priority -9999) so it wraps
//      *everything* else that runs during the request — including any
//      other plugin's own late content rewriting — and is the last
//      thing to touch the HTML before it's sent to the browser (and
//      cached by LiteSpeed). Scoped strictly to is_front_page(); every
//      other URL on the site is completely untouched. The work itself
//      is a handful of cheap string/regex passes over one page, and
//      only runs on a cache MISS (LiteSpeed serves the cached, already
//      -corrected HTML on every hit afterward) — not a repeat of the
//      heavier whole-site output-buffer mistakes of the past.
//   3. The do_shortcode_tag/the_content hooks stay in place too
//      (harmless, idempotent, near-zero cost) in case any of this
//      markup is ever legitimately rendered elsewhere via the actual
//      shortcodes.
// ============================================================

// Visible chip label => correct destination (path + query). The label
// is what a visitor reads and is never wrong; only the href drifts, so
// we always force it from this table regardless of its current value.
function tj360_homepage_chip_targets() {
    return array(
        'Fresher Jobs'      => '/?job_listing_category=fresher',
        'Off-Campus'        => '/?job_listing_category=off-campus',
        'Bengaluru'         => '/jobs/?search_keywords=Bengaluru',
        'Hyderabad'         => '/jobs/?search_keywords=Hyderabad',
        'Remote India'      => '/?job_listing_region=india',
        'Software Engineer' => '/jobs/?search_keywords=Software+Engineer',
        'Data Science'      => '/jobs/?search_keywords=Data+Science',
        'Internships'       => '/jobs/?search_keywords=Internship',
    );
}

// Category card URL slug => correct display name. The slug in the href
// is the stable, correct part; the visible name is what occasionally
// shows the wrong text, so we always force it from this table.
function tj360_homepage_card_names() {
    return array(
        'software-engineering'   => 'Software Engineering',
        'cloud-devops'           => 'Cloud &amp; DevOps',
        'data-ai'                => 'Data &amp; AI',
        'data-science-ai'        => 'Data Science &amp; AI',
        'security-compliance'    => 'Security &amp; Compliance',
        'mobile-development'     => 'Mobile Development',
        'product-design'         => 'Product &amp; Design',
        'devops-sre'             => 'DevOps &amp; SRE',
        'backend-development'    => 'Backend Development',
        'data-engineering'       => 'Data Engineering',
        'frontend-development'   => 'Frontend Development',
        'full-stack-development' => 'Full Stack Development',
    );
}

/**
 * Force every "Popular:" chip's href to match its own label, no matter
 * what the current (possibly wrong, possibly drifted) href is.
 */
function tj360_homepage_fix_chips($html) {
    if (strpos($html, 'class="tj-tag"') === false) {
        return $html;
    }
    $targets = tj360_homepage_chip_targets();
    return preg_replace_callback(
        '#<a href="[^"]*" class="tj-tag">([^<]+)</a>#',
        function ($m) use ($targets) {
            $label = $m[1];
            if (!isset($targets[$label])) {
                return $m[0];
            }
            $href = esc_url(home_url($targets[$label]));
            return '<a href="' . $href . '" class="tj-tag">' . $label . '</a>';
        },
        $html
    );
}

/**
 * Force every "Browse by Category" card's visible name to match the
 * slug already in its href, no matter what the current (possibly
 * wrong) name is.
 */
function tj360_homepage_fix_cards($html) {
    if (strpos($html, 'tj-category-card') === false) {
        return $html;
    }
    $names = tj360_homepage_card_names();
    return preg_replace_callback(
        '#(<a\s+href="[^"]*\?job_listing_category=([a-z0-9-]+)"\s+class="tj-category-card"[^>]*>.*?<span class="tj-category-card__name">)[^<]*(</span>.*?</a>)#s',
        function ($m) use ($names) {
            $slug = $m[2];
            if (!isset($names[$slug])) {
                return $m[0];
            }
            return $m[1] . $names[$slug] . $m[3];
        },
        $html
    );
}

/**
 * Replace each category card's job count with the live post count for
 * the term its href points to, so the "N jobs" badge never goes stale.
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

/**
 * Shared rewrite pass, applied wherever the chip/card markup might show
 * up. Idempotent: running it again on already-corrected HTML is a
 * no-op, since every value is forced to the already-correct one.
 */
function tj360_homepage_apply_fixes($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    $html = tj360_homepage_fix_chips($html);
    $html = tj360_homepage_fix_cards($html);
    return tj360_category_card_live_counts($html);
}

/**
 * Defense in depth: rewrite the two homepage shortcodes' own output, in
 * case this markup is ever rendered via the actual shortcode elsewhere.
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
 * Defense in depth: re-run at the very end of the_content on the front
 * page's main loop, in case the homepage post content is ever rendered
 * through the normal content pipeline.
 */
function tj360_homepage_rewrite_content($content) {
    if (!is_front_page() || !in_the_loop() || !is_main_query()) {
        return $content;
    }
    return tj360_homepage_apply_fixes($content);
}
add_filter('the_content', 'tj360_homepage_rewrite_content', PHP_INT_MAX);

/**
 * The mechanism that actually works on this homepage: a front-page-only
 * output buffer, started as early as possible so it wraps every other
 * plugin's output and is the last thing to touch the HTML before it's
 * sent to the browser (and cached by LiteSpeed). Never runs on admin,
 * REST, AJAX, or any URL other than the configured front page.
 */
function tj360_homepage_buffer_start() {
    if (is_admin()
        || (defined('REST_REQUEST') && REST_REQUEST)
        || (defined('DOING_AJAX') && DOING_AJAX)
        || (defined('WP_CLI') && WP_CLI)
        || !is_front_page()
    ) {
        return;
    }
    ob_start('tj360_homepage_apply_fixes');
}
add_action('template_redirect', 'tj360_homepage_buffer_start', -9999);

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
