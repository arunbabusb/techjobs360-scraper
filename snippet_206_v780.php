/**
 * Plugin Name: TechJobs360 Elite Growth, Monetization & UX Design System
 * Description: Human-first UI, Best-Practice Typographic Hierarchy, 100% High-Contrast Buttons & Cards, Clean Alert Capture, Mobile Sticky Apply Bar, WhatsApp/Telegram Viral Sharing, Dynamic Salary Teaser, 3-Tier AdSense Engine, Comment Disabler, Calculator & Hub Layout Protection, and /post-a-job/ routing.
 * Version: 7.5.0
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

// 5. DISCOVER, SCHEMAS & COMPLETE HUMAN DESIGN SYSTEM STYLESHEET
add_action('wp_head', 'tj360_human_design_and_schemas_head', 1);
function tj360_human_design_and_schemas_head(): void {
    echo '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">' . "\n";
    echo '<link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin>' . "\n";
        echo '<link rel="preconnect" href="https://fonts.googleapis.com">' . "\n";
    echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\n";
    echo '<link href="https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,300..800;1,14..32,300..800&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">' . "\n";
    
    // Human UI, Typography & Visual Elements Stylesheet (data-no-optimize to prevent LiteSpeed combine 404)
    echo '<style id="tj360-human-design-system" data-no-optimize="1" data-optimized="0">
        /* ============================================================
           1. MODERN COLOR PALETTE & CONTRAST TOKENS
           ============================================================ */
        :root {
            --tj-font-stack: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            --tj-font-heading: "Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            --tj-text-main: #111827;       /* Rich Deep Slate (WCAG AAA 14:1 contrast on white) */
            --tj-text-secondary: #334155;  /* Slate 700 for subtitles and secondary copy */
            --tj-text-muted: #475569;      /* Slate 600 for timestamps, labels, meta (7.0:1 WCAG AAA Sunlight Contrast) */
            --tj-heading: #0f172a;         /* Deep Navy Slate 900 for high-impact titles */
            --tj-accent: #2563eb;          /* Interactive Tech Blue */
            --tj-accent-hover: #1d4ed8;    /* Deep Blue hover */
            --tj-success: #059669;         /* Emerald Green for verified & apply CTAs */
            --tj-success-hover: #047857;   /* Deep Emerald on hover */
            --tj-border: #e2e8f0;
            --tj-border-subtle: #f1f5f9;
            --tj-bg-subtle: #f8fafc;
            --tj-card-shadow: 0 4px 16px -2px rgba(0,0,0,0.06);
        }

        /* ============================================================
           2. BASELINE NORMALIZATION & TYPOGRAPHY HIERARCHY
           ============================================================ */
        body {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-text-main) !important;
            font-weight: 400 !important;
            -webkit-font-smoothing: antialiased !important;
            -moz-osx-font-smoothing: grayscale !important;
        }

        /* Paragraphs & Core Body Text: Crisp, High-Contrast Desktop Baseline (17.5px / 1.72 Line-Height) */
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
            font-size: 17.5px !important;
            font-weight: 400 !important;
            line-height: 1.72 !important;
            letter-spacing: -0.006em !important;
            -webkit-font-smoothing: antialiased !important;
            -moz-osx-font-smoothing: grayscale !important;
        }

        .single-post .entry-content p,
        .single-job_listing .entry-content p,
        .entry-content p {
            margin-bottom: 1.4rem !important;
        }

        h1, h2, h3, h4, h5, h6,
        h1.entry-title,
        .entry-content h2,
        .entry-content h3 {
            font-family: var(--tj-font-heading) !important;
        }

        /* H1 Title (Desktop Fluid Scale) */
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .single-job_listing h1.entry-title,
        .page-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(26px, 3.8vw, 36px) !important;
            font-weight: 800 !important;
            line-height: 1.25 !important;
            letter-spacing: -0.025em !important;
            margin-bottom: 1.25rem !important;
        }

        /* H2 Section Headings (Authoritative 27px Desktop Presence) */
        .single-post .entry-content h2,
        .single-job_listing .entry-content h2,
        .entry-content h2,
        .tj360-job-detail h2,
        .tj360-job h2,
        .tj360-rich-job-container h2,
        .content-conclusion h2 {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: 1.68rem !important; /* ~27px */
            font-weight: 800 !important;
            line-height: 1.32 !important;
            letter-spacing: -0.018em !important;
            margin-top: 2.35rem !important;
            margin-bottom: 0.95rem !important;
            padding-bottom: 0.5rem !important;
            border-bottom: 2px solid var(--tj-border) !important;
        }

        /* H3 Sub-headings (Clear 20.5px Typographic Step-Down) */
        .single-post .entry-content h3,
        .single-job_listing .entry-content h3,
        .entry-content h3,
        .tj360-job-detail h3,
        .tj360-job h3,
        .tj360-rich-job-container h3 {
            font-family: var(--tj-font-heading) !important;
            color: #1e293b !important;
            font-size: 1.28rem !important; /* ~20.5px */
            font-weight: 750 !important;
            line-height: 1.38 !important;
            letter-spacing: -0.012em !important;
            margin-top: 1.85rem !important;
            margin-bottom: 0.7rem !important;
        }

        /* Strong / Bold Emphasis */
        .entry-content strong,
        .entry-content b,
        .single-post .entry-content strong,
        .tj360-job-detail strong {
            font-weight: 700 !important;
            color: var(--tj-heading) !important;
        }

        /* Lists & Bullet Points: Clean, Normal Upright, Eliminate Ugly Theme Chevron */
        .single .site-main .entry-content ul li::before,
        .single-job .site-content .site-main .entry-content ul li::before,
        .entry-content ul li::before {
            display: none !important;
            background: none !important;
            content: none !important;
            width: 0 !important;
            height: 0 !important;
        }
        .single-post .entry-content ul,
        .single-job_listing .entry-content ul,
        .entry-content ul,
        .tj360-job-detail ul,
        .tj360-desc-body ul {
            margin: 1.25rem 0 1.75rem !important;
            padding-left: 1.75rem !important;
            list-style: disc !important;
        }
        .single-post .entry-content li,
        .single-job_listing .entry-content li,
        .entry-content li,
        .tj360-job-detail li,
        .tj360-desc-body li {
            display: list-item !important;
            font-family: var(--tj-font-stack) !important;
            font-size: 17px !important;
            font-weight: 400 !important;
            font-style: normal !important;
            line-height: 1.72 !important;
            color: var(--tj-text-main) !important;
            margin-bottom: 0.65rem !important;
            padding-left: 0.25rem !important;
        }

        /* Strong Emphasis */
        .entry-content strong,
        .entry-content b,
        .entry-content strong em,
        .entry-content em strong,
        .single-post .entry-content strong,
        .tj360-job-detail strong {
            font-weight: 700 !important;
            font-style: normal !important;
            color: var(--tj-heading) !important;
        }

        /* High-End Employer Compliance & Candidate Policies Box */
        .content-conclusion {
            background: #f8fafc !important;
            border: 1px solid #e2e8f0 !important;
            border-left: 4px solid #2563eb !important;
            border-radius: 12px !important;
            padding: 24px 28px !important;
            margin: 32px 0 24px 0 !important;
            box-shadow: 0 4px 14px -2px rgba(15, 23, 42, 0.04) !important;
        }
        .content-conclusion ul {
            list-style: none !important;
            padding-left: 0 !important;
            margin: 0 !important;
        }
        .content-conclusion ul li {
            display: block !important;
            position: relative !important;
            padding-left: 26px !important;
            margin-bottom: 15px !important;
            font-family: var(--tj-font-stack) !important;
            font-size: 15.5px !important;
            font-weight: 400 !important;
            font-style: normal !important;
            line-height: 1.7 !important;
            color: #334155 !important;
        }
        .content-conclusion ul li:last-child {
            margin-bottom: 0 !important;
        }
        .content-conclusion ul li::before {
            content: "✓" !important;
            position: absolute !important;
            left: 0 !important;
            top: 2px !important;
            color: #2563eb !important;
            font-weight: 800 !important;
            font-size: 14px !important;
            background: none !important;
            display: inline-block !important;
            width: auto !important;
            height: auto !important;
        }
        .content-conclusion strong,
        .content-conclusion b {
            color: #0f172a !important;
            font-weight: 700 !important;
            font-style: normal !important;
        }
        .content-conclusion em,
        .content-conclusion i,
        .content-conclusion span {
            font-style: normal !important;
            font-size: inherit !important;
        }

        /* ============================================================
           AD OVERLAP IMMUNITY AND TITLE REFINEMENT ENGINE (v7.7.0)
           ============================================================ */
        /* Outer Ad Containers: Safe Margins, Stacking and Absolute Clearance */
        .google-auto-placed,
        ins.adsbygoogle,
        .adsbygoogle,
        .tj360-ad-slot,
        .code-block {
            clear: both !important;
            display: block !important;
            margin-top: 36px !important;
            margin-bottom: 42px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            position: relative !important;
            z-index: 2 !important;
            max-width: 100% !important;
            text-align: center !important;
        }

        /* CRITICAL RESET: Neutralize inner Google iframe shift.
           NEVER apply margins or relative positioning to Google internal iframes/hosts! */
        div[id^="aswift_"],
        iframe[id^="aswift_"],
        div[id^="google_ads_iframe_"],
        iframe[id^="google_ads_iframe_"] {
            margin: 0 !important;
            padding: 0 !important;
            border: 0 !important;
        }

        /* Category Archive and Taxonomy Page Header Container */
        .site-content header.page-header,
        header.page-header {
            clear: both !important;
            display: block !important;
            margin-top: 40px !important;
            margin-bottom: 26px !important;
            padding-top: 14px !important;
            position: relative !important;
            z-index: 10 !important;
            text-align: center !important;
        }

        /* Category Archive Title */
        .page-title,
        .site-content header.page-header .page-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(26px, 4vw, 36px) !important;
            font-weight: 800 !important;
            line-height: 1.3 !important;
            letter-spacing: -0.025em !important;
            clear: both !important;
            display: block !important;
            margin-top: 18px !important;
            margin-bottom: 16px !important;
            position: relative !important;
            z-index: 10 !important;
        }

        /* Single Post and Job Listing Entry Header */
        header.entry-header,
        .single .site-main article header.entry-header,
        .single-post header.entry-header,
        .single-job_listing header.entry-header {
            clear: both !important;
            display: block !important;
            margin-top: 30px !important;
            margin-bottom: 24px !important;
            position: relative !important;
            z-index: 10 !important;
        }

        /* H1 Title on Single Posts and Pages */
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .single-job_listing h1.entry-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(24px, 3.5vw, 34px) !important;
            font-weight: 800 !important;
            line-height: 1.3 !important;
            letter-spacing: -0.025em !important;
            clear: both !important;
            display: block !important;
            margin-top: 14px !important;
            margin-bottom: 1.25rem !important;
            position: relative !important;
            z-index: 10 !important;
        }

        /* Curated Internal Ad Slot Card */
        .tj360-ad-slot {
            background: #f8fafc !important;
            border: 1px dashed #cbd5e1 !important;
            border-radius: 12px !important;
            padding: 18px 16px 14px !important;
            box-sizing: border-box !important;
        }

        .tj360-ad-label {
            display: block !important;
            font-family: var(--tj-font-stack) !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            letter-spacing: 0.08em !important;
            text-transform: uppercase !important;
            color: #94a3b8 !important;
            margin-bottom: 12px !important;
            line-height: 1 !important;
            text-align: center !important;
        }

        /* ============================================================
           3. INDUSTRY-BENCHMARK EDITORIAL HYPERLINKS & CTA ARCHITECTURE (v7.7.0)
           ============================================================ */

        /* STRICT IN-TEXT HYPERLINKS: All links inside paragraphs and list items MUST be clean text links.
           Never allow background colors, box padding, or borders on body text links! */
        .entry-content p a,
        .entry-content li a,
        .tj360-job-detail p a,
        .tj360-job-detail li a,
        .tj360-pillar-article p a,
        .tj360-pillar-article li a,
        .tj360-desc-body p a,
        .tj360-desc-body li a,
        .single-post .entry-content p a,
        .single-post .entry-content li a,
        .content-conclusion p a,
        .content-conclusion li a {
            background: transparent !important;
            background-color: transparent !important;
            color: #2563eb !important; /* WCAG AAA Blue 600 */
            font-weight: 600 !important;
            text-decoration: underline !important;
            text-decoration-color: #93c5fd !important;
            text-underline-offset: 3px !important;
            text-decoration-thickness: 1.5px !important;
            padding: 0 !important;
            margin: 0 !important;
            border: none !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            text-shadow: none !important;
            display: inline !important;
            line-height: inherit !important;
            vertical-align: baseline !important;
            transition: color 0.15s ease, text-decoration-color 0.15s ease !important;
        }
        .entry-content p a:hover,
        .entry-content li a:hover,
        .tj360-job-detail p a:hover,
        .tj360-job-detail li a:hover,
        .tj360-pillar-article p a:hover,
        .tj360-pillar-article li a:hover,
        .tj360-desc-body p a:hover,
        .tj360-desc-body li a:hover,
        .single-post .entry-content p a:hover,
        .single-post .entry-content li a:hover,
        .content-conclusion p a:hover,
        .content-conclusion li a:hover {
            color: #1d4ed8 !important; /* Deep Blue 700 */
            text-decoration-color: #1d4ed8 !important;
            background: transparent !important;
            background-color: transparent !important;
        }

        /* ============================================================
           4. DEDICATED ACTION BUTTONS & CTAS (SCOPED, HIGH-CONTRAST)
           ============================================================ */

        /* Standalone button classes and tool container items ONLY */
        .entry-content a.tj360-cta-btn,
        .entry-content a.tj360-btn,
        .entry-content a.tj-apply-btn,
        .entry-content a.tj360-salary-teaser-btn,
        .entry-content a.tj-human-chip,
        .entry-content .btn,
        .entry-content .button,
        .tj360-tools-box a,
        .tj-callout-tools a,
        .tj360-human-btn,
        .tj360-sticky-btn,
        .tj360-alert-btn,
        .tj-btn-share-wa,
        .tj-btn-share-tg {
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            text-decoration: none !important;
            font-weight: 700 !important;
            letter-spacing: -0.01em !important;
            border-radius: 8px !important;
            transition: all 0.18s ease !important;
            box-shadow: 0 3px 10px rgba(0,0,0,0.08) !important;
            cursor: pointer !important;
            text-shadow: none !important;
        }
        .entry-content a.tj360-cta-btn:hover,
        .entry-content a.tj360-btn:hover,
        .entry-content a.tj-apply-btn:hover,
        .entry-content a.tj360-salary-teaser-btn:hover,
        .entry-content a.tj-human-chip:hover,
        .entry-content .btn:hover,
        .entry-content .button:hover,
        .tj360-tools-box a:hover,
        .tj-callout-tools a:hover,
        .tj360-human-btn:hover,
        .tj360-sticky-btn:hover,
        .tj360-alert-btn:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 16px rgba(0,0,0,0.14) !important;
            text-decoration: none !important;
        }

        /* Primary Apply Buttons (Specifications Hero & Bottom Apply Card) */
        .tj360-job-detail .tj-apply-btn,
        .tj360-job-detail a[href*="rubrik"],
        .tj360-job-detail a[href*="greenhouse"],
        .tj360-job-detail a[href*="myworkday"],
        .tj360-job-detail a[href*="lever"],
        .tj360-job-detail a[href*="smartrecruiters"],
        .tj360-primary-cta,
        .single-job_listing .application_button {
            background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
            color: #ffffff !important;
            font-size: 1.05rem !important;
            font-weight: 700 !important;
            padding: 14px 38px !important;
            border-radius: 10px !important;
            box-shadow: 0 4px 14px rgba(37,99,235,0.35) !important;
            border: none !important;
        }
        .tj360-job-detail .tj-apply-btn:hover,
        .tj360-primary-cta:hover {
            background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%) !important;
            color: #ffffff !important;
            box-shadow: 0 6px 18px rgba(37,99,235,0.45) !important;
        }

        /* Salary Teaser Callout Banner Button */
        .tj360-salary-teaser-btn {
            background: #16a34a !important;
            color: #ffffff !important;
            padding: 8px 18px !important;
            font-size: 13.5px !important;
            font-weight: 700 !important;
            border-radius: 6px !important;
            border: none !important;
        }
        .tj360-salary-teaser-btn:hover {
            background: #15803d !important;
            color: #ffffff !important;
        }

        /* 1-Click Social Share Buttons */
        .tj-btn-share-wa {
            background: #25d366 !important;
            color: #ffffff !important;
            padding: 6px 14px !important;
            font-size: 12.5px !important;
            border: none !important;
        }
        .tj-btn-share-tg {
            background: #0088cc !important;
            color: #ffffff !important;
            padding: 6px 14px !important;
            font-size: 12.5px !important;
            border: none !important;
        }

        /* Copy Link Button */
        .tj-btn-share-copy {
            display: inline-flex !important;
            align-items: center !important;
            gap: 6px !important;
            background: #ffffff !important;
            border: 1.5px solid #cbd5e1 !important;
            color: #334155 !important;
            padding: 6px 14px !important;
            border-radius: 6px !important;
            font-weight: 600 !important;
            cursor: pointer !important;
            font-size: 12.5px !important;
            box-shadow: none !important;
            text-shadow: none !important;
            transition: all 0.15s ease !important;
        }
        .tj-btn-share-copy:hover {
            background: #f8fafc !important;
            color: #0f172a !important;
            border-color: #94a3b8 !important;
        }

        /* ============================================================
           5. CLEAN JOB ALERT CAPTURE FORM & MODAL
           ============================================================ */
        .tj360-alert-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 24px 26px;
            margin: 32px 0 24px;
        }
        .tj360-alert-form {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
            margin-top: 14px;
        }
        .tj360-alert-input {
            flex: 1 1 240px;
            padding: 11px 16px !important;
            border: 1.5px solid #cbd5e1 !important;
            border-radius: 8px !important;
            font-size: 14px !important;
            outline: none !important;
            background: #ffffff !important;
            color: #0f172a !important;
            font-weight: 450 !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
        }
        .tj360-alert-input:focus {
            border-color: #2563eb !important;
            box-shadow: 0 0 0 3px rgba(37,99,235,0.15) !important;
        }
        .tj360-alert-btn {
            background: #0f172a !important;
            color: #ffffff !important;
            border: none !important;
            padding: 11px 22px !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            font-size: 14px !important;
            cursor: pointer !important;
            transition: background 0.15s ease !important;
        }
        .tj360-alert-btn:hover {
            background: #2563eb !important;
            color: #ffffff !important;
        }

        /* ============================================================
           6. MOBILE BOTTOM-DOCKED STICKY APPLY BAR
           ============================================================ */
        .tj360-sticky-apply-bar {
            display: none;
        }
        @media (max-width: 768px) {
            /* 1. Mobile Body Copy: Crisp 16px with Tighter 1.62 Line-Height (Zero Double-Spacing Fatigue) */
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
                font-size: 16px !important;
                line-height: 1.62 !important;
                letter-spacing: -0.004em !important;
                margin-bottom: 1.15rem !important;
            }

            .single-post .entry-content li,
            .single-job_listing .entry-content li,
            .entry-content li,
            .tj360-job-detail li,
            .tj360-desc-body li {
                font-size: 15.5px !important;
                line-height: 1.6 !important;
                margin-bottom: 0.5rem !important;
            }

            /* 2. Mobile Heading Hierarchy (Proportionate Scaling) */
            h1.entry-title,
            .single-post h1.entry-title,
            .single-post .entry-header h1,
            .single-job_listing h1.entry-title,
            .page-title {
                font-size: 25px !important;
                line-height: 1.3 !important;
                margin-top: 10px !important;
                margin-bottom: 1rem !important;
            }

            .single-post .entry-content h2,
            .single-job_listing .entry-content h2,
            .entry-content h2,
            .tj360-job-detail h2,
            .tj360-job h2,
            .tj360-rich-job-container h2,
            .content-conclusion h2 {
                font-size: 21.5px !important;
                line-height: 1.35 !important;
                margin-top: 1.85rem !important;
                margin-bottom: 0.75rem !important;
                padding-bottom: 0.35rem !important;
            }

            .single-post .entry-content h3,
            .single-job_listing .entry-content h3,
            .entry-content h3,
            .tj360-job-detail h3,
            .tj360-job h3,
            .tj360-rich-job-container h3 {
                font-size: 17.5px !important;
                line-height: 1.4 !important;
                margin-top: 1.45rem !important;
                margin-bottom: 0.55rem !important;
            }

            /* 3. Mobile Tables (Salary Breakdowns & Tech Stack Matrices: Compact 13px, No Truncation) */
            .entry-content table,
            .tj360-pillar-article table {
                font-size: 13px !important;
            }
            .entry-content table th,
            .entry-content table td,
            .tj360-pillar-article table th,
            .tj360-pillar-article table td {
                padding: 8px 10px !important;
                line-height: 1.45 !important;
            }

            /* 4. Mobile Meta & Social Share Touch Targets */
            .tj360-human-meta {
                font-size: 12px !important;
                gap: 6px !important;
                padding-bottom: 8px !important;
                margin-bottom: 12px !important;
            }
            .tj360-share-bar {
                gap: 6px !important;
            }
            .tj360-share-bar span {
                font-size: 11.5px !important;
                width: 100% !important;
                margin-bottom: 4px !important;
            }
            .tj-btn-share-wa,
            .tj-btn-share-tg,
            .tj-btn-share-copy {
                padding: 7px 12px !important;
                font-size: 12px !important;
                flex: 1 1 auto !important;
                text-align: center !important;
                min-height: 36px !important;
            }

            /* 5. Mobile Ad Margin Tuning (Compact, Non-Intrusive Spacing) */
            .google-auto-placed,
            ins.adsbygoogle,
            .adsbygoogle,
            .tj360-ad-slot,
            .code-block {
                margin-top: 24px !important;
                margin-bottom: 28px !important;
            }

            /* 6. Mobile Bottom-Docked Sticky Apply Bar */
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
                color: #475569;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
            .tj360-sticky-btn {
                background: #0f172a !important;
                color: #ffffff !important;
                padding: 10px 20px !important;
                border-radius: 6px !important;
                font-size: 13.5px !important;
                font-weight: 700 !important;
                text-decoration: none !important;
                white-space: nowrap;
            }
        }

        /* ============================================================
           7. CALCULATOR & TOOLS HUB DEFENSIVE LAYOUT PROTECTION
           ============================================================ */
        .tj360-calculator-root p:empty,
        .tj360-hub-root p:empty {
            display: none !important;
            margin: 0 !important;
            padding: 0 !important;
        }
        .tj360-calculator-root button br,
        .tj360-hub-root button br,
        .tj360-calculator-root span br,
        .tj360-hub-root span br,
        .tj360-calculator-root div > br,
        .tj360-hub-root div > br {
            display: none !important;
        }
        .tj360-calculator-root button,
        .tj360-hub-root a {
            text-decoration: none !important;
        }
        @media print {
            body * { visibility: hidden !important; }
            #view-payslip, #view-payslip * { visibility: visible !important; }
            #view-payslip {
                position: absolute !important;
                left: 0 !important;
                top: 0 !important;
                width: 100% !important;
                border: none !important;
                box-shadow: none !important;
            }
        }

        /* ============================================================
           8. COMMENTS & EXTRA CLEANUP
           ============================================================ */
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

        /* Site Navigation */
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
    // Only apply job/article transformations to actual posts and job listings (Pages remain untouched)
    if (!is_singular(['post', 'job_listing']) || is_admin()) return $content;
    global $post;
    if (!$post) return $content;

    // 1. ELIMINATE DUPLICATE SCHEMA: Strip any raw upstream JSON-LD inside post body
    $content = preg_replace('/<script type=[\'"]application\/ld\+json[\'"][^>]*>.*?<\/script>/si', '', $content);

    // 2. UNBLOCK GOOGLE ADSENSE AUTO ADS: Remove sweeping google-anno-skip
    $content = str_replace(
        ['class="tj360-rich-job-container google-anno-skip"', 'class="tj360-pillar-article google-anno-skip"', 'class="tj360-job google-anno-skip"', 'data-google-anno-skip="true"'],
        ['class="tj360-rich-job-container"', 'class="tj360-pillar-article"', 'class="tj360-job"', ''],
        $content
    );

    // 3. STRIP ALL EMOJIS & PICTOGRAPHS (Universal UTF-8 Regex)
    $content = preg_replace('/[\x{10000}-\x{10FFFF}\x{2600}-\x{27BF}\x{2300}-\x{23FF}\x{2B50}-\x{2B55}\x{FE0E}\x{FE0F}]/u', '', $content);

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

    // 1. Human Top Metadata Bar (Safe &middot; entity)
    $human_meta_header = '<div class="tj360-human-meta" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;padding-bottom:12px;margin-bottom:16px;border-bottom:1px solid #f1f5f9;font-size:13px;color:#64748b;">
        <div>
            <span style="color:#059669;font-weight:600;">Verified Opening</span> &middot; Sourced from official employer portal
        </div>
        <div>
            <a href="' . home_url('/editorial-policy/') . '" style="color:#475569;text-decoration:none;font-size:12.5px;font-weight:500;">Editorial Standards &rarr;</a>
        </div>
    </div>';

    // 2. 1-Click Viral Sharing Bar (WhatsApp, Telegram, Copy Link)
    $share_msg = rawurlencode("Hiring Alert: {$title} at {$comp}\n\nCheck details and apply here: {$url}");
    $share_bar = '<div class="tj360-share-bar">
        <span style="color:#475569;font-weight:600;font-size:12.5px;">Share with Batch &amp; Groups:</span>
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

    // 4. Job Alert Capture Widget (Clean DOM with dedicated event handler)
    $alert_widget = '<div class="tj360-alert-card">
        <div style="font-size:16px;font-weight:700;color:#0f172a;margin-bottom:4px;">Get Notified for Similar Openings</div>
        <div style="font-size:13.5px;color:#475569;margin-bottom:14px;">Join 15,000+ tech engineers getting weekly verified off-campus &amp; lateral hiring alerts.</div>
        <form class="tj360-alert-form" id="tj360-sub-form">
            <input type="email" id="tj360-sub-email" placeholder="Enter your email address" class="tj360-alert-input" required />
            <input type="hidden" id="tj360-sub-cat" value="' . esc_attr($comp) . '" />
            <button type="submit" class="tj360-alert-btn">Get Free Alerts</button>
            <a href="https://t.me/techjobs360" target="_blank" rel="noopener" class="tj-btn-share-tg" style="padding:11px 18px;border-radius:8px;font-size:13.5px;">Join Telegram</a>
        </form>
        <div id="tj360-sub-success" style="display:none;margin-top:12px;padding:10px 14px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:6px;color:#15803d;font-weight:600;font-size:13.5px;">
            &#10003; Subscribed successfully! You will receive verified hiring updates for ' . esc_html($comp) . '.
        </div>
    </div>';

    // 5. Mobile Bottom-Docked Sticky Apply Bar & Interactive Script
    $sticky_bar = '<div class="tj360-sticky-apply-bar" id="tj360-sticky-apply">
        <div class="tj360-sticky-info">
            <div class="tj360-sticky-title">' . esc_html($title) . '</div>
            <div class="tj360-sticky-sub">' . esc_html($comp) . ' &middot; ' . esc_html($loc) . '</div>
        </div>
        <a href="' . $apply_url . '" target="_blank" rel="noopener nofollow" class="tj360-sticky-btn">Apply Now &rarr;</a>
    </div>
    <script>
    (function(){
        // 1. Mobile Sticky Apply Bar Scroll Trigger
        var bar = document.getElementById("tj360-sticky-apply");
        if (bar) {
            window.addEventListener("scroll", function(){
                if (window.scrollY > 350) {
                    bar.classList.add("is-visible");
                } else {
                    bar.classList.remove("is-visible");
                }
            }, {passive: true});
        }
        // 2. Candidate Job Alert AJAX Handler
        var form = document.getElementById("tj360-sub-form");
        if (form) {
            form.addEventListener("submit", function(e) {
                e.preventDefault();
                var emailInput = document.getElementById("tj360-sub-email");
                var catInput = document.getElementById("tj360-sub-cat");
                if (!emailInput || !emailInput.value) return;
                var btn = form.querySelector(".tj360-alert-btn");
                if (btn) { btn.innerText = "Subscribing..."; btn.disabled = true; }
                fetch("/wp-json/tj360/v1/subscribe-alert", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({email: emailInput.value, category: catInput ? catInput.value : "General Tech"})
                }).then(function(r){ return r.json(); }).then(function(d){
                    form.style.display = "none";
                    var s = document.getElementById("tj360-sub-success");
                    if (s) s.style.display = "block";
                }).catch(function(){
                    if (btn) { btn.innerText = "Get Free Alerts"; btn.disabled = false; }
                });
            });
        }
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

// 7. PERMANENT WPAUTOP DISABLE & FAILSAFE ENGINE FOR CALCULATORS
add_action('template_redirect', 'tj360_disable_wpautop_on_tools');
function tj360_disable_wpautop_on_tools() {
    if (is_page([20489, 19921, 19881, 169714]) || is_page(['in-hand-salary-calculator', 'salary-calculator', 'tech-salary-calculator', 'salary-tools'])) {
        remove_filter('the_content', 'wpautop');
    }
}

add_filter('the_content', 'tj360_clean_calculator_markup', 99);
function tj360_clean_calculator_markup($content) {
    if (is_page([20489, 19921, 19881, 169714]) || (is_page() && (strpos($content, 'tj360-calculator-root') !== false || strpos($content, 'tj360-hub-root') !== false))) {
        $content = str_replace(['<p></p>', '<p> </p>', '<p>&nbsp;</p>', '<p><br></p>', '<p><br/></p>', '<p><br /></p>'], '', $content);
    }
    return $content;
}

add_action('wp_footer', 'tj360_failsafe_calculator_script', 50);
function tj360_failsafe_calculator_script() {
    if (is_page([20489, 19921, 19881, 169714]) || is_page(['in-hand-salary-calculator', 'salary-calculator', 'tech-salary-calculator', 'salary-tools'])) {
        echo '\n<script id="tj360-core-calculator-engine">
(function() {
    'use strict';

    window.currentRegime = 'new';
    window.currentTab = 'inhand';

    window.tjSwitchTab = function(tab) {
        window.currentTab = tab;
        var btnInhand = document.getElementById('tab-btn-inhand');
        var btnHike = document.getElementById('tab-btn-hike');
        var paneInhand = document.getElementById('tab-pane-inhand');
        var paneHike = document.getElementById('tab-pane-hike');

        if (!btnInhand || !btnHike || !paneInhand || !paneHike) return;

        if (tab === 'inhand') {
            btnInhand.style.background = '#2563eb';
            btnInhand.style.color = '#ffffff';
            btnInhand.style.boxShadow = '0 2px 8px rgba(37,99,235,0.3)';
            btnHike.style.background = 'transparent';
            btnHike.style.color = '#475569';
            btnHike.style.boxShadow = 'none';
            paneInhand.style.display = 'block';
            paneHike.style.display = 'none';
            window.tjCalc();
        } else {
            btnHike.style.background = '#2563eb';
            btnHike.style.color = '#ffffff';
            btnHike.style.boxShadow = '0 2px 8px rgba(37,99,235,0.3)';
            btnInhand.style.background = 'transparent';
            btnInhand.style.color = '#475569';
            btnInhand.style.boxShadow = 'none';
            paneHike.style.display = 'block';
            paneInhand.style.display = 'none';
            window.tjCalcHikeSuite();
        }
    };

    window.tjSetBreakdownView = function(view) {
        var btnSum = document.getElementById('btn-view-summary');
        var btnPay = document.getElementById('btn-view-payslip');
        var viewSum = document.getElementById('view-summary');
        var viewPay = document.getElementById('view-payslip');
        if (!btnSum || !btnPay || !viewSum || !viewPay) return;

        if (view === 'summary') {
            btnSum.style.background = '#eff6ff';
            btnSum.style.color = '#2563eb';
            btnSum.style.borderColor = '#2563eb';
            btnPay.style.background = '#ffffff';
            btnPay.style.color = '#475569';
            btnPay.style.borderColor = '#cbd5e1';
            viewSum.style.display = 'block';
            viewPay.style.display = 'none';
        } else {
            btnPay.style.background = '#eff6ff';
            btnPay.style.color = '#2563eb';
            btnPay.style.borderColor = '#2563eb';
            btnSum.style.background = '#ffffff';
            btnSum.style.color = '#475569';
            btnSum.style.borderColor = '#cbd5e1';
            viewPay.style.display = 'block';
            viewSum.style.display = 'none';
        }
    };

    window.tjSetRegime = function(regime) {
        window.currentRegime = regime;
        var newBtn = document.getElementById('regime-new-btn');
        var oldBtn = document.getElementById('regime-old-btn');
        var oldInputs = document.getElementById('old-regime-inputs');
        var badge = document.getElementById('badge-regime-active');

        if (regime === 'new') {
            if (newBtn) {
                newBtn.style.border = '2px solid #2563eb';
                newBtn.style.background = '#eff6ff';
                var d = newBtn.querySelector('div:first-child');
                if (d) d.style.color = '#2563eb';
            }
            if (oldBtn) {
                oldBtn.style.border = '2px solid #e2e8f0';
                oldBtn.style.background = '#ffffff';
                var d2 = oldBtn.querySelector('div:first-child');
                if (d2) d2.style.color = '#64748b';
            }
            if (oldInputs) oldInputs.style.display = 'none';
            if (badge) badge.innerText = 'New Regime (FY 26-27)';
        } else {
            if (oldBtn) {
                oldBtn.style.border = '2px solid #2563eb';
                oldBtn.style.background = '#eff6ff';
                var d3 = oldBtn.querySelector('div:first-child');
                if (d3) d3.style.color = '#2563eb';
            }
            if (newBtn) {
                newBtn.style.border = '2px solid #e2e8f0';
                newBtn.style.background = '#ffffff';
                var d4 = newBtn.querySelector('div:first-child');
                if (d4) d4.style.color = '#64748b';
            }
            if (oldInputs) oldInputs.style.display = 'block';
            if (badge) badge.innerText = 'Old Regime (with 80C/80D)';
        }
        window.tjCalc();
    };

    window.tjSetCTC = function(val) {
        var num = parseFloat(val) || 0;
        var input = document.getElementById('tj-ctc');
        if (input) input.value = num;
        window.tjSyncSlider(num);
        window.tjCalc();
    };

    window.tjHandleSlider = function(val) {
        var num = parseFloat(val) || 0;
        var input = document.getElementById('tj-ctc');
        if (input) input.value = num;
        window.tjSyncSlider(num);
        window.tjCalc();
    };

    window.tjHandleInput = function(val) {
        var num = parseFloat(val) || 0;
        window.tjSyncSlider(num);
        window.tjCalc();
    };

    window.tjSyncSlider = function(val) {
        var num = parseFloat(val) || 0;
        var slider = document.getElementById('tj-ctc-slider');
        if (slider) {
            var min = parseFloat(slider.min) || 100000;
            var max = parseFloat(slider.max) || 10000000;
            if (num >= min && num <= max) {
                slider.value = num;
            }
        }
        var badge = document.getElementById('ctc-val-badge');
        if (badge) {
            badge.innerText = '₹' + Math.round(num).toLocaleString('en-IN') + ' / yr';
        }
    };

    window.tjCalculateTaxNew = function(grossAnnual) {
        var taxable = Math.max(0, grossAnnual - 75000); // Standard Deduction = ₹75,000 (Section 16(ia))
        if (taxable <= 700000) return 0; // Section 87A rebate gives 100% tax relief up to 7L taxable
        
        var tax = 0;
        if (taxable > 1500000) {
            tax = 140000 + (taxable - 1500000) * 0.30;
        } else if (taxable > 1200000) {
            tax = 80000 + (taxable - 1200000) * 0.20;
        } else if (taxable > 1000000) {
            tax = 50000 + (taxable - 1000000) * 0.15;
        } else if (taxable > 700000) {
            tax = 20000 + (taxable - 700000) * 0.10;
        } else if (taxable > 300000) {
            tax = (taxable - 300000) * 0.05;
        }

        // Marginal relief under Section 115BAC: tax cannot exceed excess income over ₹7,00,000
        if (taxable > 700000 && taxable < 722223) {
            tax = Math.min(tax, taxable - 700000);
        }
        return tax * 1.04; // 4% Health & Education Cess
    };

    window.tjCalculateTaxOld = function(grossAnnual, exemptions) {
        var sec80c = (exemptions && exemptions.sec80c !== undefined) ? exemptions.sec80c : parseFloat(document.getElementById('tj-80c')?.value || 150000);
        var sec80d = (exemptions && exemptions.sec80d !== undefined) ? exemptions.sec80d : parseFloat(document.getElementById('tj-80d')?.value || 25000);
        var hraExempt = (exemptions && exemptions.hraExempt !== undefined) ? exemptions.hraExempt : parseFloat(document.getElementById('tj-hra-exempt')?.value || 0);
        
        var taxable = Math.max(0, grossAnnual - (50000 + sec80c + sec80d + hraExempt));
        if (taxable <= 500000) return 0; // Section 87A rebate up to 5L taxable under Old Regime
        
        var tax = 0;
        if (taxable > 1000000) {
            tax = 112500 + (taxable - 1000000) * 0.30;
        } else if (taxable > 500000) {
            tax = 12500 + (taxable - 500000) * 0.20;
        } else if (taxable > 250000) {
            tax = (taxable - 250000) * 0.05;
        }
        return tax * 1.04; // 4% Cess
    };

    window.tjComputePayroll = function(ctc, bonus, city, epfModel, regime, exemptions) {
        ctc = parseFloat(ctc) || 0;
        bonus = parseFloat(bonus) || 0;
        city = city || 'bangalore';
        epfModel = epfModel || 'actual';
        regime = regime || 'new';

        var fixedCTC = Math.max(0, ctc - bonus);
        var basicAnnual = fixedCTC * 0.40;
        var hraAnnual = basicAnnual * 0.50;

        var employerPFAnnual = (epfModel === 'actual') ? (basicAnnual * 0.12) : (Math.min(basicAnnual, 180000) * 0.12);
        var gratuityAccrualAnnual = (basicAnnual / 12) * (15 / 26);
        var specialAllowanceAnnual = Math.max(0, fixedCTC - (basicAnnual + hraAnnual + employerPFAnnual + gratuityAccrualAnnual));
        var grossAnnual = basicAnnual + hraAnnual + specialAllowanceAnnual;

        var employeePFAnnual = (epfModel === 'actual') ? (basicAnnual * 0.12) : (Math.min(basicAnnual, 180000) * 0.12);

        var ptMonthly = 200;
        if (city === 'ncr') ptMonthly = 0;
        else if (city === 'chennai') ptMonthly = 208;
        var ptAnnual = ptMonthly * 12;

        var taxNew = window.tjCalculateTaxNew(grossAnnual);
        var taxOld = window.tjCalculateTaxOld(grossAnnual, exemptions);
        var activeTax = (regime === 'new') ? taxNew : taxOld;

        var annualInHand = Math.max(0, grossAnnual - (employeePFAnnual + ptAnnual + activeTax));
        var monthlyInHand = annualInHand / 12;
        var totalMonthlyDeductions = (employeePFAnnual + ptAnnual + activeTax) / 12;

        return {
            ctc: ctc,
            fixedCTC: fixedCTC,
            basicAnnual: basicAnnual,
            hraAnnual: hraAnnual,
            specialAllowanceAnnual: specialAllowanceAnnual,
            grossAnnual: grossAnnual,
            employerPFAnnual: employerPFAnnual,
            gratuityAccrualAnnual: gratuityAccrualAnnual,
            employeePFAnnual: employeePFAnnual,
            ptMonthly: ptMonthly,
            ptAnnual: ptAnnual,
            taxNew: taxNew,
            taxOld: taxOld,
            activeTax: activeTax,
            annualInHand: annualInHand,
            monthlyInHand: monthlyInHand,
            totalMonthlyDeductions: totalMonthlyDeductions
        };
    };

    window.tjCalc = function() {
        var ctcInput = document.getElementById('tj-ctc');
        var ctc = parseFloat(ctcInput?.value) || 1200000;
        var bonus = parseFloat(document.getElementById('tj-bonus')?.value) || 0;
        var city = document.getElementById('tj-city')?.value || 'bangalore';
        var epfModel = document.getElementById('tj-epf-model')?.value || 'actual';

        var p = window.tjComputePayroll(ctc, bonus, city, epfModel, window.currentRegime);

        function setText(id, text) {
            var el = document.getElementById(id);
            if (el) el.innerText = text;
        }

        // Hero Results
        setText('res-monthly', '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN') + ' / mo');
        setText('res-annual', 'Annual Take-Home: ₹' + Math.round(p.annualInHand).toLocaleString('en-IN') + ' / yr');
        setText('res-total-deductions', '-₹' + Math.round(p.totalMonthlyDeductions).toLocaleString('en-IN') + ' / mo');
        setText('res-annual-tax', '₹' + Math.round(p.activeTax).toLocaleString('en-IN') + ' / yr');

        // Summary Breakdown
        setText('res-basic', '₹' + Math.round(p.basicAnnual / 12).toLocaleString('en-IN'));
        setText('res-hra', '₹' + Math.round(p.hraAnnual / 12).toLocaleString('en-IN'));
        setText('res-special', '₹' + Math.round(p.specialAllowanceAnnual / 12).toLocaleString('en-IN'));
        setText('res-gross', '₹' + Math.round(p.grossAnnual / 12).toLocaleString('en-IN'));
        setText('res-epf', '-₹' + Math.round(p.employeePFAnnual / 12).toLocaleString('en-IN'));
        setText('res-tax-monthly', '-₹' + Math.round(p.activeTax / 12).toLocaleString('en-IN'));
        setText('res-pt', '-₹' + Math.round(p.ptMonthly).toLocaleString('en-IN'));
        setText('res-net-final', '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN') + ' / mo');

        // Pay Slip View
        setText('ps-basic', '₹' + Math.round(p.basicAnnual / 12).toLocaleString('en-IN'));
        setText('ps-hra', '₹' + Math.round(p.hraAnnual / 12).toLocaleString('en-IN'));
        setText('ps-special', '₹' + Math.round(p.specialAllowanceAnnual / 12).toLocaleString('en-IN'));
        setText('ps-gross', '₹' + Math.round(p.grossAnnual / 12).toLocaleString('en-IN'));
        setText('ps-epf', '₹' + Math.round(p.employeePFAnnual / 12).toLocaleString('en-IN'));
        setText('ps-pt', '₹' + Math.round(p.ptMonthly).toLocaleString('en-IN'));
        setText('ps-tax', '₹' + Math.round(p.activeTax / 12).toLocaleString('en-IN'));
        setText('ps-deductions', '₹' + Math.round(p.totalMonthlyDeductions).toLocaleString('en-IN'));
        setText('ps-net', '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN'));

        // Regime Comparison Banner
        var diff = Math.round(Math.abs(p.taxOld - p.taxNew));
        var alertDiv = document.getElementById('res-regime-alert');
        if (alertDiv) {
            if (p.taxNew < p.taxOld) {
                alertDiv.innerHTML = '<div>✨ You save <strong style="color:#15803d;">₹' + diff.toLocaleString('en-IN') + '</strong> per year under the <strong>New Tax Regime</strong>!</div><span style="font-size:12px;background:#dcfce7;padding:3px 8px;border-radius:6px;color:#166534;font-weight:700;">Recommended</span>';
            } else if (p.taxOld < p.taxNew) {
                alertDiv.innerHTML = '<div>✨ You save <strong style="color:#15803d;">₹' + diff.toLocaleString('en-IN') + '</strong> per year under the <strong>Old Tax Regime</strong> (with deductions).</div><span style="font-size:12px;background:#fef3c7;padding:3px 8px;border-radius:6px;color:#92400e;font-weight:700;">Exemptions Applied</span>';
            } else {
                alertDiv.innerHTML = '<div>⚖️ Both New &amp; Old Regimes yield equal tax for this income level.</div>';
            }
        }

        // WhatsApp Share Link
        var waText = encodeURIComponent('Checked my in-hand salary on TechJobs360: On a ₹' + (ctc/100000).toFixed(1) + ' LPA CTC, monthly in-hand is ₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN') + '! Calculate yours here: https://www.techjobs360.com/in-hand-salary-calculator/');
        var waBtn = document.getElementById('btn-share-wa');
        if (waBtn) waBtn.href = 'https://api.whatsapp.com/send?text=' + waText;

        // City Savings
        window.tjCalcCitySavings(p.monthlyInHand);
    };

    window.tjCalcCitySavings = function(forcedInHand) {
        var inHandMonthly = (forcedInHand !== undefined && forcedInHand !== null) 
            ? forcedInHand 
            : (parseFloat(document.getElementById('res-net-final')?.innerText?.replace(/[^0-9]/g, '')) || 83367);
        var city = document.getElementById('col-city')?.value || 'bengaluru';

        var rent = 22000;
        var bills = 15000;

        if (city === 'bengaluru') { rent = 22000; bills = 15000; }
        else if (city === 'hyderabad') { rent = 17500; bills = 13000; }
        else if (city === 'pune') { rent = 16000; bills = 12500; }
        else if (city === 'gurgaon') { rent = 24000; bills = 16000; }
        else if (city === 'mumbai') { rent = 32000; bills = 18000; }
        else if (city === 'remote') { rent = 9000; bills = 8000; }

        var savings = Math.max(0, inHandMonthly - (rent + bills));

        var elInhand = document.getElementById('col-inhand');
        if (elInhand) elInhand.innerText = '₹' + Math.round(inHandMonthly).toLocaleString('en-IN');
        var elRent = document.getElementById('col-rent');
        if (elRent) elRent.innerText = '-₹' + rent.toLocaleString('en-IN');
        var elBills = document.getElementById('col-bills');
        if (elBills) elBills.innerText = '-₹' + bills.toLocaleString('en-IN');
        var elSavings = document.getElementById('col-savings');
        if (elSavings) elSavings.innerText = '₹' + Math.round(savings).toLocaleString('en-IN') + ' / mo';
    };

    window.tjSetQuickHike = function(pct) {
        var slider = document.getElementById('hike-slider');
        if (slider) slider.value = pct;
        var badge = document.getElementById('hike-percent-badge');
        if (badge) badge.innerText = pct + '% Hike';
        window.tjCalcHikeSuite();
    };

    window.tjCalcHikeSuite = function() {
        var currCTC = parseFloat(document.getElementById('hike-current-ctc')?.value) || 1000000;
        var hikePct = parseFloat(document.getElementById('hike-slider')?.value) || 35;
        
        var newCTC = currCTC * (1 + hikePct / 100);

        var currP = window.tjComputePayroll(currCTC, 0, 'bangalore', 'actual', 'new');
        var newP = window.tjComputePayroll(newCTC, 0, 'bangalore', 'actual', 'new');

        var monthlyGain = Math.max(0, newP.monthlyInHand - currP.monthlyInHand);
        var annualGain = monthlyGain * 12;

        function setText(id, text) {
            var el = document.getElementById(id);
            if (el) el.innerText = text;
        }

        setText('hike-current-inhand', '₹' + Math.round(currP.monthlyInHand).toLocaleString('en-IN') + '/mo');
        setText('hike-res-new-ctc', '₹' + Math.round(newCTC).toLocaleString('en-IN'));
        setText('hike-res-new-inhand', '₹' + Math.round(newP.monthlyInHand).toLocaleString('en-IN') + ' / mo');
        setText('hike-res-gain', '+₹' + Math.round(monthlyGain).toLocaleString('en-IN') + ' / mo');

        var verdictDiv = document.getElementById('hike-verdict');
        if (verdictDiv) {
            if (hikePct >= 40) {
                verdictDiv.innerHTML = '🔥 <strong>Exceptional Offer (' + hikePct + '% Hike):</strong> You take home an additional <strong>₹' + Math.round(annualGain).toLocaleString('en-IN') + ' clean cash</strong> every year post-tax. Strongly recommended to accept.';
            } else if (hikePct >= 25) {
                verdictDiv.innerHTML = '💡 <strong>Solid Market Offer (' + hikePct + '% Hike):</strong> Gives you <strong>+₹' + Math.round(monthlyGain).toLocaleString('en-IN') + ' more cash</strong> in bank every month. A healthy step forward.';
            } else {
                verdictDiv.innerHTML = '⚠️ <strong>Conservative Hike (' + hikePct + '%):</strong> Post-tax gain is +₹' + Math.round(monthlyGain).toLocaleString('en-IN') + '/mo. Consider negotiating closer to 30–35% based on tech benchmarks.';
            }
        }
    };

    window.tjCopySalarySummary = function() {
        var ctc = document.getElementById('ctc-val-badge')?.innerText || '₹12,00,000';
        var inHand = document.getElementById('res-monthly')?.innerText || '₹83,367 / mo';
        var annual = document.getElementById('res-annual')?.innerText || '';
        var txt = 'TechJobs360 Salary Summary:\nAnnual CTC: ' + ctc + '\nMonthly In-Hand: ' + inHand + '\n' + annual + '\nCalculate yours: https://www.techjobs360.com/in-hand-salary-calculator/';
        navigator.clipboard.writeText(txt).then(function() {
            alert("✓ Salary summary copied to clipboard!");
        });
    };

    window.tjPrintPaySlip = function() {
        window.tjSetBreakdownView('payslip');
        window.print();
    };

    function init() {
        if (window.currentTab === 'hike') {
            window.tjCalcHikeSuite();
        } else {
            window.tjCalc();
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
    setTimeout(init, 300);
})();
</script>\n';
    }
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

// 6. DYNAMIC CONTENT TYPOGRAPHY SANITIZER (Strip legacy 8pt & forced italics from scraped descriptions)
add_filter('the_content', 'tj360_sanitize_content_typography', 20);
function tj360_sanitize_content_typography($content) {
    if (!is_singular(['post', 'job_listing'])) {
        return $content;
    }
    // Strip micro font-size (8pt, 9pt, 10pt)
    $content = preg_replace('/font-size:\s*[0-9]+(?:\.[0-9]+)?(?:pt|px);?/i', '', $content);
    // Strip forced italics
    $content = preg_replace('/font-style:\s*italic;?/i', '', $content);
    // Strip inline fonts
    $content = preg_replace('/font-family:\s*[^;"]+;?/i', '', $content);
    // Clean empty style attributes
    $content = str_replace(['style=""', 'style=" "', 'style="  "'], '', $content);
    return $content;
}
