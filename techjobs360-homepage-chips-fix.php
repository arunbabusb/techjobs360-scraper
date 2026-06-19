<?php
/**
 * Plugin Name: TechJobs360 Homepage Chips Fix
 * Description: Repoints the homepage quick-filter chips and "Browse by Category" cards to their correct destinations/labels, improves logo-initial and post-card readability in BOTH light and dark mode, and does it through backtracking-safe string replacement plus a client-side safety net so the fix can never silently no-op or blank the page.
 * Version: 3.5.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY v3.5.0  (READ THIS — it explains every prior failed attempt)
//
// The category-card NAME fix kept "not working" on the live site even
// though the chip fix did. Root cause, finally pinned down: the old
// card rewrite used a regex that spanned a whole card anchor
//   ... class="tj-category-card"[^>]*> .*? <span ...__name"> ... </a>
// and was run over the ENTIRE 434 KB homepage by the output buffer.
// That `.*?</a>` over a huge document blows PHP's pcre.backtrack_limit
// *on the production PHP-FPM config* (a CLI test has a higher limit,
// which is exactly why every local test passed while live stayed
// broken). When preg_replace*/_callback hits that limit it returns
// NULL — silently — so the card fix became a no-op, and in the worst
// case a NULL bubbling up through the buffer callback reverted the
// (working) chip fix too.
//
// v3.5.0 removes every fragile assumption:
//   1. Card names are fixed with str_replace() on the exact, known
//      "<span class=...__name>Wrong</span>" -> "<span ...>Right</span>"
//      strings. str_replace has NO backtracking and NO length limit, so
//      it cannot silently fail no matter how big the page is.
//   2. Every regex that remains is guarded: if it ever returns NULL we
//      fall back to the last good string, so a single failing pass can
//      never blank or revert the page.
//   3. A tiny, idempotent client-side script (printed through wp_footer,
//      the one output channel we've PROVEN reaches the page) re-applies
//      the chip hrefs and card names in the browser from the stable URL
//      slug. This is immune to server-side caching, to LiteSpeed, and to
//      whatever swallows our PHP filters — it's the belt to the
//      server-side suspenders, and it self-heals if a name ever drifts.
//   4. Readability: dark-mode post cards (kept from v3.3) PLUS a
//      light/dark fix for the pale pastel company-logo initials that
//      were almost invisible on white.
// ============================================================

// ---- Stable lookup tables ---------------------------------------------------

// Visible "Popular:" chip label => correct destination (path relative to
// site root). The label a visitor reads is always right; only the href
// drifts, so we force the href from this table regardless of its value.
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

// Category card URL slug (the stable, correct part of the href) =>
// correct display name. Used by both the server-side str_replace map
// and the client-side script.
function tj360_homepage_card_names() {
    return array(
        'software-engineering'   => 'Software Engineering',
        'cloud-devops'           => 'Cloud & DevOps',
        'data-ai'                => 'Data & AI',
        'data-science-ai'        => 'Data Science & AI',
        'security-compliance'    => 'Security & Compliance',
        'mobile-development'     => 'Mobile Development',
        'product-design'         => 'Product & Design',
        'devops-sre'             => 'DevOps & SRE',
        'backend-development'    => 'Backend Development',
        'data-engineering'       => 'Data Engineering',
        'frontend-development'   => 'Frontend Development',
        'full-stack-development' => 'Full Stack Development',
    );
}

// Exact wrong card-name span => exact right card-name span, for a
// backtracking-free str_replace. Keyed on the scrambled labels the
// theme currently renders; all are unique, so there are no collisions
// and re-running is a harmless no-op (the wrong strings are gone). If
// the theme ever changes a label, the client-side script (which works
// from the slug) still corrects it.
function tj360_homepage_card_name_replacements() {
    $span = '<span class="tj-category-card__name">';
    $wrong_to_right = array(
        'Software Dev'        => 'Software Engineering',
        'Data &amp; Analytics' => 'Data &amp; AI',
        'Remote India'        => 'Data Science &amp; AI',
        'Internships'         => 'Security &amp; Compliance',
        'Mobile Dev'          => 'Mobile Development',
        'UI/UX Design'        => 'Product &amp; Design',
        'Data Science'        => 'DevOps &amp; SRE',
        'R&amp;D'             => 'Backend Development',
        'Networking'          => 'Data Engineering',
        'FinTech'             => 'Frontend Development',
        'HealthTech'          => 'Full Stack Development',
    );
    $map = array();
    foreach ($wrong_to_right as $wrong => $right) {
        $map[$span . $wrong . '</span>'] = $span . $right . '</span>';
    }
    return $map;
}

// ---- Server-side passes (all backtracking-safe or NULL-guarded) -------------

/**
 * Force every "Popular:" chip's href to match its own label. Simple,
 * bounded regex (no `.*?`), so it cannot hit the backtrack limit; still
 * NULL-guarded for total safety.
 */
function tj360_homepage_fix_chips($html) {
    if (strpos($html, 'class="tj-tag"') === false) {
        return $html;
    }
    $targets = tj360_homepage_chip_targets();
    $out = preg_replace_callback(
        '#<a href="[^"]*" class="tj-tag">([^<]+)</a>#',
        function ($m) use ($targets) {
            $label = $m[1];
            if (!isset($targets[$label])) {
                return $m[0];
            }
            return '<a href="' . esc_url(home_url($targets[$label])) . '" class="tj-tag">' . $label . '</a>';
        },
        $html
    );
    return is_string($out) ? $out : $html;
}

/**
 * Fix the category-card display names with a pure str_replace — no
 * regex, no backtracking, cannot silently fail on a large page (this is
 * the bug that defeated every previous version).
 */
function tj360_homepage_fix_cards($html) {
    if (strpos($html, 'tj-category-card__name') === false) {
        return $html;
    }
    $map = tj360_homepage_card_name_replacements();
    return strtr($html, $map);
}

/**
 * Replace each category card's job count with the live post count for
 * the term its href points to. Bounded per-card and NULL-guarded so a
 * backtrack-limit return can never blank the page.
 */
function tj360_category_card_live_counts($html) {
    if (!function_exists('get_term_by') || strpos($html, 'tj-category-card') === false) {
        return $html;
    }
    $out = preg_replace_callback(
        '#<a\s+href="[^"]*\?job_listing_category=([a-z0-9-]+)"\s+class="tj-category-card"[^>]*>.*?</a>#s',
        function ($m) {
            $term = get_term_by('slug', $m[1], 'job_listing_category');
            $count = ($term && !is_wp_error($term)) ? (int) $term->count : 0;
            $label = $count > 0 ? number_format_i18n($count) . ' jobs' : 'Explore';
            $rep = preg_replace(
                '#(<span class="tj-category-card__count">)[^<]*(</span>)#',
                '${1}' . $label . '${2}',
                $m[0]
            );
            return is_string($rep) ? $rep : $m[0];
        },
        $html
    );
    return is_string($out) ? $out : $html;
}

/**
 * Run every pass, but never let one failing pass blank or revert the
 * page: each step only commits its result if it produced a real string.
 */
function tj360_homepage_apply_fixes($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    $out = $html;
    foreach (array('tj360_homepage_fix_chips', 'tj360_homepage_fix_cards', 'tj360_category_card_live_counts') as $pass) {
        $next = $pass($out);
        if (is_string($next) && $next !== '') {
            $out = $next;
        }
    }
    return $out;
}

// ---- Where the passes run ---------------------------------------------------

// Defense in depth: the two homepage shortcodes' own output, in case
// this markup is ever rendered through the real shortcode.
function tj360_homepage_rewrite_shortcode($output, $tag, $attr) {
    static $targets = array('tj360_search_hero', 'tj360_categories');
    if (!in_array($tag, $targets, true)) {
        return $output;
    }
    return tj360_homepage_apply_fixes($output);
}
add_filter('do_shortcode_tag', 'tj360_homepage_rewrite_shortcode', PHP_INT_MAX, 3);

// Defense in depth: end of the_content on the front-page main loop.
function tj360_homepage_rewrite_content($content) {
    if (!is_front_page() || !in_the_loop() || !is_main_query()) {
        return $content;
    }
    return tj360_homepage_apply_fixes($content);
}
add_filter('the_content', 'tj360_homepage_rewrite_content', PHP_INT_MAX);

// Primary server-side mechanism: a front-page-only output buffer.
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

/**
 * Client-side safety net — the one channel proven to reach the page.
 * Re-applies chip hrefs and card names in the browser from the stable
 * URL slug, so the fix holds regardless of caching or server quirks.
 * Idempotent and dependency-free; runs once on DOM ready.
 */
function tj360_homepage_client_fix() {
    if (!is_front_page()) {
        return;
    }
    $chips = wp_json_encode(tj360_homepage_chip_targets());
    $names = wp_json_encode(tj360_homepage_card_names());
    $origin = esc_js(home_url());
    ?>
    <script data-no-optimize="1" data-no-defer="1" data-cfasync="false">
    (function () {
        var ORIGIN = <?php echo wp_json_encode(home_url()); ?>;
        var CHIPS  = <?php echo $chips; ?>;
        var NAMES  = <?php echo $names; ?>;
        function fix() {
            try {
                document.querySelectorAll('a.tj-tag').forEach(function (a) {
                    var label = (a.textContent || '').trim();
                    if (CHIPS[label]) { a.setAttribute('href', ORIGIN + CHIPS[label]); }
                });
                document.querySelectorAll('a.tj-category-card').forEach(function (card) {
                    var href = card.getAttribute('href') || '';
                    var m = href.match(/job_listing_category=([a-z0-9-]+)/);
                    if (!m) { return; }
                    var el = card.querySelector('.tj-category-card__name');
                    if (el && NAMES[m[1]] && el.textContent.trim() !== NAMES[m[1]]) {
                        el.textContent = NAMES[m[1]];
                    }
                });
            } catch (e) {}
        }
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', fix);
        } else {
            fix();
        }
    })();
    </script>
    <?php
}
add_action('wp_footer', 'tj360_homepage_client_fix', 99);

// ============================================================
// READABILITY — printed once in <head>, CSS only, no buffer.
//   * Dark-mode blog/archive post cards (.ast-article-post): keep a dark
//     surface + readable text instead of light-on-white.
//   * Company-logo initials (.tj-jcard / .tj-job-card): the theme paints
//     them in a pale pastel (e.g. #9eddef) on near-white, which is almost
//     invisible in light mode. Force a readable slate in light mode and a
//     light tint in dark mode, in both card styles. Scoped tightly so
//     nothing else is touched.
// ============================================================
function tj360_readability_css() {
    echo '<style id="tj360-darkmode-card-fix">'
        // -- dark-mode post cards --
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
        // -- company-logo initials, light mode --
        . '.tj-jcard__logo span,.tj-job-card__logo-placeholder{'
        . 'background:#eef2f7 !important;color:#334155 !important;font-weight:700 !important;}'
        // -- company-logo initials, dark mode --
        . '[data-theme="dark"] .tj-jcard__logo span,'
        . '[data-theme="dark"] .tj-job-card__logo-placeholder{'
        . 'background:#334155 !important;color:#e2e8f0 !important;}'
        . '</style>';
}
add_action('wp_head', 'tj360_readability_css', 99);
