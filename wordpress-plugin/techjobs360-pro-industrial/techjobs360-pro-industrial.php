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

// True when another SEO plugin already emits robots/schema, so we don't duplicate.
function tj_pro_seo_plugin_active() {
    return defined('WPSEO_VERSION')      // Yoast
        || class_exists('RankMath')      // Rank Math
        || defined('AIOSEO_VERSION')     // All in One SEO
        || defined('SEOPRESS_VERSION');  // SEOPress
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
    if (!tj_pro_is_portal()) {
        return;
    }
    wp_enqueue_style('tj-pro-design', TJ_PRO_URL . 'css/design-system.css', [], '2026.1.0');
    wp_enqueue_style('tj-pro-components', TJ_PRO_URL . 'css/components.css', ['tj-pro-design'], '2026.1.0');
    wp_enqueue_style('tj-pro-responsive', TJ_PRO_URL . 'css/responsive.css', ['tj-pro-components'], '2026.1.0');

    wp_enqueue_script('tj-pro-jobs-data', TJ_PRO_URL . 'js/data/jobs-data.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-mnc-data', TJ_PRO_URL . 'js/data/mnc-drives-data.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-tracker', TJ_PRO_URL . 'js/modules/tracker.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-drawer', TJ_PRO_URL . 'js/modules/drawer.js', ['tj-pro-tracker'], '2026.1.0', true);
    wp_enqueue_script('tj-pro-calc', TJ_PRO_URL . 'js/modules/salary-calculator.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-resume', TJ_PRO_URL . 'js/modules/resume-builder.js', [], '2026.1.0', true);
    wp_enqueue_script('tj-pro-search', TJ_PRO_URL . 'js/modules/search-filter.js', ['tj-pro-jobs-data', 'tj-pro-drawer'], '2026.1.0', true);
    wp_enqueue_script('tj-pro-app', TJ_PRO_URL . 'js/app.js', ['tj-pro-search', 'tj-pro-calc', 'tj-pro-resume'], '2026.1.0', true);

    // Pass dynamic WordPress Job listings if available
    $wp_jobs = [];
    $query = new WP_Query([
        'post_type' => 'job_listing',
        'posts_per_page' => 50,
        'post_status' => 'publish'
    ]);

    if ($query->have_posts()) {
        while ($query->have_posts()) {
            $query->the_post();
            $id = get_the_ID();
            $wp_jobs[] = [
                'id' => 'wp-' . $id,
                'title' => get_the_title(),
                'company' => get_post_meta($id, '_company_name', true) ?: 'Verified Tech Partner',
                'companyLogo' => mb_substr(get_the_title(), 0, 1),
                'logoColor' => '#4F46E5',
                'verified' => true,
                'featured' => is_sticky(),
                'isMncDrive' => false,
                'batch' => '2025 & 2026 Batch',
                'batchYears' => ['2026', '2025'],
                'roleCategory' => 'software-engineering',
                'workMode' => get_post_meta($id, '_job_location', true) ?: 'Remote',
                'location' => get_post_meta($id, '_job_location', true) ?: 'India / Remote',
                'country' => 'India',
                'experience' => '0 - 2 Years',
                'ctcRange' => '₹8L – ₹24L PA',
                'ctcMin' => 8,
                'ctcMax' => 24,
                'basePay' => '₹8,00,000+',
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

// =========================================================================
// 4. AUTO-OVERRIDE HOMEPAGE OPTION
// =========================================================================
add_action('template_include', function ($template) {
    if (is_front_page() || is_home()) {
        $override = get_option('tj_override_homepage', 'yes');
        if ($override === 'yes' && file_exists(TJ_PRO_PATH . 'templates/portal-template.php')) {
            return TJ_PRO_PATH . 'templates/portal-template.php';
        }
    }
    return $template;
});

// =========================================================================
// 5. SEED POLICY PAGES ON ACTIVATION
//    Creates Privacy Policy, Terms of Service, and Editorial Policy pages
//    (only if a page with that slug does not already exist), so the portal
//    footer links resolve and AdSense has a live Privacy Policy.
// =========================================================================
function tj_pro_seed_policy_pages() {
    $pages = [
        'privacy-policy' => [
            'title'   => 'Privacy Policy',
            'content' => "<h2>Privacy Policy</h2>\n<p><em>Last updated: " . date('F Y') . ". Please review and edit this starter policy to match your practices.</em></p>\n<p>TechJobs360 (\"we\", \"us\") operates techjobs360.com. This policy explains what we collect and how we use it.</p>\n<h3>Information we collect</h3>\n<p>We collect standard server logs (IP address, browser type, pages viewed) and any details you voluntarily submit. We do not charge candidates or sell personal data.</p>\n<h3>Cookies and advertising</h3>\n<p>We use cookies to run the site and to serve ads. Third-party vendors, including Google, use cookies to serve ads based on prior visits to this and other websites. Google's use of advertising cookies enables it and its partners to serve ads based on your visits. You may opt out of personalised advertising via <a href=\"https://www.google.com/settings/ads\">Google Ads Settings</a> or <a href=\"https://www.aboutads.info\">aboutads.info</a>.</p>\n<h3>Analytics</h3>\n<p>We may use analytics services to understand aggregate usage. These services set their own cookies.</p>\n<h3>Your choices</h3>\n<p>You can disable cookies in your browser. To request access to or deletion of your data, contact us.</p>\n<h3>Contact</h3>\n<p>Questions about this policy? Email us at <a href=\"mailto:hello@techjobs360.com\">hello@techjobs360.com</a>.</p>",
        ],
        'terms-of-service' => [
            'title'   => 'Terms of Service',
            'content' => "<h2>Terms of Service</h2>\n<p><em>Last updated: " . date('F Y') . ". Please review and edit before relying on this text.</em></p>\n<h3>Use of the site</h3>\n<p>TechJobs360 provides job information and career tools for free. We never charge candidates. By using the site you agree to these terms.</p>\n<h3>External links</h3>\n<p>Listings link to official employer portals. We are not responsible for the content, hiring decisions, or accuracy of third-party sites.</p>\n<h3>No warranty</h3>\n<p>Information is provided \"as is\" without warranty. Verify details on the official employer portal before applying.</p>\n<h3>Limitation of liability</h3>\n<p>We are not liable for any loss arising from use of the site or reliance on its content.</p>\n<h3>Changes</h3>\n<p>We may update these terms; continued use constitutes acceptance.</p>\n<h3>Contact</h3>\n<p>Questions about these terms? Email <a href=\"mailto:hello@techjobs360.com\">hello@techjobs360.com</a>.</p>",
        ],
        'editorial-policy' => [
            'title'   => 'Editorial Policy',
            'content' => "<h2>Editorial Policy</h2>\n<p><em>Last updated: " . date('F Y') . ". Edit to reflect your actual process.</em></p>\n<h3>Verification</h3>\n<p>We aim to link only to official corporate career portals and verified drive announcements. Listings are checked against primary sources before publication.</p>\n<h3>Sourcing</h3>\n<p>Salary, eligibility, and hiring-round details are drawn from official notifications and reputable reporting, and are labelled as indicative where exact figures vary.</p>\n<h3>Corrections</h3>\n<p>If you spot an error, email <a href=\"mailto:hello@techjobs360.com\">hello@techjobs360.com</a> and we will review and correct it promptly.</p>\n<h3>Independence</h3>\n<p>We never charge candidates. Advertising is clearly labelled and kept separate from editorial listings.</p>",
        ],
    ];

    foreach ($pages as $slug => $data) {
        if (get_page_by_path($slug)) {
            continue; // Respect any existing page with this slug.
        }
        wp_insert_post([
            'post_title'   => $data['title'],
            'post_name'    => $slug,
            'post_content' => $data['content'],
            'post_status'  => 'publish',
            'post_type'    => 'page',
        ]);
    }
}
register_activation_hook(__FILE__, 'tj_pro_seed_policy_pages');
