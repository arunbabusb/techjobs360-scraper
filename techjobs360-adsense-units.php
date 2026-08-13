<?php
/**
 * Plugin Name: TechJobs360 AdSense Units
 * Description: Places real AdSense ad units on the pages that actually get traffic. The site currently loads adsbygoogle.js in the footer and renders ZERO <ins> units, so nothing but Auto ads can ever fill — which is why earnings are ~$0 despite traffic. This plugin loads the script in <head> and injects responsive units into job pages, job archives, posts and the sidebar. Slot IDs are configured under Settings → AdSense Units.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

const TJ360_ADS_OPTION  = 'tj360_adsense_units';
const TJ360_ADS_DEFAULT_CLIENT = 'ca-pub-8459363476525914';

/**
 * Slot positions we support. Each maps to one AdSense ad unit that the
 * account owner creates once in the AdSense UI (Ads → By ad unit →
 * Display ads, responsive) and pastes the slot ID for here.
 */
function tj360_ads_positions(): array {
    return [
        'job_top'      => 'Job page — above the description (after the title/meta block)',
        'job_mid'      => 'Job page — inside the description, after ~40% of the paragraphs',
        'job_bottom'   => 'Job page — below the description, above the Apply button',
        'archive_feed' => 'Job/search archives — in-feed, after every Nth job card',
        'post_mid'     => 'Blog posts/pages — inside the content',
        'sidebar'      => 'Sidebar widget area',
    ];
}

function tj360_ads_settings(): array {
    $saved = get_option(TJ360_ADS_OPTION, []);
    if (!is_array($saved)) $saved = [];
    return wp_parse_args($saved, [
        'client'        => TJ360_ADS_DEFAULT_CLIENT,
        'enabled'       => 1,
        'feed_interval' => 4,
        'slots'         => [],
    ]);
}

function tj360_ads_client(): string {
    $client = trim((string) (tj360_ads_settings()['client'] ?? ''));
    if ($client === '') return '';
    // Accept either "pub-123" or "ca-pub-123".
    return str_starts_with($client, 'ca-') ? $client : 'ca-' . ltrim($client, '-');
}

function tj360_ads_slot(string $position): string {
    $slots = tj360_ads_settings()['slots'] ?? [];
    return is_array($slots) ? trim((string) ($slots[$position] ?? '')) : '';
}

/**
 * True when it is safe and useful to serve ads on the current request.
 * Keeping ads off admin/feeds/error pages is both a policy and a UX matter —
 * AdSense does not allow ads on pages without publisher content.
 */
function tj360_ads_allowed(): bool {
    if (is_admin() || wp_doing_ajax() || is_feed() || is_404() || is_search() && !have_posts()) return false;
    if (!tj360_ads_settings()['enabled']) return false;
    if (tj360_ads_client() === '') return false;
    if (function_exists('is_amp_endpoint') && is_amp_endpoint()) return false;
    return true;
}

// ============================================================
// 1. Load adsbygoogle.js in <head>, not the footer.
//
// The existing footer injection (Ad Inserter "code-block-1") fires after
// the whole document, so the auction starts late and short sessions —
// most search bounces — end before a single ad request goes out.
// ============================================================

add_action('wp_head', 'tj360_ads_print_loader', 1);
function tj360_ads_print_loader(): void {
    if (!tj360_ads_allowed()) return;
    $client = tj360_ads_client();
    printf(
        '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%s" crossorigin="anonymous"></script>' . "\n",
        esc_attr($client)
    );
}

/**
 * Suppress the duplicate footer copy of the loader so the script is not
 * requested twice. Ad Inserter wraps its blocks in .code-block-N markers.
 */
add_filter('ai_block_insertion_1', 'tj360_ads_drop_footer_loader', 10, 2);
function tj360_ads_drop_footer_loader($insert, $block = null) {
    return tj360_ads_allowed() ? '' : $insert;
}

// ============================================================
// 2. Ad unit renderer.
// ============================================================

function tj360_ads_unit(string $position, array $args = []): string {
    if (!tj360_ads_allowed()) return '';
    $slot = tj360_ads_slot($position);
    if ($slot === '') return ''; // Not configured yet — render nothing rather than a broken unit.

    $format     = $args['format'] ?? 'auto';
    $layout_key = $args['layout_key'] ?? '';
    $responsive = $args['responsive'] ?? 'true';

    $attrs = [
        'class'                    => 'adsbygoogle tj360-ad tj360-ad--' . $position,
        'style'                    => 'display:block',
        'data-ad-client'           => tj360_ads_client(),
        'data-ad-slot'             => $slot,
        'data-ad-format'           => $format,
        'data-full-width-responsive' => $responsive,
    ];
    if ($layout_key !== '') $attrs['data-ad-layout-key'] = $layout_key;

    $rendered = '';
    foreach ($attrs as $k => $v) {
        $rendered .= sprintf(' %s="%s"', $k, esc_attr($v));
    }

    return '<div class="tj360-ad-wrap"><ins' . $rendered . '></ins>'
        . '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>';
}

function tj360_ads_the_unit(string $position, array $args = []): void {
    echo tj360_ads_unit($position, $args); // phpcs:ignore WordPress.Security.EscapeOutput
}

// ============================================================
// 3. Job pages — the highest-traffic template, currently ad-free.
// ============================================================

add_filter('the_content', 'tj360_ads_inject_content', 20);
function tj360_ads_inject_content($content) {
    if (!tj360_ads_allowed() || !is_singular() || !in_the_loop() || !is_main_query()) return $content;
    if (!is_string($content) || trim($content) === '') return $content;

    $is_job = is_singular('job_listing');

    $top    = $is_job ? tj360_ads_unit('job_top') : '';
    $mid    = tj360_ads_unit($is_job ? 'job_mid' : 'post_mid');
    $bottom = $is_job ? tj360_ads_unit('job_bottom') : '';

    if ($mid !== '') {
        $content = tj360_ads_insert_midway($content, $mid);
    }

    return $top . $content . $bottom;
}

/**
 * Insert a block after roughly 40% of the top-level paragraphs, so the unit
 * lands inside real content rather than immediately under the heading.
 * Falls back to appending when the content has too few paragraphs to split.
 */
function tj360_ads_insert_midway(string $content, string $block): string {
    $paragraphs = preg_split('/(?<=<\/p>)/i', $content, -1, PREG_SPLIT_NO_EMPTY);
    if (!is_array($paragraphs) || count($paragraphs) < 5) return $content;

    $index = (int) max(2, floor(count($paragraphs) * 0.4));
    array_splice($paragraphs, $index, 0, [$block]);
    return implode('', $paragraphs);
}

// ============================================================
// 4. Job archives — in-feed unit every Nth card.
//
// This listens for a `tj360_job_card_rendered` action. The job card template
// does not fire it yet, so add one line inside the card loop to activate:
//     do_action('tj360_job_card_rendered');
// Until then the other five positions work on their own.
// ============================================================

add_action('tj360_job_card_rendered', 'tj360_ads_maybe_feed_unit');
function tj360_ads_maybe_feed_unit(): void {
    static $count = 0;
    if (!tj360_ads_allowed() || is_singular()) return;

    $interval = max(2, (int) tj360_ads_settings()['feed_interval']);
    $count++;
    if ($count % $interval !== 0) return;

    tj360_ads_the_unit('archive_feed', ['format' => 'fluid']);
}

// ============================================================
// 5. Sidebar widget.
// ============================================================

add_action('widgets_init', function (): void {
    register_widget('TJ360_Ads_Widget');
});

class TJ360_Ads_Widget extends WP_Widget {
    public function __construct() {
        parent::__construct('tj360_ads_widget', 'TechJobs360 Ad Unit', [
            'description' => 'Responsive AdSense unit using the sidebar slot configured under Settings → AdSense Units.',
        ]);
    }

    public function widget($args, $instance) {
        $unit = tj360_ads_unit('sidebar');
        if ($unit === '') return;
        echo $args['before_widget'] . $unit . $args['after_widget']; // phpcs:ignore WordPress.Security.EscapeOutput
    }

    public function form($instance) {
        echo '<p>Configure the slot ID under Settings → AdSense Units.</p>';
    }
}

// ============================================================
// 6. Layout hygiene.
//
// Reserving height keeps CLS down; AdSense discounts bids on layouts that
// shift, and Core Web Vitals feed back into the search traffic that pays
// for the ads in the first place.
// ============================================================

add_action('wp_head', 'tj360_ads_layout_css', 20);
function tj360_ads_layout_css(): void {
    if (!tj360_ads_allowed()) return;
    ?>
    <style id="tj360-adsense-units">
    .tj360-ad-wrap { margin: 24px 0; text-align: center; min-height: 100px; }
    .tj360-ad { display: block; width: 100%; }
    .tj360-ad--sidebar { min-height: 250px; }
    @media (max-width: 768px) {
        .tj360-ad-wrap { margin: 20px 0; }
    }
    </style>
    <?php
}

// ============================================================
// 7. Settings screen.
// ============================================================

add_action('admin_menu', function (): void {
    add_options_page('AdSense Units', 'AdSense Units', 'manage_options', 'tj360-adsense-units', 'tj360_ads_settings_page');
});

add_action('admin_init', function (): void {
    register_setting('tj360_adsense_units', TJ360_ADS_OPTION, [
        'sanitize_callback' => 'tj360_ads_sanitize_settings',
    ]);
});

function tj360_ads_sanitize_settings($input): array {
    $out = [
        'client'        => sanitize_text_field($input['client'] ?? TJ360_ADS_DEFAULT_CLIENT),
        'enabled'       => empty($input['enabled']) ? 0 : 1,
        'feed_interval' => max(2, (int) ($input['feed_interval'] ?? 4)),
        'slots'         => [],
    ];
    foreach (array_keys(tj360_ads_positions()) as $position) {
        // Slot IDs are numeric strings; strip anything else so a pasted
        // full ad snippet still yields a usable value.
        $raw = (string) ($input['slots'][$position] ?? '');
        $out['slots'][$position] = preg_replace('/\D+/', '', $raw);
    }
    return $out;
}

function tj360_ads_settings_page(): void {
    if (!current_user_can('manage_options')) return;
    $settings = tj360_ads_settings();
    ?>
    <div class="wrap">
        <h1>AdSense Units</h1>
        <p>Create one responsive <strong>Display ad</strong> unit per position in AdSense
           (Ads → By ad unit), then paste each <code>data-ad-slot</code> value below.
           Positions left blank render nothing.</p>
        <form method="post" action="options.php">
            <?php settings_fields('tj360_adsense_units'); ?>
            <table class="form-table" role="presentation">
                <tr>
                    <th scope="row">Publisher ID</th>
                    <td><input type="text" class="regular-text" name="<?php echo TJ360_ADS_OPTION; ?>[client]"
                               value="<?php echo esc_attr($settings['client']); ?>"></td>
                </tr>
                <tr>
                    <th scope="row">Serve ads</th>
                    <td><label><input type="checkbox" name="<?php echo TJ360_ADS_OPTION; ?>[enabled]" value="1"
                        <?php checked($settings['enabled'], 1); ?>> Enabled</label></td>
                </tr>
                <tr>
                    <th scope="row">In-feed interval</th>
                    <td><input type="number" min="2" name="<?php echo TJ360_ADS_OPTION; ?>[feed_interval]"
                               value="<?php echo esc_attr($settings['feed_interval']); ?>">
                        <p class="description">Insert an in-feed unit after every N job cards.</p></td>
                </tr>
                <?php foreach (tj360_ads_positions() as $position => $label) : ?>
                <tr>
                    <th scope="row"><?php echo esc_html($position); ?></th>
                    <td><input type="text" class="regular-text"
                               name="<?php echo TJ360_ADS_OPTION; ?>[slots][<?php echo esc_attr($position); ?>]"
                               value="<?php echo esc_attr(tj360_ads_slot($position)); ?>">
                        <p class="description"><?php echo esc_html($label); ?></p></td>
                </tr>
                <?php endforeach; ?>
            </table>
            <?php submit_button(); ?>
        </form>
    </div>
    <?php
}
