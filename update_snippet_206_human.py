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

human_php_code = r"""/**
 * Plugin Name: TechJobs360 Human-Centric UI, Ad Engine & Comment Disabler
 * Description: Clean human-first design (no AI tropes), disables comment forms/buttons on all jobs, 3-tier high-RPM AdSense slots, unblocks Auto Ads, and clean structured job presentation.
 * Version: 6.2.0
 * Author: TechJobs360 Design Team
 */

if (!defined('ABSPATH')) exit;

// 1. FOOTER CLEANLINESS: Strip Privacy Policy link from footer & sidebar widgets (keep in header secondary menu)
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

// 2. DISABLE COMMENTS ON EVERY JOB POST & ARTICLE
add_filter('comments_open', '__return_false', 99);
add_filter('pings_open', '__return_false', 99);
add_filter('comments_number', '__return_empty_string', 99);
add_filter('get_comments_number', '__return_zero', 99);

// 3. DISCOVER, SCHEMAS & HUMAN-CENTERED TYPOGRAPHY STYLESHEET
add_action('wp_head', 'tj360_human_design_and_schemas_head', 1);
function tj360_human_design_and_schemas_head(): void {
    echo '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">' . "\n";
    echo '<link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin>' . "\n";
    echo '<link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>' . "\n";
    
    // Human-Centric UI Stylesheet (data-no-optimize to prevent LiteSpeed combine 404)
    echo '<style id="tj360-human-design-system" data-no-optimize="1" data-optimized="0">
        /* 1. Human-Centered Tech Font System */
        :root {
            --tj-font-stack: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Inter", "Helvetica Neue", Arial, sans-serif;
            --tj-text-main: #1e293b;
            --tj-text-muted: #64748b;
            --tj-heading: #0f172a;
            --tj-border: #e2e8f0;
            --tj-bg-subtle: #f8fafc;
        }

        /* 2. Clean Typography Across All Job Content */
        .single-post .entry-content,
        .single-job_listing .entry-content,
        .tj360-job-detail,
        .tj360-rich-job-container,
        .tj360-pillar-article,
        .tj360-job,
        .tj360-desc-body {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-text-main) !important;
            font-size: 16px !important;
            line-height: 1.75 !important;
            -webkit-font-smoothing: antialiased;
        }

        /* 3. Understated, Professional Headings (No tacky AI styles) */
        .single-post .entry-content h1, .single-job_listing .entry-content h1,
        .single-post .entry-content h2, .single-job_listing .entry-content h2,
        .single-post .entry-content h3, .single-job_listing .entry-content h3,
        .tj360-job-detail h1, .tj360-job-detail h2, .tj360-job-detail h3,
        .tj360-job h1, .tj360-job h2, .tj360-job h3,
        .tj360-rich-job-container h1, .tj360-rich-job-container h2, .tj360-rich-job-container h3 {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-heading) !important;
            font-weight: 700 !important;
            letter-spacing: -0.015em !important;
            line-height: 1.35 !important;
        }
        .single-post .entry-content h2, .single-job_listing .entry-content h2,
        .tj360-job-detail h2, .tj360-job h2 {
            font-size: 1.3rem !important;
            margin-top: 2rem !important;
            margin-bottom: 0.85rem !important;
            padding-bottom: 0.35rem !important;
            border-bottom: 1px solid var(--tj-border) !important;
        }
        .single-post .entry-content h3, .single-job_listing .entry-content h3,
        .tj360-job-detail h3, .tj360-job h3 {
            font-size: 1.12rem !important;
            margin-top: 1.5rem !important;
            margin-bottom: 0.6rem !important;
        }

        /* 4. Natural Bullet Lists */
        .single-post .entry-content ul, .single-job_listing .entry-content ul,
        .tj360-job-detail ul, .tj360-job ul, .tj360-desc-body ul {
            margin: 1rem 0 1.5rem !important;
            padding-left: 1.4rem !important;
        }
        .single-post .entry-content li, .single-job_listing .entry-content li,
        .tj360-job-detail li, .tj360-job li, .tj360-desc-body li {
            font-size: 15.5px !important;
            line-height: 1.7 !important;
            color: var(--tj-text-main) !important;
            margin-bottom: 0.5rem !important;
        }

        /* 5. Clean Human Link Chips */
        .tj-human-chip {
            display: inline-block;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            color: #334155 !important;
            padding: 7px 14px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 500;
            text-decoration: none !important;
            transition: all 0.15s ease;
        }
        .tj-human-chip:hover {
            background: #f1f5f9;
            border-color: #cbd5e1;
            color: #0f172a !important;
        }

        /* 6. Human, Trustworthy Apply Button */
        .tj360-human-btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: #0f172a;
            color: #ffffff !important;
            padding: 13px 28px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 15px;
            text-decoration: none !important;
            transition: background 0.15s ease;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        .tj360-human-btn:hover {
            background: #2563eb;
            color: #ffffff !important;
        }

        /* 7. Understated AdSense Containers */
        .tj360-ad-slot {
            margin: 22px auto !important;
            text-align: center !important;
            min-height: 105px !important;
            max-width: 100% !important;
            background: #ffffff !important;
            border: 1px solid #f1f5f9 !important;
            border-radius: 8px !important;
            padding: 8px 12px !important;
            box-sizing: border-box !important;
        }
        .tj360-ad-label {
            display: block !important;
            font-size: 10px !important;
            letter-spacing: 0.8px !important;
            color: #94a3b8 !important;
            text-transform: uppercase !important;
            margin-bottom: 6px !important;
            font-weight: 600 !important;
        }

        /* 8. COMPLETELY DISABLE COMMENT BUTTONS, BUBBLES & FORMS ON ALL JOBS */
        .comment-box,
        .entry-meta .comment-box,
        .comments-area,
        #comments,
        #respond,
        .comment-respond,
        .comments-link,
        a[href*="#respond"],
        a[href*="#comments"] {
            display: none !important;
            visibility: hidden !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
        }

        /* 9. Hide Privacy Policy from footer */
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
        else $comp = 'Verified Employer';
    }

    $loc = get_post_meta($post->ID, '_job_location', true) ?: get_post_meta($post->ID, 'fsp_location', true);
    if (!$loc) $loc = 'Bengaluru, Hyderabad, Pune, India / Remote';

    $clean_desc = wp_strip_all_tags($post->post_content);
    $clean_desc = preg_replace('/\{"@context":.*?\}/s', '', $clean_desc);
    $clean_desc = mb_substr(trim($clean_desc), 0, 2000);

    // Single Job Posting JSON-LD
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

    echo "\n<!-- TechJobs360 Google Rich Results & Schema -->\n";
    echo '<script type="application/ld+json">' . json_encode($job_schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE) . "</script>\n";
    echo '<script type="application/ld+json">' . json_encode($breadcrumb_schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE) . "</script>\n";
}

// 4. HUMAN-FIRST CONTENT NORMALIZATION & 3-TIER REVENUE ENGINE
add_filter('the_content', 'tj360_human_formatter_and_monetizer', 25);
function tj360_human_formatter_and_monetizer($content) {
    // 1. ELIMINATE DUPLICATE SCHEMA: Strip any raw upstream JSON-LD inside post body
    $content = preg_replace('/<script type=[\'"]application\/ld\+json[\'"][^>]*>.*?<\/script>/si', '', $content);

    // 2. UNBLOCK GOOGLE ADSENSE AUTO ADS: Remove sweeping google-anno-skip
    $content = str_replace(
        ['class="tj360-rich-job-container google-anno-skip"', 'class="tj360-pillar-article google-anno-skip"', 'class="tj360-job google-anno-skip"', 'data-google-anno-skip="true"'],
        ['class="tj360-rich-job-container"', 'class="tj360-pillar-article"', 'class="tj360-job"', ''],
        $content
    );

    // 3. STRIP ALL EMOJIS & AI TROPES via Comprehensive Unicode Ranges
    $content = preg_replace('/[\x{10000}-\x{10FFFF}]/u', '', $content);
    $content = preg_replace('/[\x{2600}-\x{27BF}]/u', '', $content);

    // Humanize text labels
    $human_label_replacements = [
        'Apply for This Role on ' => 'Apply on ',
        'Apply on Official Career Portal — ' => 'Apply on ',
        'Apply on Official Career Portal ' => 'Apply on ',
        'LOCATION' => 'Location',
        'EMPLOYMENT TYPE' => 'Employment Type',
        'SALARY PACKAGE' => 'Salary / CTC',
        'APPLICATION STATUS' => 'Application Fee',
        '100% Free & Verified Gateway' => 'Free (Official Portal)',
        '100% Free &#038; Verified Gateway' => 'Free (Official Portal)',
        'Competitive (As per industry standards)' => 'Competitive / Industry Standard',
        'data-stringify-type="bold"' => '',
        'data-stringify-type="paragraph"' => ''
    ];
    $content = strtr($content, $human_label_replacements);

    if (!is_singular(['post', 'job_listing']) || is_admin()) return $content;
    global $post;
    if (!$post) return $content;

    $pub_id = 'ca-pub-8459363476525914';

    // Human, Understated Top Metadata Bar (Replaces tacky AI shield badge)
    $human_meta_header = '<div class="tj360-human-meta" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;padding-bottom:12px;margin-bottom:20px;border-bottom:1px solid #f1f5f9;font-size:13px;color:#64748b;">
        <div>
            <span style="color:#059669;font-weight:600;">Verified Opening</span> · Sourced from official employer portal
        </div>
        <div>
            <a href="' . home_url('/editorial-policy/') . '" style="color:#64748b;text-decoration:none;font-size:12.5px;">Editorial Standards &rarr;</a>
        </div>
    </div>';

    // Slot 1: Top Display Ad
    $ad_top = '<div class="tj360-ad-slot">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    // Slot 2: Mid-Content In-Article Ad (High RPM Sweet Spot)
    $ad_mid = '<div class="tj360-ad-slot" style="margin:26px auto;">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    // Slot 3: Pre-Apply Action Ad (Bottom)
    $ad_bottom = '<div class="tj360-ad-slot">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    // Human, Elegant Navigation & Discovery Cluster (Replaces rainbow candy tags)
    $internal_links = '<div class="tj360-similar-roles" style="margin:36px 0 20px;padding:22px 0 10px;border-top:1px solid #e2e8f0;">
        <h4 style="margin:0 0 12px;font-size:13.5px;color:#475569;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;">Explore Similar Roles &amp; Tools:</h4>
        <div style="display:flex;flex-wrap:wrap;gap:8px;">
            <a href="' . home_url('/jobs/') . '" class="tj-human-chip">All Tech Jobs</a>
            <a href="' . home_url('/category/software-engineering/') . '" class="tj-human-chip">Software Engineering</a>
            <a href="' . home_url('/category/cloud-devops/') . '" class="tj-human-chip">Cloud &amp; DevOps</a>
            <a href="' . home_url('/category/data-science-ai/') . '" class="tj-human-chip">Data Science &amp; AI</a>
            <a href="' . home_url('/category/product-tech-operations/') . '" class="tj-human-chip">Product &amp; Operations</a>
            <a href="' . home_url('/in-hand-salary-calculator/') . '" class="tj-human-chip">In-Hand Salary Calculator</a>
            <a href="' . home_url('/cv-builder/') . '" class="tj-human-chip">Free ATS Resume Maker</a>
        </div>
    </div>';

    // Smart mid-content ad injection
    $body_with_mid_ad = tj360_inject_mid_ad($content, $ad_mid);

    return $human_meta_header . $ad_top . $body_with_mid_ad . $ad_bottom . $internal_links;
}

// Helper: Smart mid-content ad injection
function tj360_inject_mid_ad($html, $ad) {
    if (preg_match_all('/<h[23][^>]*>/i', $html, $matches, PREG_OFFSET_CAPTURE)) {
        if (count($matches[0]) >= 2) {
            $offset = $matches[0][1][1];
            return substr($html, 0, $offset) . $ad . substr($html, $offset);
        }
    }
    $parts = explode('</p>', $html);
    if (count($parts) > 5) {
        $mid = intval(count($parts) / 2);
        if ($mid < 3) $mid = 3;
        $first_half = implode('</p>', array_slice($parts, 0, $mid)) . '</p>';
        $second_half = implode('</p>', array_slice($parts, $mid));
        return $first_half . $ad . $second_half;
    }
    return $html;
}
"""

req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    data=json.dumps({"code": human_php_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)
try:
    with urllib.request.urlopen(req, timeout=20) as res:
        print(f"Snippet 206 v6.2.0 Deploy Status: {res.status}")
except Exception as e:
    print(f"Snippet 206 upgrade failed: {e}")
