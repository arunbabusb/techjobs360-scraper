<?php
/*
Plugin Name: TechJobs360 Industrial Pro Suite 2026
Plugin URI: https://techjobs360.com
Description: Industrial-Standard Frontend Portal for TechJobs360. Permanent High-Contrast Light Theme, Mobile-First Ergonomics, Google Search & Discover Schema.org Integration, Slide-Over Job Drawer, FY 2026-27 In-Hand Salary Calculator, and ATS Resume Builder.
Version: 2026.1.0
Author: TechJobs360 Engineering
Author URI: https://techjobs360.com
License: GPL2
*/

if (!defined('ABSPATH')) exit;

define('TJ_PRO_PATH', plugin_dir_path(__FILE__));
define('TJ_PRO_URL', plugin_dir_url(__FILE__));

// Load blog-to-job linking system
require_once TJ_PRO_PATH . 'includes/blog-job-linking.php';

// Load automated AdSense placement engine
require_once TJ_PRO_PATH . 'includes/adsense-auto-placement.php';

// =========================================================================
// 0. PORTAL DETECTION — only run the plugin where the portal is shown
//    (the overridden homepage, or any page using [techjobs360_portal]).
// =========================================================================
function tj_pro_is_portal() {
    if ((is_front_page() || is_home()) && get_option('tj_override_homepage', 'yes') === 'yes') {
        return true;
    }
    if (is_singular()) {
        $post = get_post();
        if ($post && has_shortcode((string) $post->post_content, 'techjobs360_portal')) {
            return true;
        }
    }
    return false;
}

// The Tier-1 "company" category resolve_job_categories() in techjobs360_pipeline.py
// always assigns exactly one of these to every scraped job post. Used both to pull
// real job listings into the portal feed and to detect a job single page.
function tj_pro_job_category_slugs() {
    return [
        'tcs-jobs', 'infosys-jobs', 'cognizant-jobs', 'harman-jobs', 'google-jobs',
        'amazon-jobs', 'accenture-jobs', 'wipro-jobs', 'capgemini-jobs', 'cisco-jobs',
        'oracle-jobs', 'mnc-tech-jobs',
    ];
}

// True when the current single post is a scraped job listing (identified by category,
// since the pipeline's postmeta is never actually persisted — see tj_pro_extract_field).
function tj_pro_is_job_single() {
    return is_singular('post') && has_category(tj_pro_job_category_slugs());
}

// MNC drive ids. Must stay in sync with the `id` fields in js/data/mnc-drives-data.js —
// publish_mnc_drives.py uses the same ids as the post slug, which is how a drive card
// finds its published page.
function tj_pro_mnc_drive_ids() {
    return [
        'mnc-tcs-nqt-2026',
        'mnc-amazon-aws-2026',
        'mnc-google-2026',
        'mnc-infosys-dse-2026',
    ];
}

// True when another SEO plugin already emits robots/schema, so we don't duplicate.
function tj_pro_seo_plugin_active() {
    return defined('WPSEO_VERSION')      // Yoast
        || class_exists('RankMath')      // Rank Math
        || defined('AIOSEO_VERSION')     // All in One SEO
        || defined('SEOPRESS_VERSION');  // SEOPress
}

// Best-effort extraction of a specifications-card field ("Company:", "Location:", etc.)
// out of a job post's rendered content, since the pipeline's custom postmeta
// (_company_name, etc.) is never actually persisted — see the tax_query note above.
// Different content-generation passes used different label wording, so try each.
function tj_pro_extract_field($content, $label_variants) {
    foreach ($label_variants as $label) {
        if (preg_match('/' . preg_quote($label, '/') . '.*?<strong[^>]*>(.*?)<\/strong>/s', $content, $m)) {
            return trim(wp_strip_all_tags(html_entity_decode($m[1])));
        }
    }
    return '';
}

// Resolve a policy page's URL by slug, whatever the permalink structure;
// falls back to a pretty path if the page does not exist yet.
function tj_pro_page_url($slug) {
    $page = get_page_by_path($slug);
    if ($page) {
        return get_permalink($page);
    }
    return home_url('/' . $slug . '/');
}

// =========================================================================
// 1. INJECT GOOGLE SEO, DISCOVER & SCHEMA.ORG JSON-LD METADATA
// =========================================================================
add_action('wp_head', function () {
    if (!tj_pro_is_portal()) {
        return;
    }
    $emit_seo = !tj_pro_seo_plugin_active();
    ?>
    <?php if ($emit_seo) : ?>
    <!-- Googlebot & Discover Directives -->
    <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1">
    <meta name="googlebot" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1">
    <?php endif; ?>
    <meta name="theme-color" content="#4F46E5">

    <!-- Preconnect Fonts -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">

    <?php if ($emit_seo) : ?>
    <!-- Schema.org Structured Data -->
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@graph": [
        {
          "@type": "Organization",
          "@id": "<?php echo home_url('/#organization'); ?>",
          "name": "TechJobs360",
          "url": "<?php echo home_url('/'); ?>"
        },
        {
          "@type": "WebSite",
          "@id": "<?php echo home_url('/#website'); ?>",
          "url": "<?php echo home_url('/'); ?>",
          "name": "TechJobs360",
          "potentialAction": {
            "@type": "SearchAction",
            "target": "<?php echo home_url('/?s={search_term_string}'); ?>",
            "query-input": "required name=search_term_string"
          }
        },
        {
          "@type": "FAQPage",
          "@id": "<?php echo home_url('/#faq'); ?>",
          "mainEntity": [
            {
              "@type": "Question",
              "name": "When will TCS NQT 2026 Batch registrations open?",
              "acceptedAnswer": {
                "@type": "Answer",
                "text": "TCS National Qualifier Test (NQT) for the 2026 batch is actively ongoing for Ninja (₹3.36 LPA), Digital (₹7.0 LPA), and Prime (₹11.5 LPA) cadres."
              }
            },
            {
              "@type": "Question",
              "name": "How is In-Hand Monthly Salary calculated under FY 2026-27 New Tax Slabs?",
              "acceptedAnswer": {
                "@type": "Answer",
                "text": "Under Section 115BAC for FY 2026-27, salaried employees receive a ₹75,000 Standard Deduction. Taxable income up to ₹7 Lakhs incurs zero tax with Section 87A rebate."
              }
            }
          ]
        }
      ]
    }
    </script>
    <?php endif; ?>
    <?php
}, 1);

// =========================================================================
// 2. ENQUEUE PORTAL ASSETS
// =========================================================================
add_action('wp_enqueue_scripts', function () {
    $is_portal = tj_pro_is_portal();
    $is_job_single = tj_pro_is_job_single();
    if (!$is_portal && !$is_job_single) {
        return;
    }

    // Both the portal SPA and individual job pages share the same design system,
    // so a job page visually matches the home page instead of falling back to the
    // site theme's generic post layout.
    wp_enqueue_style('tj-pro-design', TJ_PRO_URL . 'css/design-system.css', [], '2026.1.0');
    wp_enqueue_style('tj-pro-components', TJ_PRO_URL . 'css/components.css', ['tj-pro-design'], '2026.1.0');
    wp_enqueue_style('tj-pro-responsive', TJ_PRO_URL . 'css/responsive.css', ['tj-pro-components'], '2026.1.0');

    // Ad handling is needed on BOTH the portal and individual job pages: ad containers
    // are hidden until a unit actually fills, and this is what reveals them.
    wp_enqueue_script('tj-pro-ads', TJ_PRO_URL . 'js/modules/ads.js', [], '2026.1.0', true);

    // The JS bundle below drives the portal's single-page app (search, filters,
    // calculator, resume builder) — a job page is a plain content page and doesn't
    // need any of it.
    if (!$is_portal) {
        return;
    }

    wp_enqueue_script('tj-pro-jobs-data', TJ_PRO_URL . 'js/data/jobs-data.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-mnc-data', TJ_PRO_URL . 'js/data/mnc-drives-data.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-tracker', TJ_PRO_URL . 'js/modules/tracker.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-drawer', TJ_PRO_URL . 'js/modules/drawer.js', ['tj-pro-tracker'], '2026.1.0', true);
    wp_enqueue_script('tj-pro-calc', TJ_PRO_URL . 'js/modules/salary-calculator.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-resume', TJ_PRO_URL . 'js/modules/resume-builder.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-search', TJ_PRO_URL . 'js/modules/search-filter.js', ['tj-pro-jobs-data', 'tj-pro-drawer'], '2026.1.0', true);
    wp_enqueue_script('tj-pro-app', TJ_PRO_URL . 'js/app.js', ['tj-pro-search', 'tj-pro-calc', 'tj-pro-resume', 'tj-pro-ads'], '2026.1.0', true);

    // Feed the real AdSense ids into the app so every JS-rendered ad slot (jobs feed,
    // MNC hub) uses the same values as the PHP templates. Changing a slot in WordPress
    // options then updates the whole site without editing any JS.
    // SECURITY: Always load from WordPress options — never use hardcoded values in code.
    $tj_ads = [
        'client'      => TJ_AdSense_Auto_Placement::client_id(),
        'displaySlot' => get_option('tjads_slot_display'),
        'articleSlot' => get_option('tjads_slot_article'),
        'feedSlot'    => get_option('tjads_slot_feed'),
    ];

    // If an MNC drive has been published as a real post (slug == the drive id, set by
    // publish_mnc_drives.py), hand the app its permalink so the card opens that full
    // page instead of the in-page drawer.
    $tj_drive_urls = [];
    foreach (tj_pro_mnc_drive_ids() as $drive_id) {
        $drive_post = get_page_by_path($drive_id, OBJECT, 'post');
        if ($drive_post && $drive_post->post_status === 'publish') {
            $tj_drive_urls[$drive_id] = get_permalink($drive_post);
        }
    }

    wp_add_inline_script(
        'tj-pro-app',
        'window.TJ_ADS = ' . wp_json_encode($tj_ads) . ';'
        . 'window.TJ_DRIVE_URLS = ' . wp_json_encode((object) $tj_drive_urls) . ';',
        'before'
    );

    // Pass dynamic WordPress Job listings if available.
    // Jobs are identified by category, NOT by the scraper's _company_name post meta:
    // that meta key is never registered via register_post_meta(), so when the Python
    // pipeline POSTs a job through the REST API, WordPress silently drops that
    // unregistered meta key on write — it is never actually saved. A meta_query on it
    // therefore matches nothing. Categories are unaffected by REST meta registration.
    $tj_job_category_slugs = tj_pro_job_category_slugs();
    $wp_jobs = [];
    $query = new WP_Query([
        'post_type'           => ['post', 'job_listing'],
        'posts_per_page'      => 50,
        'post_status'         => 'publish',
        'ignore_sticky_posts' => true,
        'tax_query'           => [
            [
                'taxonomy' => 'category',
                'field'    => 'slug',
                'terms'    => $tj_job_category_slugs, // OR relation across all listed slugs
            ],
        ],
    ]);

    $tj_company_labels  = ['Employer / Company:', 'Hiring Enterprise:', 'Employer:', 'Company:'];
    $tj_location_labels = ['Work Location:', 'Primary Location:', 'Location:'];
    $tj_salary_labels   = ['Annual CTC Package:', 'Compensation Range:', 'CTC Package:', 'Salary:'];

    if ($query->have_posts()) {
        while ($query->have_posts()) {
            $query->the_post();
            $id = get_the_ID();
            $raw_content = get_the_content();

            $company = get_post_meta($id, '_company_name', true)
                ?: tj_pro_extract_field($raw_content, $tj_company_labels)
                ?: 'Verified Tech Partner';
            $location = get_post_meta($id, '_job_location', true)
                ?: tj_pro_extract_field($raw_content, $tj_location_labels)
                ?: 'India / Remote';
            $salary = get_post_meta($id, 'fsp_salary', true)
                ?: tj_pro_extract_field($raw_content, $tj_salary_labels)
                ?: '₹8,00,000 – ₹24,00,000 PA';

            $wp_jobs[] = [
                'id' => 'wp-' . $id,
                'url' => get_permalink($id),
                'title' => get_the_title(),
                'company' => $company,
                'companyLogo' => mb_substr($company !== 'Verified Tech Partner' ? $company : get_the_title(), 0, 1),
                'logoColor' => '#4F46E5',
                'verified' => true,
                'featured' => is_sticky(),
                'isMncDrive' => false,
                'batch' => '2025 & 2026 Batch',
                'batchYears' => ['2026', '2025'],
                'roleCategory' => 'software-engineering',
                'workMode' => (stripos($location, 'remote') !== false) ? 'Remote' : 'On-site',
                'location' => $location,
                'country' => 'India',
                'experience' => '0 - 2 Years',
                'ctcRange' => $salary,
                'ctcMin' => 8,
                'ctcMax' => 24,
                'basePay' => $salary,
                'joiningBonus' => 'Applicable',
                'stocks' => 'N/A',
                'postedDate' => human_time_diff(get_the_time('U'), current_time('timestamp')) . ' ago',
                'applyUrl' => get_permalink($id),
                'skills' => ['Java', 'Python', 'React', 'SQL'],
                'description' => wp_strip_all_tags(get_the_excerpt() ?: get_the_content()),
                'eligibility' => [
                    'degree' => 'B.Tech / B.E / MCA / M.Tech',
                    'cgpa' => '60% or 6.0 CGPA',
                    'batchesAllowed' => '2024, 2025, 2026 Batches'
                ],
                'interviewRounds' => [
                    ['round' => 'Round 1: Online Assessment', 'details' => 'Aptitude and Coding questions.'],
                    ['round' => 'Round 2: Technical Interview', 'details' => 'Core concepts, projects, and live problem-solving.']
                ]
            ];
        }
        wp_reset_postdata();
    }

    if (!empty($wp_jobs)) {
        wp_add_inline_script('tj-pro-jobs-data', 'if (typeof TECH_JOBS_DATABASE !== "undefined") { TECH_JOBS_DATABASE.unshift(...' . json_encode($wp_jobs) . '); }', 'after');
    }
});

// =========================================================================
// 3. SHORTCODES FOR SEAMLESS EMBEDDING
// =========================================================================
add_shortcode('techjobs360_portal', function () {
    ob_start();
    include TJ_PRO_PATH . 'templates/portal-template.php';
    return ob_get_clean();
});

add_shortcode('techjobs360_salary_calc', function () {
    return '<div id="salary-calc-standalone"><script>document.addEventListener("DOMContentLoaded", function() { SalaryCalculator.renderUI("salary-calc-standalone"); });</script></div>';
});

add_shortcode('techjobs360_resume_builder', function () {
    return '<div id="resume-builder-standalone"><script>document.addEventListener("DOMContentLoaded", function() { ResumeBuilder.renderUI("resume-builder-standalone"); });</script></div>';
});

add_shortcode('techjobs360_blog_archive', function () {
    ob_start();
    include TJ_PRO_PATH . 'templates/blog-archive-template.php';
    return ob_get_clean();
});

// =========================================================================
// 4. AUTO-OVERRIDE HOMEPAGE OPTION, JOB SINGLES, AND BLOG ARCHIVE
// =========================================================================
add_action('template_include', function ($template) {
    if (is_front_page() || is_home()) {
        $override = get_option('tj_override_homepage', 'yes');
        if ($override === 'yes' && file_exists(TJ_PRO_PATH . 'templates/portal-template.php')) {
            return TJ_PRO_PATH . 'templates/portal-template.php';
        }
    }
    // Give an individual job post the same header/footer/branding as the portal,
    // instead of the site theme's generic single-post layout.
    if (tj_pro_is_job_single() && file_exists(TJ_PRO_PATH . 'templates/job-single-template.php')) {
        return TJ_PRO_PATH . 'templates/job-single-template.php';
    }
    // Blog archive page (/blog/) uses dedicated template for SEO and UX
    if (is_page() && (get_the_ID() == get_option('tj_blog_page_id') || get_page_by_path('blog', OBJECT, 'page'))) {
        if (file_exists(TJ_PRO_PATH . 'templates/blog-archive-template.php')) {
            return TJ_PRO_PATH . 'templates/blog-archive-template.php';
        }
    }
    return $template;
});

// =========================================================================
// 5. ADSENSE CONFIGURATION ADMIN PAGE
//    Securely manage AdSense Publisher ID and slot IDs through WordPress options.
//    Never commit these IDs to public code — always load from WordPress.
// =========================================================================
add_action('admin_menu', function () {
    add_submenu_page(
        'options-general.php',
        'TechJobs360 Ad Settings',
        'TechJobs360 Ads',
        'manage_options',
        'techjobs360-ads',
        'tj_pro_render_ads_settings'
    );
});

function tj_pro_render_ads_settings() {
    if (!current_user_can('manage_options')) {
        wp_die('Unauthorized');
    }

    if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['tj_ads_nonce'])) {
        check_admin_referer('tj_ads_save', 'tj_ads_nonce');

        update_option('tjads_pub_id', sanitize_text_field($_POST['tjads_pub_id'] ?? ''));
        update_option('tjads_slot_display', sanitize_text_field($_POST['tjads_slot_display'] ?? ''));
        update_option('tjads_slot_article', sanitize_text_field($_POST['tjads_slot_article'] ?? ''));
        update_option('tjads_slot_feed', sanitize_text_field($_POST['tjads_slot_feed'] ?? ''));

        echo '<div class="notice notice-success is-dismissible"><p>AdSense settings saved.</p></div>';
    }

    $pub_id = get_option('tjads_pub_id', '');
    $slot_display = get_option('tjads_slot_display', '');
    $slot_article = get_option('tjads_slot_article', '');
    $slot_feed = get_option('tjads_slot_feed', '');
    ?>
    <div class="wrap">
        <h1>TechJobs360 Ad Settings</h1>
        <p>Configure AdSense Publisher ID and ad slots. These values are stored securely in the WordPress database, never in public code.</p>
        <form method="post" style="max-width: 500px;">
            <?php wp_nonce_field('tj_ads_save', 'tj_ads_nonce'); ?>
            <table class="form-table">
                <tr>
                    <th><label for="tjads_pub_id">AdSense Publisher ID</label></th>
                    <td><input type="text" name="tjads_pub_id" id="tjads_pub_id" value="<?php echo esc_attr($pub_id); ?>" class="regular-text" placeholder="ca-pub-XXXXXXXXXXXXXXXX"></td>
                </tr>
                <tr>
                    <th><label for="tjads_slot_display">Display Ad Slot</label></th>
                    <td><input type="text" name="tjads_slot_display" id="tjads_slot_display" value="<?php echo esc_attr($slot_display); ?>" class="regular-text" placeholder="1234567890"></td>
                </tr>
                <tr>
                    <th><label for="tjads_slot_article">Article Ad Slot</label></th>
                    <td><input type="text" name="tjads_slot_article" id="tjads_slot_article" value="<?php echo esc_attr($slot_article); ?>" class="regular-text" placeholder="1234567890"></td>
                </tr>
                <tr>
                    <th><label for="tjads_slot_feed">Feed Ad Slot</label></th>
                    <td><input type="text" name="tjads_slot_feed" id="tjads_slot_feed" value="<?php echo esc_attr($slot_feed); ?>" class="regular-text" placeholder="1234567890"></td>
                </tr>
            </table>
            <?php submit_button(); ?>
        </form>
    </div>
    <?php
}

// =========================================================================
// 5. SEED PAGES ON ACTIVATION
//    Creates /blog/, /privacy-policy/, /terms-of-service/, and /editorial-policy/ pages
// =========================================================================
function tj_pro_seed_pages() {
    // Create blog archive page
    if (!get_page_by_path('blog')) {
        $blog_page = wp_insert_post([
            'post_title'   => 'Blog',
            'post_name'    => 'blog',
            'post_content' => '[techjobs360_blog_archive]',
            'post_status'  => 'publish',
            'post_type'    => 'page',
        ]);
        update_option('tj_blog_page_id', $blog_page);
    }

    // Create policy pages
    $pages = [
        'privacy-policy'   => 'Privacy Policy',
        'terms-of-service' => 'Terms of Service',
        'editorial-policy' => 'Editorial Policy',
    ];

    foreach ($pages as $slug => $title) {
        if (get_page_by_path($slug)) {
            continue; // Respect any existing page with this slug.
        }

        $file = TJ_PRO_PATH . 'content/' . $slug . '.html';
        if (!file_exists($file)) {
            continue;
        }
        $content = file_get_contents($file);
        // {{DATE}} in the source files is filled in at seed time.
        $content = str_replace('{{DATE}}', date('F Y'), $content);

        wp_insert_post([
            'post_title'   => $title,
            'post_name'    => $slug,
            'post_content' => $content,
            'post_status'  => 'publish',
            'post_type'    => 'page',
        ]);
    }
}
register_activation_hook(__FILE__, 'tj_pro_seed_pages');
