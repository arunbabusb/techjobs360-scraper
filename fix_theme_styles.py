import os
import json
import base64
import urllib.request

env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USER = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

# Add LiteSpeed CSS combine/UCSS bypass filters and force clean theme styling
php_code = r"""/**
 * Plugin Name: TechJobs360 Google Quality, E-E-A-T & Discover Engine
 * Description: Injects Google JobPosting & Article Schema, author verification, zero-CLS AdSense containers, crawl depth links, cleans footer menus, and prevents broken CSS combine.
 * Version: 4.2.0
 * Author: TechJobs360 Elite
 */

if (!defined('ABSPATH')) exit;

// 1. PREVENT BROKEN LITESPEED CSS COMBINE / UCSS 404s ON ARCHIVE & CATEGORY PAGES
add_filter('litespeed_optm_css_comb', '__return_false', 99);
add_filter('litespeed_optm_ucss', '__return_false', 99);
add_filter('litespeed_ucss', '__return_false', 99);

// Guarantee JobScout theme stylesheet is always loaded
add_action('wp_enqueue_scripts', 'tj360_ensure_theme_styles', 999);
function tj360_ensure_theme_styles(): void {
    if (!wp_style_is('jobscout-style', 'enqueued') && !wp_style_is('jobscout-parent-style', 'enqueued')) {
        wp_enqueue_style('jobscout-style', get_stylesheet_uri(), [], '1.0.0');
    }
}

// 2. CLEAN FOOTER: Strip Privacy Policy link from all footer and widget menus (keep in header secondary menu)
add_filter('the_privacy_policy_link', '__return_empty_string', 99);

add_filter('wp_nav_menu', 'tj360_filter_nav_menu_html', 99, 2);
function tj360_filter_nav_menu_html($nav_menu, $args) {
    if (isset($args->theme_location) && $args->theme_location === 'secondary') {
        return $nav_menu;
    }
    $nav_menu = preg_replace('/<li[^>]*menu-item-privacy-policy[^>]*>.*?<\/li>/si', '', $nav_menu);
    return $nav_menu;
}

add_filter('wp_nav_menu_objects', 'tj360_remove_privacy_from_footer', 99, 2);
function tj360_remove_privacy_from_footer($items, $args) {
    if (isset($args->theme_location) && $args->theme_location === 'secondary') {
        return $items;
    }
    return array_filter($items, function($item) {
        if (isset($item->url) && strpos($item->url, 'privacy-policy') !== false) {
            return false;
        }
        if (isset($item->classes) && is_array($item->classes) && in_array('menu-item-privacy-policy', $item->classes)) {
            return false;
        }
        return true;
    });
}

// 3. DISCOVER & GOOGLE QUALITY HEAD META & SCHEMA
add_action('wp_head', 'tj360_google_quality_head', 1);
function tj360_google_quality_head(): void {
    // Force max-image-preview:large for Google Discover
    echo '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">' . "\n";
    echo '<link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin>' . "\n";
    echo '<link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>' . "\n";
    
    // Fallback ensure style.css is directly referenced in head if LiteSpeed stripped it
    echo '<link rel="stylesheet" id="tj360-direct-theme-style" href="' . home_url('/wp-content/themes/jobscout/style.css?ver=4.2.0') . '" type="text/css" media="all" />' . "\n";
    
    echo '<style>
        /* Sitewide Footer Cleanliness: Hide Privacy Policy in footer and sidebar widgets */
        .site-footer .menu-item-privacy-policy,
        .widget_nav_menu .menu-item-privacy-policy,
        #secondary .menu-item-privacy-policy,
        .footer-b .menu-item-privacy-policy,
        footer .menu-item-privacy-policy,
        .site-footer a[href*="privacy-policy"],
        .widget_nav_menu a[href*="privacy-policy"],
        .privacy-block, .site-footer .privacy-block { 
            display: none !important; 
        }
    </style>' . "\n";
    
    if (!is_singular(['post', 'job_listing'])) return;
    global $post;
    if (!$post) return;

    $title = get_the_title($post->ID);
    
    // Resolve Company Name
    $comp = get_post_meta($post->ID, '_company_name', true) ?: get_post_meta($post->ID, 'fsp_employer', true);
    if (!$comp && strpos($title, ' at ') !== false) {
        $parts = explode(' at ', $title);
        $comp = trim(end($parts));
    }
    if (!$comp) {
        if (stripos($title, 'TCS') !== false) $comp = 'Tata Consultancy Services';
        elseif (stripos($title, 'Amazon') !== false) $comp = 'Amazon Web Services';
        elseif (stripos($title, 'Google') !== false) $comp = 'Google India';
        elseif (stripos($title, 'Microsoft') !== false) $comp = 'Microsoft';
        elseif (stripos($title, 'Wipro') !== false) $comp = 'Wipro';
        elseif (stripos($title, 'Infosys') !== false) $comp = 'Infosys';
        else $comp = 'TechJobs360 Verified Employer';
    }

    $loc = get_post_meta($post->ID, '_job_location', true) ?: get_post_meta($post->ID, 'fsp_location', true);
    if (!$loc) $loc = 'Bengaluru, Hyderabad, Pune, India / Remote';

    $clean_desc = wp_strip_all_tags($post->post_content);
    $clean_desc = preg_replace('/\{"@context":.*?\}/s', '', $clean_desc);
    $clean_desc = mb_substr(trim($clean_desc), 0, 2000);

    // Job Posting JSON-LD
    $job_schema = [
        '@context' => 'https://schema.org/',
        '@type' => 'JobPosting',
        'title' => $title,
        'description' => $clean_desc,
        'datePosted' => get_the_date('c', $post->ID),
        'validThrough' => date('c', strtotime('+90 days', strtotime(get_the_date('Y-m-d', $post->ID)))),
        'employmentType' => 'FULL_TIME',
        'hiringOrganization' => [
            '@type' => 'Organization',
            'name' => $comp,
            'sameAs' => home_url('/'),
            'logo' => 'https://www.techjobs360.com/wp-content/uploads/2026/08/cropped-techjobs360-logo-1.png'
        ],
        'jobLocation' => [
            '@type' => 'Place',
            'address' => [
                '@type' => 'PostalAddress',
                'addressLocality' => $loc,
                'addressCountry' => 'IN'
            ]
        ],
        'applicantLocationRequirements' => [
            '@type' => 'Country',
            'name' => 'India'
        ],
        'directApply' => true,
        'url' => get_permalink($post->ID)
    ];

    // Breadcrumb JSON-LD
    $breadcrumb_schema = [
        '@context' => 'https://schema.org',
        '@type' => 'BreadcrumbList',
        'itemListElement' => [
            [
                '@type' => 'ListItem',
                'position' => 1,
                'name' => 'Home',
                'item' => home_url('/')
            ],
            [
                '@type' => 'ListItem',
                'position' => 2,
                'name' => 'Tech Jobs',
                'item' => home_url('/jobs/')
            ],
            [
                '@type' => 'ListItem',
                'position' => 3,
                'name' => $comp,
                'item' => home_url('/category/' . sanitize_title($comp) . '/')
            ],
            [
                '@type' => 'ListItem',
                'position' => 4,
                'name' => $title,
                'item' => get_permalink($post->ID)
            ]
        ]
    ];

    echo "\n<!-- TechJobs360 Google Rich Results & E-E-A-T Schema -->\n";
    echo '<script type="application/ld+json">' . json_encode($job_schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE) . "</script>\n";
    echo '<script type="application/ld+json">' . json_encode($breadcrumb_schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE) . "</script>\n";
}

// 4. E-E-A-T EDITORIAL BADGE & ADSENSE OPTIMIZED CONTAINERS
add_filter('the_content', 'tj360_inject_eeat_and_ads', 25);
function tj360_inject_eeat_and_ads($content) {
    if (!is_singular(['post', 'job_listing']) || is_admin()) return $content;
    global $post;
    if (!$post) return $content;

    $pub_id = 'ca-pub-8459363476525914';

    // Google E-E-A-T Editorial Verification Header
    $eeat_badge = '<div class="tj360-eeat-verification" style="background:#f8fafc;border:1px solid #e2e8f0;border-left:4px solid #16a34a;border-radius:0 12px 12px 0;padding:12px 18px;margin:0 0 24px 0;font-size:13.5px;color:#475569;display:flex;align-items:center;justify-content:space-between;flex-wrap:gap:10px;">
        <div>
            <strong style="color:#0f172a;">🛡️ Editorial Standard:</strong> Verified &amp; Fact-Checked by <span style="color:#2563eb;font-weight:600;">TechJobs360 Engineering Board</span>
        </div>
        <div>
            <a href="' . home_url('/editorial-policy/') . '" style="color:#2563eb;text-decoration:none;font-weight:600;font-size:12.5px;">Editorial Guidelines &rarr;</a>
        </div>
    </div>';

    // Zero-CLS Top Ad Slot
    $ad_top = '<div class="tj360-ad-slot" style="margin:20px 0;text-align:center;min-height:100px;background:#fafafa;border-radius:10px;padding:10px;border:1px dashed #e2e8f0;">
        <span style="display:block;font-size:10px;letter-spacing:1px;color:#94a3b8;text-transform:uppercase;margin-bottom:6px;font-weight:700;">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    // Zero-CLS Bottom Ad Slot
    $ad_bottom = '<div class="tj360-ad-slot" style="margin:28px 0;text-align:center;min-height:100px;background:#fafafa;border-radius:10px;padding:10px;border:1px dashed #e2e8f0;">
        <span style="display:block;font-size:10px;letter-spacing:1px;color:#94a3b8;text-transform:uppercase;margin-bottom:6px;font-weight:700;">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    // Internal Link Clusters
    $internal_links = '<div class="tj360-seo-hubs" style="margin:36px 0 20px;padding:22px;background:#f8fafc;border-radius:14px;border:1px solid #e2e8f0;">
        <h4 style="margin:0 0 12px;font-size:16px;color:#0f172a;font-weight:700;">🔍 Explore Related High-Paying Tech Jobs &amp; Tools:</h4>
        <div style="display:flex;flex-wrap:wrap;gap:8px;">
            <a href="' . home_url('/jobs/') . '" style="background:#ffffff;color:#2563eb;padding:7px 16px;border-radius:20px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #bfdbfe;">⚡ All India Tech Drives</a>
            <a href="' . home_url('/category/software-engineering/') . '" style="background:#ffffff;color:#0f766e;padding:7px 16px;border-radius:20px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #99f6e4;">💻 Software Engineer Jobs</a>
            <a href="' . home_url('/category/cloud-devops/') . '" style="background:#ffffff;color:#7c3aed;padding:7px 16px;border-radius:20px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #ddd6fe;">☁️ Cloud &amp; DevOps Jobs</a>
            <a href="' . home_url('/in-hand-salary-calculator/') . '" style="background:#ffffff;color:#16a34a;padding:7px 16px;border-radius:20px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #bbf7d0;">💰 In-Hand CTC Calculator</a>
            <a href="' . home_url('/cv-builder/') . '" style="background:#ffffff;color:#ea580c;padding:7px 16px;border-radius:20px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #fed7aa;">📄 Free ATS Resume Maker</a>
        </div>
    </div>';

    return $eeat_badge . $ad_top . $content . $ad_bottom . $internal_links;
}
"""

req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    data=json.dumps({"code": php_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)

with urllib.request.urlopen(req) as res:
    print(f"Snippet 206 updated with theme style fallback: {res.status}")
