<?php
/**
 * TechJobs360 Automated AdSense Placement Engine
 * Automatically places AdSense ads in highest-revenue positions
 * with lazy loading, responsive design, and performance optimization
 */

if (!defined('ABSPATH')) exit;

class TJ_AdSense_Auto_Placement {

    // Accepts "ca-pub-123", "pub-123" or "123" and always returns "ca-pub-123",
    // so a publisher id typed either way in Settings produces a valid client id.
    public static function client_id() {
        $raw = trim((string) get_option('tjads_pub_id'));
        $digits = preg_replace('/\D/', '', $raw);
        return $digits === '' ? '' : 'ca-pub-' . $digits;
    }

    public static function init() {
        add_action('wp_enqueue_scripts', [__CLASS__, 'enqueue_styles']);
        add_filter('the_content', [__CLASS__, 'inject_blog_ads'], 15);
        add_filter('the_content', [__CLASS__, 'inject_job_single_ads'], 15);
        add_action('wp_footer', [__CLASS__, 'load_adsense_script']);
    }

    public static function enqueue_styles() {
        wp_add_inline_style('wp-block-library', self::get_ad_styles());
    }

    /**
     * Inject ads into blog post content (top + in-content)
     */
    public static function inject_blog_ads($content) {
        if (!is_singular('post') || is_admin() || !is_main_query()) {
            return $content;
        }

        $pub_id = self::client_id();
        $article_slot = get_option('tjads_slot_article');

        if (empty($pub_id) || empty($article_slot)) {
            return $content;
        }

        // Top-of-post ad (before content)
        $top_ad = self::get_responsive_ad($pub_id, $article_slot, 'responsive', 'Top-of-Post Ad');

        // Split content into paragraphs and inject mid-post ad
        $paragraphs = array_filter(preg_split('/<\/p>/', $content));
        $mid_point = max(2, intval(count($paragraphs) / 2));

        if (count($paragraphs) > 4) {
            $first_half = implode('</p>', array_slice($paragraphs, 0, $mid_point)) . '</p>';
            $second_half = implode('</p>', array_slice($paragraphs, $mid_point));

            $mid_ad = self::get_responsive_ad($pub_id, $article_slot, 'responsive', 'In-Content Ad');
            $content = $first_half . $mid_ad . $second_half;
        }

        return $top_ad . $content;
    }

    /**
     * Inject ads into job single page (top + below details)
     */
    public static function inject_job_single_ads($content) {
        if (!function_exists('tj_pro_is_job_single') || !tj_pro_is_job_single() || is_admin() || !is_main_query()) {
            return $content;
        }

        $pub_id = self::client_id();
        $article_slot = get_option('tjads_slot_article');

        if (empty($pub_id) || empty($article_slot)) {
            return $content;
        }

        // Top-of-job ad
        $top_ad = self::get_responsive_ad($pub_id, $article_slot, 'responsive', 'Job Top Ad');

        // Insert after job details (after first major section break)
        if (preg_match('/<h[2-3]/', $content, $matches, PREG_OFFSET_CAPTURE)) {
            $offset = $matches[0][1] + strlen($matches[0][0]);
            $mid_ad = self::get_responsive_ad($pub_id, $article_slot, 'responsive', 'Job Mid-Content Ad');

            $content = substr_replace($content, $mid_ad . "\n", $offset, 0);
        }

        return $top_ad . $content;
    }

    /**
     * Inject in-feed ads on job portal (every 3rd item)
     */
    public static function inject_portal_feed_ads() {
        $pub_id = self::client_id();
        $feed_slot = get_option('tjads_slot_feed');

        if (empty($pub_id) || empty($feed_slot)) {
            return;
        }

        // This hook is called from portal template to inject ads every 3 items
        static $counter = 0;
        $counter++;

        if ($counter % 3 == 0) {
            echo self::get_responsive_ad($pub_id, $feed_slot, '300x250', 'Portal Feed Ad');
        }
    }

    /**
     * Generate responsive ad code with lazy loading
     */
    public static function get_responsive_ad($pub_id, $slot_id, $ad_format, $label = '') {
        if (empty($pub_id) || empty($slot_id)) {
            return '';
        }

        $ad_id = 'tjads-' . sanitize_key($label) . '-' . uniqid();
        $label_html = $label ? sprintf('<div class="tj-ad-label">%s</div>', esc_html($label)) : '';

        return sprintf(
            '<div class="tj-adsense-container" style="margin: 20px 0; text-align: center;">
                %s
                <div id="%s" class="tj-adsense-wrapper" style="min-height: 250px; display: flex; align-items: center; justify-content: center; background: #f5f5f5; border-radius: 8px;">
                    <ins class="adsbygoogle tj-lazy-ad"
                        style="display:block"
                        data-ad-client="%s"
                        data-ad-slot="%s"
                        data-ad-format="%s"
                        data-full-width-responsive="true"
                        loading="lazy"></ins>
                </div>
            </div>',
            $label_html,
            esc_attr($ad_id),
            esc_attr($pub_id),
            esc_attr($slot_id),
            esc_attr($ad_format)
        );
    }

    /**
     * Load AdSense script once at footer (with lazy ad processing)
     */
    public static function load_adsense_script() {
        $pub_id = self::client_id();
        if (empty($pub_id)) {
            return;
        }

        ?>
        <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=<?php echo esc_attr($pub_id); ?>" crossorigin="anonymous"></script>
        <script>
            (function() {
                // Process lazy-loaded ads
                function pushAds() {
                    if (window.adsbygoogle && window.adsbygoogle.length) {
                        window.adsbygoogle.push({});
                    }
                }

                // Initial load
                pushAds();

                // Re-process on AJAX load
                document.addEventListener('DOMContentLoaded', pushAds);
                window.addEventListener('load', pushAds);

                // Observer for dynamically added ads
                if ('IntersectionObserver' in window) {
                    const observer = new IntersectionObserver((entries) => {
                        entries.forEach(entry => {
                            if (entry.isIntersecting) {
                                pushAds();
                            }
                        });
                    });

                    document.querySelectorAll('.tj-lazy-ad').forEach(ad => {
                        observer.observe(ad);
                    });
                }
            })();
        </script>
        <?php
    }

    /**
     * Get ad container styles
     */
    private static function get_ad_styles() {
        return '
        .tj-adsense-container {
            page-break-inside: avoid;
        }

        .tj-adsense-wrapper {
            overflow: hidden;
        }

        .tj-ad-label {
            font-size: 0.75rem;
            color: #999;
            margin-bottom: 4px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .adsbygoogle {
            display: block !important;
        }

        @media (max-width: 768px) {
            .tj-adsense-container {
                margin: 12px 0;
            }
        }

        @media (max-width: 480px) {
            .tj-adsense-container {
                margin: 8px 0;
            }
        }
        ';
    }

    /**
     * Sidebar ad for blog archive (for manual placement in templates)
     */
    public static function render_sidebar_ad() {
        $pub_id = self::client_id();
        $display_slot = get_option('tjads_slot_display');

        if (empty($pub_id) || empty($display_slot)) {
            return '';
        }

        return self::get_responsive_ad($pub_id, $display_slot, '300x250', 'Sidebar Ad');
    }
}

// Initialize on WordPress load
add_action('wp_loaded', ['TJ_AdSense_Auto_Placement', 'init']);

// Helper function for templates
if (!function_exists('tj_get_sidebar_ad')) {
    function tj_get_sidebar_ad() {
        return TJ_AdSense_Auto_Placement::render_sidebar_ad();
    }
}

if (!function_exists('tj_inject_portal_ads')) {
    function tj_inject_portal_ads() {
        TJ_AdSense_Auto_Placement::inject_portal_feed_ads();
    }
}
