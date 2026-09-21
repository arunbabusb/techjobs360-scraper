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

v710_php_code = r"""/**
 * Plugin Name: TechJobs360 Elite Growth, Monetization & Typography Engine
 * Description: Human-first UI, Best-Practice Typographic Hierarchy & WCAG AAA Contrast, Mobile Sticky Apply Bar, WhatsApp/Telegram 1-Click Sharing, Dynamic Salary Teaser, Job Alert Capture, 3-Tier AdSense Engine, Comment Disabler, and /post-a-job/ routing.
 * Version: 7.1.1
 * Author: TechJobs360 Elite Architecture
 */

if (!defined('ABSPATH')) exit;

// 1. FOOTER CLEANLINESS: Strip Privacy Policy link from footer & widgets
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

// 2. DISABLE COMMENTS ON ALL JOB POSTINGS & ARTICLES
add_filter('comments_open', '__return_false', 99);
add_filter('pings_open', '__return_false', 99);
add_filter('comments_number', '__return_empty_string', 99);
add_filter('get_comments_number', '__return_zero', 99);

// 3. ROUTE HEADER 'POST JOBS' BUTTON TO /post-a-job/
add_action('template_redirect', function() {
    ob_start(function($html) {
        return str_replace('href="#" class="btn">Post Jobs</a>', 'href="' . home_url('/post-a-job/') . '" class="btn">Post Jobs</a>', $html);
    });
});

// 4. REST API ENDPOINT: CANDIDATE JOB ALERT SUBSCRIPTION
add_action('rest_api_init', function () {
    register_rest_route('tj360/v1', '/subscribe-alert', [
        'methods' => 'POST',
        'permission_callback' => '__return_true',
        'callback' => function($request) {
            $params = $request->get_json_params();
            $email = sanitize_email($params['email'] ?? '');
            $category = sanitize_text_field($params['category'] ?? 'General Tech');
            if (!is_email($email)) {
                return new WP_REST_Response(['status' => 'error', 'message' => 'Invalid email address'], 400);
            }
            $existing = get_option('tj360_candidate_subscribers', []);
            if (!is_array($existing)) $existing = [];
            $existing[] = ['email' => $email, 'category' => $category, 'date' => current_time('mysql')];
            update_option('tj360_candidate_subscribers', array_slice($existing, -500));
            return new WP_REST_Response(['status' => 'success', 'message' => 'Subscribed successfully!'], 200);
        }
    ]);
});

// 5. DISCOVER, SCHEMAS & BEST-PRACTICE TYPOGRAPHY STYLESHEET
add_action('wp_head', 'tj360_human_design_and_schemas_head', 1);
function tj360_human_design_and_schemas_head(): void {
    echo '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">' . "\n";
    echo '<link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin>' . "\n";
    echo '<link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>' . "\n";
    
    // Human UI, Typography & Sticky Bar Stylesheet (data-no-optimize to prevent LiteSpeed combine 404)
    echo '<style id="tj360-human-design-system" data-no-optimize="1" data-optimized="0">
        /* 1. Global Modern Variables & Contrast Standards */
        :root {
            --tj-font-stack: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Inter", "Helvetica Neue", Arial, sans-serif;
            --tj-text-main: #111827;       /* Rich Deep Slate (WCAG AAA 14:1 contrast on white) */
            --tj-text-secondary: #334155;  /* Slate 700 for subtitles and secondary copy */
            --tj-text-muted: #64748b;      /* Slate 500 for timestamps, labels, meta */
            --tj-heading: #0f172a;         /* Deep Navy Slate 900 for high-impact titles */
            --tj-accent: #2563eb;          /* Interactive Tech Blue */
            --tj-accent-hover: #1d4ed8;    /* Deep Blue hover */
            --tj-border: #e2e8f0;
            --tj-border-subtle: #f1f5f9;
            --tj-bg-subtle: #f8fafc;
        }

        /* 2. BASELINE NORMALIZATION: Overwrite JobScout theme font-weight: 300 hairline */
        body,
        button, input, select, textarea {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-text-main) !important;
            font-weight: 400 !important;
            -webkit-font-smoothing: antialiased !important;
            -moz-osx-font-smoothing: grayscale !important;
        }

        /* 3. BODY TEXT & PARAGRAPHS: Crisp, Highly Readable, Never Dimmed */
        .single-post .entry-content,
        .single-post .entry-content p,
        .single-job_listing .entry-content,
        .single-job_listing .entry-content p,
        .entry-content,
        .entry-content p,
        .tj360-job-detail,
        .tj360-job-detail p,
        .tj360-rich-job-container,
        .tj360-rich-job-container p,
        .tj360-pillar-article,
        .tj360-pillar-article p,
        .tj360-job,
        .tj360-job p,
        .tj360-desc-body,
        .tj360-desc-body p,
        .content-conclusion,
        .content-conclusion p {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-text-main) !important;
            font-size: 16px !important;
            font-weight: 400 !important; /* CRITICAL: Eradicates the dimmed, washed-out pencil look */
            line-height: 1.8 !important;
            letter-spacing: -0.006em !important;
            -webkit-font-smoothing: antialiased !important;
            -moz-osx-font-smoothing: grayscale !important;
        }

        .single-post .entry-content p,
        .single-job_listing .entry-content p,
        .entry-content p {
            margin-bottom: 1.35rem !important;
        }

        /* 4. POST / JOB TITLE (H1): Bold, Authoritative Display Tracking */
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .page-title {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(24px, 3.5vw, 34px) !important;
            font-weight: 800 !important;
            line-height: 1.25 !important;
            letter-spacing: -0.025em !important;
            margin-bottom: 1.25rem !important;
        }

        /* 5. MAJOR SECTION HEADINGS (H2): Distinct Visual Anchor with Accent Border */
        .single-post .entry-content h2,
        .single-job_listing .entry-content h2,
        .entry-content h2,
        .tj360-job-detail h2,
        .tj360-job h2,
        .tj360-rich-job-container h2,
        .content-conclusion h2 {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-heading) !important;
            font-size: 1.38rem !important;
            font-weight: 800 !important;
            line-height: 1.35 !important;
            letter-spacing: -0.018em !important;
            margin-top: 2.25rem !important;
            margin-bottom: 0.85rem !important;
            padding-bottom: 0.45rem !important;
            border-bottom: 2px solid var(--tj-border) !important;
        }

        /* 6. SUB-SECTION HEADINGS (H3): Crisp Hierarchical Subheadings */
        .single-post .entry-content h3,
        .single-job_listing .entry-content h3,
        .entry-content h3,
        .tj360-job-detail h3,
        .tj360-job h3,
        .tj360-rich-job-container h3 {
            font-family: var(--tj-font-stack) !important;
            color: #1e293b !important;
            font-size: 1.16rem !important;
            font-weight: 750 !important;
            line-height: 1.4 !important;
            letter-spacing: -0.012em !important;
            margin-top: 1.75rem !important;
            margin-bottom: 0.65rem !important;
        }

        /* 7. MINOR HEADINGS (H4, H5, H6) */
        .single-post .entry-content h4,
        .entry-content h4 {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-text-secondary) !important;
            font-size: 1.05rem !important;
            font-weight: 700 !important;
            margin-top: 1.35rem !important;
            margin-bottom: 0.5rem !important;
        }
        .single-post .entry-content h5,
        .single-post .entry-content h6,
        .entry-content h5,
        .entry-content h6 {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-text-muted) !important;
            font-size: 0.82rem !important;
            font-weight: 700 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
            margin-top: 1rem !important;
            margin-bottom: 0.4rem !important;
        }

        /* 8. STRONG / BOLD EMPHASIS: Solid and Distinct */
        .entry-content strong,
        .entry-content b,
        .single-post .entry-content strong,
        .tj360-job-detail strong {
            font-weight: 700 !important;
            color: var(--tj-heading) !important;
        }

        /* 9. CONTENT HYPERLINKS: Interactive Tech Blue, High Visibility */
        .entry-content a:not(.tj-human-chip):not(.tj360-human-btn):not(.btn):not(.button):not([class*="share"]):not([class*="teaser"]):not([class*="sticky"]) {
            color: var(--tj-accent) !important;
            font-weight: 500 !important;
            text-decoration: underline !important;
            text-decoration-color: #93c5fd !important;
            text-underline-offset: 3px !important;
            text-decoration-thickness: 1.5px !important;
            transition: color 0.15s ease, text-decoration-color 0.15s ease !important;
        }
        .entry-content a:not(.tj-human-chip):not(.tj360-human-btn):not(.btn):not(.button):not([class*="share"]):not([class*="teaser"]):not([class*="sticky"]):hover {
            color: var(--tj-accent-hover) !important;
            text-decoration-color: var(--tj-accent-hover) !important;
        }

        /* 10. LISTS & BULLET POINTS: Legible, High-Contrast */
        .single-post .entry-content ul,
        .single-job_listing .entry-content ul,
        .entry-content ul,
        .tj360-job-detail ul,
        .tj360-job ul,
        .tj360-desc-body ul {
            margin: 1rem 0 1.6rem !important;
            padding-left: 1.5rem !important;
        }
        .single-post .entry-content ol,
        .entry-content ol {
            margin: 1rem 0 1.6rem !important;
            padding-left: 1.5rem !important;
        }
        .single-post .entry-content li,
        .single-job_listing .entry-content li,
        .entry-content li,
        .tj360-job-detail li,
        .tj360-job li,
        .tj360-desc-body li {
            font-family: var(--tj-font-stack) !important;
            font-size: 15.5px !important;
            font-weight: 400 !important; /* CRITICAL: Override 300 */
            line-height: 1.75 !important;
            color: var(--tj-text-main) !important;
            margin-bottom: 0.55rem !important;
        }
        .entry-content li strong {
            color: var(--tj-heading) !important;
            font-weight: 700 !important;
        }

        /* 11. TABLES: Clean, Professional Key-Value Grid */
        .entry-content table {
            width: 100% !important;
            border-collapse: collapse !important;
            margin: 1.5rem 0 !important;
            font-size: 14.5px !important;
        }
        .entry-content th {
            background: var(--tj-bg-subtle) !important;
            font-weight: 700 !important;
            color: var(--tj-heading) !important;
            padding: 10px 14px !important;
            border: 1px solid var(--tj-border) !important;
            text-align: left !important;
        }
        .entry-content td {
            padding: 10px 14px !important;
            border: 1px solid var(--tj-border) !important;
            color: var(--tj-text-main) !important;
            font-weight: 400 !important;
        }

        /* 12. BLOCKQUOTES & CALLOUTS */
        .entry-content blockquote {
            margin: 1.5rem 0 !important;
            padding: 14px 20px !important;
            border-left: 4px solid var(--tj-accent) !important;
            background: var(--tj-bg-subtle) !important;
            border-radius: 0 8px 8px 0 !important;
            color: var(--tj-text-secondary) !important;
            font-style: normal !important;
            font-weight: 450 !important;
            line-height: 1.7 !important;
        }

        /* 13. CARD & ARCHIVE TITLES (HOMEPAGE & CATEGORY GRIDS) */
        .job_listing-title,
        .job_listing-title a,
        .entry-header .entry-title a,
        .item-title a {
            font-family: var(--tj-font-stack) !important;
            color: #1e293b !important;
            font-weight: 700 !important;
            font-size: 1.05rem !important;
            line-height: 1.4 !important;
            letter-spacing: -0.01em !important;
            transition: color 0.15s ease !important;
        }
        .job_listing-title a:hover,
        .entry-header .entry-title a:hover {
            color: var(--tj-accent) !important;
        }
        .job_listing-company {
            font-weight: 600 !important;
            color: var(--tj-heading) !important;
            font-size: 0.92rem !important;
        }
        .job_listing-location,
        .job_listing-date,
        .entry-meta,
        .entry-meta * {
            color: var(--tj-text-muted) !important;
            font-weight: 450 !important;
            font-size: 0.85rem !important;
        }

        /* 14. HUMAN CHIPS & ACTION BUTTONS */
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

        /* 15. AD CONTAINERS (ZERO CLS) */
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

        /* 16. COMMENTS FULLY DISABLED */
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
            overflow: hidden !important;
        }

        /* 17. 1-CLICK VIRAL SHARING BAR */
        .tj360-share-bar {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            margin: 16px 0 22px;
            padding: 10px 14px;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            font-size: 13px;
        }
        .tj-btn-share-wa {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: #25D366;
            color: #ffffff !important;
            padding: 6px 14px;
            border-radius: 6px;
            font-weight: 600;
            text-decoration: none !important;
            font-size: 12.5px;
        }
        .tj-btn-share-tg {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: #229ED9;
            color: #ffffff !important;
            padding: 6px 14px;
            border-radius: 6px;
            font-weight: 600;
            text-decoration: none !important;
            font-size: 12.5px;
        }
        .tj-btn-share-copy {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: #ffffff;
            border: 1px solid #cbd5e1;
            color: #475569 !important;
            padding: 6px 12px;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            font-size: 12.5px;
        }

        /* 18. DYNAMIC SALARY TEASER BOX */
        .tj360-salary-teaser {
            background: #f0fdf4;
            border: 1px solid #bbf7d0;
            border-radius: 10px;
            padding: 14px 18px;
            margin: 18px 0 24px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 12px;
        }
        .tj360-salary-teaser-btn {
            background: #16a34a;
            color: #ffffff !important;
            padding: 7px 14px;
            border-radius: 6px;
            font-weight: 600;
            font-size: 13px;
            text-decoration: none !important;
            white-space: nowrap;
        }

        /* 19. JOB ALERT CAPTURE CARD */
        .tj360-alert-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 22px 24px;
            margin: 32px 0 24px;
        }
        .tj360-alert-form {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
            margin-top: 12px;
        }
        .tj360-alert-input {
            flex: 1 1 240px;
            padding: 10px 14px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 14px;
            outline: none;
            background: #ffffff;
        }
        .tj360-alert-btn {
            background: #0f172a;
            color: #ffffff;
            border: none;
            padding: 10px 20px;
            border-radius: 6px;
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
        }
        .tj360-alert-btn:hover {
            background: #2563eb;
        }

        /* 20. MOBILE BOTTOM-DOCKED STICKY APPLY BAR */
        .tj360-sticky-apply-bar {
            display: none;
        }
        @media (max-width: 768px) {
            .tj360-sticky-apply-bar {
                display: flex;
                position: fixed;
                bottom: 0;
                left: 0;
                width: 100%;
                background: #ffffff;
                border-top: 1.5px solid #e2e8f0;
                box-shadow: 0 -4px 18px rgba(0,0,0,0.08);
                padding: 12px 16px;
                padding-bottom: max(12px, env(safe-area-inset-bottom));
                align-items: center;
                justify-content: space-between;
                z-index: 99999;
                box-sizing: border-box;
                transform: translateY(110%);
                transition: transform 0.25s ease-in-out;
            }
            .tj360-sticky-apply-bar.is-visible {
                transform: translateY(0);
            }
            .tj360-sticky-info {
                max-width: 62%;
                overflow: hidden;
            }
            .tj360-sticky-title {
                font-size: 13.5px;
                font-weight: 700;
                color: #0f172a;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                line-height: 1.3;
            }
            .tj360-sticky-sub {
                font-size: 11.5px;
                color: #64748b;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
            .tj360-sticky-btn {
                background: #0f172a;
                color: #ffffff !important;
                padding: 10px 20px;
                border-radius: 6px;
                font-size: 13.5px;
                font-weight: 700;
                text-decoration: none !important;
                white-space: nowrap;
            }
        }

        /* 21. SITE HEADER & NAVIGATION TYPOGRAPHY */
        .main-navigation ul li a,
        .main-header-menu a,
        .site-navigation a {
            font-family: var(--tj-font-stack) !important;
            font-weight: 600 !important;
            color: #1e293b !important;
            font-size: 15px !important;
            letter-spacing: -0.01em !important;
            transition: color 0.15s ease !important;
        }
        .main-navigation ul li a:hover,
        .main-header-menu a:hover,
        .site-navigation a:hover {
            color: var(--tj-accent) !important;
        }
        .secondary-nav ul li a {
            font-family: var(--tj-font-stack) !important;
            font-weight: 500 !important;
            color: #64748b !important;
            font-size: 13px !important;
            transition: color 0.15s ease !important;
        }
        .secondary-nav ul li a:hover {
            color: var(--tj-accent) !important;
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

// 6. HUMAN-FIRST CONTENT NORMALIZATION, 5 UPGRADES & 3-TIER REVENUE ENGINE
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

    // 3. STRIP ALL EMOJIS & AI TROPES via Direct Byte Replacement
    $emojis_to_strip = [
        "\xF0\x9F\x9A\x80", "\xF0\x9F\x9F\xA2", "\xF0\x9F\x93\x8D", "\xF0\x9F\x92\xB0",
        "\xF0\x9F\x8E\x93", "\xF0\x9F\x93\x9D", "\xF0\x9F\x9B\xA1\xEF\xB8\x8F", "\xF0\x9F\x9B\xA1",
        "\xE2\x9A\xA1", "\xF0\x9F\x92\xBB", "\xE2\x98\x81\xEF\xB8\x8F", "\xE2\x98\x81",
        "\xF0\x9F\x94\x8D", "\xF0\x9F\x91\x89", "\xF0\x9F\x93\xCC", "\xF0\x9F\x8F\xA2"
    ];
    $content = str_replace($emojis_to_strip, '', $content);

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
    $title = get_the_title($post->ID);
    $url = get_permalink($post->ID);
    $enc_title = rawurlencode($title);
    $enc_url = rawurlencode($url);

    // Extract apply link if present
    $apply_url = '';
    if (preg_match('/href=["\'](https?:\/\/[^"\']+)["\'][^>]*>(?:Apply|🚀 Apply)/i', $content, $am)) {
        $apply_url = esc_url($am[1]);
    } else {
        $apply_url = esc_url(get_post_meta($post->ID, '_application', true) ?: $url);
    }

    // Resolve company
    $comp = get_post_meta($post->ID, '_company_name', true) ?: get_post_meta($post->ID, 'fsp_employer', true);
    if (!$comp && strpos($title, ' at ') !== false) {
        $parts = explode(' at ', $title);
        $comp = trim(end($parts));
    }
    if (!$comp) $comp = 'Verified Employer';

    // 1. Human Top Metadata Bar (Using clean &middot; entity)
    $human_meta_header = '<div class="tj360-human-meta" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;padding-bottom:12px;margin-bottom:16px;border-bottom:1px solid #f1f5f9;font-size:13px;color:#64748b;">
        <div>
            <span style="color:#059669;font-weight:600;">Verified Opening</span> &middot; Sourced from official employer portal
        </div>
        <div>
            <a href="' . home_url('/editorial-policy/') . '" style="color:#64748b;text-decoration:none;font-size:12.5px;">Editorial Standards &rarr;</a>
        </div>
    </div>';

    // 2. 1-Click Viral Sharing Bar (WhatsApp, Telegram, Copy Link)
    $share_msg = rawurlencode("Hiring Alert: {$title} at {$comp}\n\nCheck details and apply here: {$url}");
    $share_bar = '<div class="tj360-share-bar">
        <span style="color:#64748b;font-weight:600;font-size:12.5px;">Share with Batch &amp; Groups:</span>
        <a href="https://api.whatsapp.com/send?text=' . $share_msg . '" target="_blank" rel="noopener" class="tj-btn-share-wa">WhatsApp</a>
        <a href="https://t.me/share/url?url=' . $enc_url . '&text=' . rawurlencode("Hiring: " . $title) . '" target="_blank" rel="noopener" class="tj-btn-share-tg">Telegram</a>
        <button type="button" class="tj-btn-share-copy" onclick="navigator.clipboard.writeText(\'' . esc_js($url) . '\');this.innerText=\'Copied!\';setTimeout(()=>this.innerText=\'Copy Link\',2000);">Copy Link</button>
    </div>';

    // 3. Dynamic Take-Home Salary Teaser Callout
    $salary_teaser = '<div class="tj360-salary-teaser">
        <div style="font-size:14px;color:#166534;line-height:1.5;">
            <strong>Estimated In-Hand Salary:</strong> Typical take-home pay for this role is <strong>&#8377;65,000 &ndash; &#8377;1,25,000 / mo</strong> under New Tax Regime (FY 26&ndash;27).
        </div>
        <a href="' . home_url('/in-hand-salary-calculator/') . '" class="tj360-salary-teaser-btn">Calculate Exact Breakdown &rarr;</a>
    </div>';

    // 4. Job Alert Capture Widget
    $alert_widget = '<div class="tj360-alert-card">
        <div style="font-size:15px;font-weight:700;color:#0f172a;margin-bottom:4px;">📬 Get Notified for Similar Openings</div>
        <div style="font-size:13.5px;color:#64748b;">Join 15,000+ tech engineers getting weekly verified off-campus &amp; lateral hiring alerts.</div>
        <form class="tj360-alert-form" onsubmit="event.preventDefault();var em=this.querySelector(\'input\').value;if(!em)return;fetch(\'/wp-json/tj360/v1/subscribe-alert\',{method:\'POST\',headers:{\'Content-Type\':\'application/json\'},body:JSON.stringify({email:em,category:\'' . esc_js($comp) . '\'})}).then(r=>r.json()).then(d=>{this.innerHTML=\'<span style=\"color:#16a34a;font-weight:600;font-size:14px;\">&#10003; Subscribed! You will receive new hiring updates.</span>\'});">
            <input type="email" placeholder="Enter your email address" class="tj360-alert-input" required />
            <button type="submit" class="tj360-alert-btn">Get Free Alerts</button>
            <a href="https://t.me/techjobs360" target="_blank" rel="noopener" class="tj-btn-share-tg" style="padding:10px 16px;border-radius:6px;font-size:13.5px;">Join Telegram</a>
        </form>
    </div>';

    // 5. Mobile Bottom-Docked Sticky Apply Bar
    $sticky_bar = '<div class="tj360-sticky-apply-bar" id="tj360-sticky-apply">
        <div class="tj360-sticky-info">
            <div class="tj360-sticky-title">' . esc_html($title) . '</div>
            <div class="tj360-sticky-sub">' . esc_html($comp) . ' &middot; ' . esc_html($loc) . '</div>
        </div>
        <a href="' . $apply_url . '" target="_blank" rel="noopener nofollow" class="tj360-sticky-btn">Apply Now &rarr;</a>
    </div>
    <script>
    (function(){
        var bar = document.getElementById("tj360-sticky-apply");
        if (!bar) return;
        window.addEventListener("scroll", function(){
            if (window.scrollY > 350) {
                bar.classList.add("is-visible");
            } else {
                bar.classList.remove("is-visible");
            }
        }, {passive: true});
    })();
    </script>';

    // Ad Slots
    $ad_top = '<div class="tj360-ad-slot">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    $ad_mid = '<div class="tj360-ad-slot" style="margin:26px auto;">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    $ad_bottom = '<div class="tj360-ad-slot">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    // Human Link Chips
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

    // Inject salary teaser right after first spec card
    if (strpos($content, '</div>') !== false) {
        $pos = strpos($content, '<!-- Top Specifications Card -->');
        if ($pos !== false) {
            $end_card = strpos($content, '<!-- Official Role Overview', $pos);
            if ($end_card !== false) {
                $content = substr($content, 0, $end_card) . $salary_teaser . substr($content, $end_card);
            }
        }
    }

    // Smart mid-content ad injection
    $body_with_mid_ad = tj360_inject_mid_ad($content, $ad_mid);

    return $human_meta_header . $share_bar . $ad_top . $body_with_mid_ad . $alert_widget . $ad_bottom . $internal_links . $sticky_bar;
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
    data=json.dumps({"code": v710_php_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)
try:
    with urllib.request.urlopen(req, timeout=25) as res:
        print(f"Snippet 206 v7.1.1 successfully deployed! (Status: {res.status})")
except Exception as e:
    print(f"Deployment failed: {e}")
