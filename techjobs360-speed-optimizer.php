<?php
/**
 * Plugin Name: TechJobs360 Speed Optimizer
 * Description: Page-speed wins that DO NOT touch ad revenue. Warms ad/font connections
 *   (preconnect/dns-prefetch), reserves ad-slot height to kill layout shift (CLS),
 *   fixes the LCP image (logo/first image loads eager + high priority instead of being
 *   lazy-loaded), async-decodes images, lazy-RENDERS below-the-fold job cards/ads via
 *   content-visibility, and trims unused WordPress front-end bloat (emoji / oEmbed / RSD).
 *   It complements Perfmatters + LiteSpeed Cache — it NEVER minifies, combines, defers or
 *   delays any JavaScript, so AdSense + Analytics keep loading exactly as they do today.
 * Version: 1.0.0
 * Author: TechJobs360
 *
 * WHERE TO PUT IT
 *   Preferred: wp-content/mu-plugins/techjobs360-speed-optimizer.php  (auto-loads, can't be
 *              accidentally deactivated, runs before normal plugins). Create the mu-plugins
 *              folder if it doesn't exist.
 *   Also fine: wp-content/plugins/ then activate it from Plugins screen.
 *
 * SAFE BY DESIGN
 *   - Runs only for logged-out visitors on normal HTML page views.
 *   - Only ADDS head hints, a tiny inline <style>, and image attributes. Removing the file
 *     reverts everything. It changes no theme files and no ad markup.
 *   - Escape hatch: append ?tj360_nospeed=1 to any URL to disable it for that request.
 */

if (!defined('ABSPATH')) exit;

/* ─────────────────────────────────────────────────────────────────────────────
 * CONFIG — every toggle defaults to the revenue-safe / theme-safe choice.
 * Override any of them from wp-config.php, e.g. define('TJ360SO_LAZY_ADS', true);
 * ───────────────────────────────────────────────────────────────────────────── */
if (!defined('TJ360SO_TRIM_WP_BLOAT')) define('TJ360SO_TRIM_WP_BLOAT', true);  // drop emoji/oEmbed/RSD/shortlink/generator
if (!defined('TJ360SO_PRECONNECT'))    define('TJ360SO_PRECONNECT',    true);  // warm ad + font + analytics origins
if (!defined('TJ360SO_AD_CLS'))        define('TJ360SO_AD_CLS',        true);  // reserve ad height so ads don't shift layout
if (!defined('TJ360SO_CONTENT_VIS'))   define('TJ360SO_CONTENT_VIS',   true);  // lazy-render below-the-fold cards/ads
if (!defined('TJ360SO_IMG_ATTRS'))     define('TJ360SO_IMG_ATTRS',     true);  // decoding=async + lazy below the fold
if (!defined('TJ360SO_FIX_LCP'))       define('TJ360SO_FIX_LCP',       true);  // logo / first image: eager + fetchpriority=high
if (!defined('TJ360SO_LAZY_ADS'))      define('TJ360SO_LAZY_ADS',      false); // OPT-IN: JS lazy-push below-fold ad units
if (!defined('TJ360SO_DEFER_NONAD_JS'))define('TJ360SO_DEFER_NONAD_JS',false); // OPT-IN: defer non-ad scripts (leave OFF if Perfmatters does it)

/**
 * Bail out of every optimization in contexts where it's pointless or risky:
 * admin, logged-in users (so editors see the raw site), AJAX/REST/cron, the
 * Customizer preview, feeds, and the ?tj360_nospeed=1 debug escape hatch.
 */
function tj360so_active(): bool {
    static $active = null;
    if ($active !== null) return $active;

    $active = true;
    if (is_admin()
        || is_user_logged_in()
        || (defined('DOING_AJAX')   && DOING_AJAX)
        || (defined('REST_REQUEST') && REST_REQUEST)
        || (defined('DOING_CRON')   && DOING_CRON)
        || (defined('XMLRPC_REQUEST') && XMLRPC_REQUEST)
        || isset($_GET['tj360_nospeed'])
        || is_feed()
        || (function_exists('is_customize_preview') && is_customize_preview())
    ) {
        $active = false;
    }
    return $active;
}

/* ─────────────────────────────────────────────────────────────────────────────
 * 1. Trim WordPress front-end bloat.
 *    Emoji detection JS alone is ~12KB + an extra request + a dns-prefetch to
 *    s.w.org. None of it is used on a job board. All removals are idempotent, so
 *    it's harmless if Perfmatters already strips some of these.
 * ───────────────────────────────────────────────────────────────────────────── */
add_action('init', 'tj360so_trim_bloat', 11);
function tj360so_trim_bloat(): void {
    if (!TJ360SO_TRIM_WP_BLOAT || is_admin()) return;

    // Emoji
    remove_action('wp_head', 'print_emoji_detection_script', 7);
    remove_action('wp_print_styles', 'print_emoji_styles');
    remove_action('admin_print_scripts', 'print_emoji_detection_script');
    remove_action('admin_print_styles', 'print_emoji_styles');
    remove_filter('the_content_feed', 'wp_staticize_emoji');
    remove_filter('comment_text_rss', 'wp_staticize_emoji');
    remove_filter('wp_mail', 'wp_staticize_emoji_for_email');
    add_filter('emoji_svg_url', '__return_false');
    add_filter('tiny_mce_plugins', function ($plugins) {
        return is_array($plugins) ? array_diff($plugins, ['wpemoji']) : $plugins;
    });

    // Head cruft that bots/themes never need on the front end
    remove_action('wp_head', 'rsd_link');
    remove_action('wp_head', 'wlwmanifest_link');
    remove_action('wp_head', 'wp_generator');
    remove_action('wp_head', 'wp_shortlink_wp_head');
    remove_action('wp_head', 'adjacent_posts_rel_link_wp_head', 10);

    // oEmbed front-end discovery (functionality is kept; only <head> cruft goes)
    remove_action('wp_head', 'wp_oembed_add_discovery_links');
    remove_action('wp_head', 'rest_output_link_wp_head');
    remove_action('template_redirect', 'rest_output_link_header', 11);
}

/* ─────────────────────────────────────────────────────────────────────────────
 * 2. Resource hints — warm up the origins the page WILL talk to, so AdSense and
 *    fonts resolve/connect sooner. This SPEEDS ads up; it never delays them.
 *    (The SEO Enhancer already preconnects Google Fonts, so we skip those here.)
 * ───────────────────────────────────────────────────────────────────────────── */
add_action('wp_head', 'tj360so_resource_hints', 0);
function tj360so_resource_hints(): void {
    if (!TJ360SO_PRECONNECT || !tj360so_active()) return;

    // preconnect = open TCP+TLS now (use sparingly: only origins needed early)
    $preconnect = [
        'https://pagead2.googlesyndication.com',
        'https://googleads.g.doubleclick.net',
    ];
    // dns-prefetch = cheap DNS warmup for the long tail of ad/analytics hosts
    $dns_prefetch = [
        'https://tpc.googlesyndication.com',
        'https://www.googletagservices.com',
        'https://adservice.google.com',
        'https://ep1.adtrafficquality.google',
        'https://www.google-analytics.com',
        'https://www.googletagmanager.com',
        'https://stats.g.doubleclick.net',
    ];

    echo "\n<!-- TechJobs360 Speed Optimizer: resource hints -->\n";
    foreach ($preconnect as $u) {
        echo '<link rel="preconnect" href="' . esc_url($u) . '" crossorigin>' . "\n";
    }
    foreach ($dns_prefetch as $u) {
        echo '<link rel="dns-prefetch" href="' . esc_url($u) . '">' . "\n";
    }
}

/* ─────────────────────────────────────────────────────────────────────────────
 * 3. Inline critical hints CSS — tiny, printed in <head>:
 *    a) Reserve ad-slot height so injected ads don't push content (kills CLS).
 *    b) content-visibility on below-the-fold job cards / ad rows so the browser
 *       skips their layout+paint until scrolled near — big main-thread saving on
 *       mobile. The first screenful is untouched, so LCP is unaffected.
 *    The Ad Revenue Fix plugin's rules run at priority 9999 and still win where
 *    they overlap (filled = min-height:100px, unfilled = display:none), so this
 *    is a safe baseline, not a conflict.
 * ───────────────────────────────────────────────────────────────────────────── */
add_action('wp_head', 'tj360so_critical_hints_css', 8);
function tj360so_critical_hints_css(): void {
    if (!tj360so_active()) return;

    $css = '';

    if (TJ360SO_AD_CLS) {
        $css .= 'ins.adsbygoogle{display:block;min-height:100px;}'
              . '@media(min-width:768px){ins.adsbygoogle{min-height:250px;}}'
              . 'ins.adsbygoogle[data-ad-status="unfilled"]{display:none!important;min-height:0!important;}';
    }

    if (TJ360SO_CONTENT_VIS) {
        // Keep cards 1–3 fully live (above the fold); lazy-render the rest.
        $css .= '.job_listings li.job_listing:nth-child(n+4),'
              . 'ul.job_listings > li:nth-child(n+4),'
              . '.tj-jobs-list > *:nth-child(n+4){'
              . 'content-visibility:auto;contain-intrinsic-size:auto 200px;}';
    }

    if ($css !== '') {
        echo '<style id="tj360-speed-hints">' . $css . '</style>' . "\n";
    }
}

/* ─────────────────────────────────────────────────────────────────────────────
 * 4. Image attributes via core filters (NO output buffering, so nothing in the
 *    HTML can be corrupted):
 *      - every attachment image gets decoding="async"
 *      - the site logo loads eager + fetchpriority="high" (it paints first, and
 *        Perfmatters/LiteSpeed sometimes wrongly lazy-load it, wrecking LCP)
 *      - the first in-content image loads eager (so the LCP candidate isn't lazy)
 *      - all later content images keep core's loading="lazy"
 * ───────────────────────────────────────────────────────────────────────────── */
add_filter('wp_get_attachment_image_attributes', 'tj360so_attachment_img_attrs', 20, 3);
function tj360so_attachment_img_attrs(array $attr, $attachment, $size): array {
    if (!TJ360SO_IMG_ATTRS || !tj360so_active()) return $attr;

    if (empty($attr['decoding'])) {
        $attr['decoding'] = 'async';
    }
    if (!TJ360SO_FIX_LCP) return $attr;

    // The theme's custom logo paints first and is above the fold → load it eager
    // with high priority (optimizers sometimes wrongly lazy-load it, wrecking LCP).
    // It returns early so it does NOT consume the "first non-logo image" slot below.
    if ($attachment instanceof WP_Post) {
        $logo_id = (int) get_theme_mod('custom_logo');
        if ($logo_id && $logo_id === (int) $attachment->ID) {
            $attr['loading']       = 'eager';
            $attr['fetchpriority'] = 'high';
            unset($attr['decoding']);            // sync-decode the one priority image
            return $attr;
        }
    }

    // First non-logo image (e.g. the first job thumbnail) is a strong LCP candidate
    // → make sure it isn't lazy-loaded. No fetchpriority, so we never emit two
    // high-priority images.
    if (empty($GLOBALS['tj360so_first_img_done'])) {
        $GLOBALS['tj360so_first_img_done'] = true;
        $attr['loading'] = 'eager';
    }

    return $attr;
}

// Per-image hook for images inside post/page content (WordPress 6.0+).
add_filter('wp_content_img_tag', 'tj360so_content_img_tag', 20, 3);
function tj360so_content_img_tag(string $html, string $context, $attachment_id): string {
    if (!TJ360SO_IMG_ATTRS || !tj360so_active()) return $html;

    if (strpos($html, ' decoding=') === false) {
        $html = str_replace('<img ', '<img decoding="async" ', $html);
    }

    // First non-logo image overall = likely LCP → don't lazy-load it.
    if (TJ360SO_FIX_LCP && empty($GLOBALS['tj360so_first_img_done'])) {
        $GLOBALS['tj360so_first_img_done'] = true;
        if (strpos($html, ' loading=') !== false) {
            $html = preg_replace('/\sloading=("|\')lazy\1/', ' loading="eager"', $html);
        } else {
            $html = str_replace('<img ', '<img loading="eager" ', $html);
        }
    }

    return $html;
}

/* ─────────────────────────────────────────────────────────────────────────────
 * 5. OPT-IN: defer non-ad <script>. Leave OFF if Perfmatters already defers JS
 *    (double-deferring is wasteful and can race inline scripts). Ad + analytics +
 *    jQuery handles are always excluded so nothing that earns money or that inline
 *    code depends on is touched.
 * ───────────────────────────────────────────────────────────────────────────── */
add_filter('script_loader_tag', 'tj360so_defer_scripts', 20, 3);
function tj360so_defer_scripts(string $tag, string $handle, string $src): string {
    if (!TJ360SO_DEFER_NONAD_JS || !tj360so_active()) return $tag;
    if (strpos($tag, ' defer') !== false || strpos($tag, ' async') !== false) return $tag;

    // Never defer: ad/analytics money scripts, or jQuery (inline code depends on it).
    $never = [
        'adsbygoogle', 'googlesyndication', 'google_ad', 'gtag', 'analytics',
        'googletagmanager', 'googletagservices', 'jquery-core', 'jquery-migrate', 'jquery',
    ];
    $needle = strtolower($handle . ' ' . $src);
    foreach ($never as $skip) {
        if (strpos($needle, $skip) !== false) return $tag;
    }

    return str_replace(' src=', ' defer src=', $tag);
}

/* ─────────────────────────────────────────────────────────────────────────────
 * 6. OPT-IN: lazy-load below-the-fold AdSense units. The FIRST unit loads
 *    immediately (bounced visitors still get + count an ad → revenue protected);
 *    the rest fill ~600px before they scroll into view. Units another script has
 *    already filled are skipped, so there's no double-push. Default OFF — turn on
 *    only after confirming your ads aren't filled by inline per-unit push() calls.
 * ───────────────────────────────────────────────────────────────────────────── */
add_action('wp_footer', 'tj360so_lazy_ads_js', 99);
function tj360so_lazy_ads_js(): void {
    if (!TJ360SO_LAZY_ADS || !tj360so_active()) return;
    ?>
<script id="tj360-lazy-ads">
(function(){
  var ads = document.querySelectorAll('ins.adsbygoogle');
  if (!ads.length) return;
  function push(ins){
    if (ins.getAttribute('data-adsbygoogle-status')) return; // already filled
    try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch(e){}
  }
  if (!('IntersectionObserver' in window)) {            // old browser: just load all
    ads.forEach(push); return;
  }
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(e){
      if (e.isIntersecting){ io.unobserve(e.target); push(e.target); }
    });
  }, { rootMargin: '600px 0px' });
  ads.forEach(function(ins, i){
    if (ins.getAttribute('data-adsbygoogle-status')) return;
    if (i === 0) { push(ins); } else { io.observe(ins); } // first ad eager, rest lazy
  });
})();
</script>
    <?php
}

/* ─────────────────────────────────────────────────────────────────────────────
 * 7. Admin reminder: after install, the cache still holds the old markup.
 * ───────────────────────────────────────────────────────────────────────────── */
register_activation_hook(__FILE__, function (): void {
    update_option('tj360so_needs_purge', 1);
});
add_action('admin_notices', function (): void {
    if (!current_user_can('manage_options') || !get_option('tj360so_needs_purge')) return;
    echo '<div class="notice notice-info is-dismissible"><p>'
        . '<strong>TechJobs360 Speed Optimizer is active.</strong> Purge your page cache once '
        . '(LiteSpeed / QUIC.cloud → Purge All) so optimized pages reach visitors. '
        . '<a href="' . esc_url(add_query_arg('tj360so_purged', '1')) . '">Done — dismiss</a></p></div>';
});
add_action('admin_init', function (): void {
    if (isset($_GET['tj360so_purged']) && current_user_can('manage_options')) {
        delete_option('tj360so_needs_purge');
    }
});
