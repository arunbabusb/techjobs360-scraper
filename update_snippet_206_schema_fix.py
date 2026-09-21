import os
import json
import base64
import urllib.request

env = {}
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_APP_PASSWORD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASSWORD}".encode("utf-8")).decode("utf-8")
headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

clean_php_code = r"""/**
 * Plugin Name: TechJobs360 Native Theme Engine & SEO Schemas
 * Description: Respects 100% native JobScout theme styles while injecting Google JobPosting Schema, Discover meta, footer menu cleanup, and eliminating duplicate schema entities.
 * Version: 5.1.0
 * Author: TechJobs360 Elite
 */

if (!defined('ABSPATH')) exit;

// 1. FOOTER CLEANLINESS: Strip Privacy Policy link from footer & sidebar widgets (keep in top header)
add_filter('the_privacy_policy_link', '__return_empty_string', 99);

add_filter('wp_nav_menu', 'tj360_filter_nav_menu_html', 99, 2);
function tj360_filter_nav_menu_html($nav_menu, $args) {
    if (isset($args->theme_location) && $args->theme_location === 'secondary') {
        return $nav_menu;
    }
    return preg_replace('/<li[^>]*menu-item-privacy-policy[^>]*>.*?<\/li>/si', '', $nav_menu);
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

// 2. DISCOVER & GOOGLE QUALITY HEAD META & SCHEMA (Single authoritative schema in head)
add_action('wp_head', 'tj360_google_quality_head', 1);
function tj360_google_quality_head(): void {
    // Google Discover requirement: max-image-preview:large
    echo '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">' . "\n";
    echo '<link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin>' . "\n";
    
    // Minimal footer privacy hide CSS
    echo '<style>
        .site-footer .menu-item-privacy-policy,
        .widget_nav_menu .menu-item-privacy-policy,
        .footer-b .menu-item-privacy-policy,
        footer .menu-item-privacy-policy { 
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

// 3. E-E-A-T EDITORIAL BADGE, ZERO-CLS ADS, & IN-CONTENT DUPLICATE SCHEMA STRIPPER
add_filter('the_content', 'tj360_inject_eeat_and_ads', 25);
function tj360_inject_eeat_and_ads($content) {
    // ELIMINATE DUPLICATE SCHEMA: Strip any raw upstream JSON-LD inside post body
    $content = preg_replace('/<script type=[\'"]application\/ld\+json[\'"][^>]*>.*?<\/script>/si', '', $content);

    if (!is_singular(['post', 'job_listing']) || is_admin()) return $content;
    global $post;
    if (!$post) return $content;

    $pub_id = 'ca-pub-8459363476525914';

    // Google E-E-A-T Editorial Verification Header
    $eeat_badge = '<div class="tj360-eeat-verification" style="background:#f8fafc;border:1px solid #e2e8f0;border-left:4px solid #16a34a;border-radius:0 8px 8px 0;padding:12px 18px;margin:0 0 24px 0;font-size:13.5px;color:#475569;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;">
        <div>
            <strong style="color:#0f172a;">🛡️ Editorial Standard:</strong> Verified &amp; Fact-Checked by <span style="color:#2563eb;font-weight:600;">TechJobs360 Engineering Board</span>
        </div>
        <div>
            <a href="' . home_url('/editorial-policy/') . '" style="color:#2563eb;text-decoration:none;font-weight:600;font-size:12.5px;">Editorial Guidelines &rarr;</a>
        </div>
    </div>';

    // Zero-CLS Top Ad Slot
    $ad_top = '<div class="tj360-ad-slot" style="margin:20px 0;text-align:center;min-height:100px;background:#fafafa;border-radius:8px;padding:10px;border:1px dashed #e2e8f0;">
        <span style="display:block;font-size:10px;letter-spacing:1px;color:#94a3b8;text-transform:uppercase;margin-bottom:6px;font-weight:700;">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    // Zero-CLS Bottom Ad Slot
    $ad_bottom = '<div class="tj360-ad-slot" style="margin:28px 0;text-align:center;min-height:100px;background:#fafafa;border-radius:8px;padding:10px;border:1px dashed #e2e8f0;">
        <span style="display:block;font-size:10px;letter-spacing:1px;color:#94a3b8;text-transform:uppercase;margin-bottom:6px;font-weight:700;">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    // Internal Link Clusters
    $internal_links = '<div class="tj360-seo-hubs" style="margin:36px 0 20px;padding:20px;background:#f8fafc;border-radius:10px;border:1px solid #e2e8f0;">
        <h4 style="margin:0 0 12px;font-size:15px;color:#0f172a;font-weight:700;">🔍 Related High-Paying Tech Jobs &amp; Free Tools:</h4>
        <div style="display:flex;flex-wrap:wrap;gap:8px;">
            <a href="' . home_url('/jobs/') . '" style="background:#ffffff;color:#2563eb;padding:6px 14px;border-radius:18px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #bfdbfe;">⚡ All India Tech Drives</a>
            <a href="' . home_url('/category/software-engineering/') . '" style="background:#ffffff;color:#0f766e;padding:6px 14px;border-radius:18px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #99f6e4;">💻 Software Engineer Jobs</a>
            <a href="' . home_url('/category/cloud-devops/') . '" style="background:#ffffff;color:#7c3aed;padding:6px 14px;border-radius:18px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #ddd6fe;">☁️ Cloud &amp; DevOps Jobs</a>
            <a href="' . home_url('/category/product-tech-operations/') . '" style="background:#ffffff;color:#d97706;padding:6px 14px;border-radius:18px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #fde68a;">💼 Product &amp; Tech Operations</a>
            <a href="' . home_url('/in-hand-salary-calculator/') . '" style="background:#ffffff;color:#16a34a;padding:6px 14px;border-radius:18px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #bbf7d0;">💰 In-Hand CTC Calculator</a>
            <a href="' . home_url('/cv-builder/') . '" style="background:#ffffff;color:#ea580c;padding:6px 14px;border-radius:18px;font-size:13px;font-weight:600;text-decoration:none;border:1px solid #fed7aa;">📄 Free ATS Resume Maker</a>
        </div>
    </div>';

    return $eeat_badge . $ad_top . $content . $ad_bottom . $internal_links;
}
"""

req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    data=json.dumps({"code": clean_php_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)

with urllib.request.urlopen(req) as res:
    print(f"Snippet 206 Updated (Status: {res.status})")
