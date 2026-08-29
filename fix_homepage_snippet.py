import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

php_code = r"""/**
 * Plugin Name: TechJobs360 Core Architecture, Homepage Engine & E-E-A-T Schema
 * Description: Powers the high-converting homepage [tj360_home], Google JobPosting Schema, E-E-A-T badges, and AdSense layout stability.
 * Version: 5.0.0
 * Author: TechJobs360 Elite
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// 1. HOMEPAGE SHORTCODE [tj360_home]
// ============================================================
add_shortcode('tj360_home', 'tj360_render_homepage');

function tj360_render_homepage(): string {
    ob_start();
    ?>
    <div class="tj360-homepage-wrapper" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #1e293b; line-height: 1.6; max-width: 1200px; margin: 0 auto; padding: 10px 16px 60px;">
        
        <style>
            .tj360-hero { background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #ffffff; border-radius: 20px; padding: 48px 32px; text-align: center; margin-bottom: 40px; box-shadow: 0 10px 30px rgba(15,23,42,0.15); }
            .tj360-hero h1 { font-size: clamp(26px, 4vw, 42px); font-weight: 800; line-height: 1.25; margin: 0 0 14px 0; color: #ffffff; letter-spacing: -0.02em; }
            .tj360-hero p { font-size: clamp(15px, 2vw, 18px); color: #94a3b8; max-width: 720px; margin: 0 auto 28px; line-height: 1.6; }
            .tj360-quick-pills { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 20px; }
            .tj360-pill { background: rgba(255,255,255,0.1); color: #f8fafc; padding: 8px 18px; border-radius: 30px; font-size: 13.5px; font-weight: 600; text-decoration: none; border: 1px solid rgba(255,255,255,0.2); transition: all 0.2s ease; }
            .tj360-pill:hover { background: #2563eb; color: #ffffff; border-color: #2563eb; transform: translateY(-2px); }
            .tj360-tools-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; margin-bottom: 48px; }
            .tj360-tool-card { background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 16px; padding: 24px; box-shadow: 0 4px 15px rgba(0,0,0,0.03); transition: all 0.2s ease; text-decoration: none; color: inherit; display: flex; flex-direction: column; justify-content: space-between; }
            .tj360-tool-card:hover { transform: translateY(-4px); box-shadow: 0 12px 28px rgba(0,0,0,0.08); border-color: #3b82f6; }
            .tj360-jobs-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 22px; margin-bottom: 48px; }
            .tj360-job-card { background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 16px; padding: 22px; box-shadow: 0 4px 12px rgba(0,0,0,0.03); transition: all 0.2s ease; text-decoration: none; color: inherit; display: flex; flex-direction: column; justify-content: space-between; }
            .tj360-job-card:hover { transform: translateY(-4px); box-shadow: 0 10px 24px rgba(0,0,0,0.06); border-color: #2563eb; }
            .tj360-section-title { font-size: 24px; font-weight: 800; color: #0f172a; margin: 0 0 20px 0; letter-spacing: -0.015em; display: flex; align-items: center; justify-content: space-between; }
            @media (max-width: 768px) {
                .tj360-hero { padding: 32px 18px; border-radius: 14px; }
                .tj360-tools-grid, .tj360-jobs-grid { grid-template-columns: 1fr; }
            }
        </style>

        <!-- 1. HERO BANNER -->
        <div class="tj360-hero">
            <span style="background: rgba(37,99,235,0.3); color: #93c5fd; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; padding: 6px 14px; border-radius: 20px; display: inline-block; margin-bottom: 14px; border: 1px solid rgba(147,197,253,0.3);">
                ⚡ India's Leading Tech Career & Off-Campus Hub
            </span>
            <h1>Find Your Next High-Paying Tech Career</h1>
            <p>Direct verified off-campus hiring drives, software engineer openings, compensation breakdowns, and interview masterclasses for 2024, 2025 &amp; 2026 batches.</p>
            
            <div class="tj360-quick-pills">
                <a href="<?php echo home_url('/jobs/'); ?>" class="tj360-pill">💼 All Tech Jobs</a>
                <a href="<?php echo home_url('/category/off-campus-drives-2026/'); ?>" class="tj360-pill">🎓 2026 Batch Drives</a>
                <a href="<?php echo home_url('/category/software-engineering/'); ?>" class="tj360-pill">💻 Software Engineer</a>
                <a href="<?php echo home_url('/category/cloud-devops/'); ?>" class="tj360-pill">☁️ Cloud &amp; DevOps</a>
                <a href="<?php echo home_url('/category/bangalore-jobs/'); ?>" class="tj360-pill">📍 Bangalore</a>
                <a href="<?php echo home_url('/category/hyderabad-jobs/'); ?>" class="tj360-pill">📍 Hyderabad</a>
                <a href="<?php echo home_url('/category/remote-tech-jobs/'); ?>" class="tj360-pill">🌍 Remote Jobs</a>
            </div>
        </div>

        <!-- 2. CAREER SUITE TOOLS (3 TILES) -->
        <div class="tj360-section-title">
            <span>🛠️ Free Career &amp; Compensation Tools</span>
        </div>
        <div class="tj360-tools-grid">
            <a href="<?php echo home_url('/cv-builder/'); ?>" class="tj360-tool-card" style="border-top: 4px solid #2563eb;">
                <div>
                    <div style="font-size: 32px; margin-bottom: 10px;">📄</div>
                    <h3 style="margin: 0 0 8px; font-size: 18px; font-weight: 700; color: #0f172a;">ATS Resume Builder</h3>
                    <p style="margin: 0; font-size: 14px; color: #64748b; line-height: 1.5;">Build a 100% ATS-passing single-column tech resume with live instant PDF export.</p>
                </div>
                <div style="margin-top: 18px; color: #2563eb; font-weight: 700; font-size: 14px;">Launch Free Builder &rarr;</div>
            </a>
            
            <a href="<?php echo home_url('/in-hand-salary-calculator/'); ?>" class="tj360-tool-card" style="border-top: 4px solid #16a34a;">
                <div>
                    <div style="font-size: 32px; margin-bottom: 10px;">💰</div>
                    <h3 style="margin: 0 0 8px; font-size: 18px; font-weight: 700; color: #0f172a;">In-Hand Salary Calculator</h3>
                    <p style="margin: 0; font-size: 14px; color: #64748b; line-height: 1.5;">Simulate exact take-home pay under FY 2026–27 New Tax Slabs (Sec 115BAC) with ₹75k deduction.</p>
                </div>
                <div style="margin-top: 18px; color: #16a34a; font-weight: 700; font-size: 14px;">Calculate Salary &rarr;</div>
            </a>

            <a href="<?php echo home_url('/tech-salary-calculator/'); ?>" class="tj360-tool-card" style="border-top: 4px solid #9333ea;">
                <div>
                    <div style="font-size: 32px; margin-bottom: 10px;">📈</div>
                    <h3 style="margin: 0 0 8px; font-size: 18px; font-weight: 700; color: #0f172a;">CTC Hike Calculator</h3>
                    <p style="margin: 0; font-size: 14px; color: #64748b; line-height: 1.5;">Calculate post-tax monthly bank cashflow increase for job switches and appraisal negotiations.</p>
                </div>
                <div style="margin-top: 18px; color: #9333ea; font-weight: 700; font-size: 14px;">Simulate Hike &rarr;</div>
            </a>
        </div>

        <!-- 3. FLAGSHIP RECRUITMENT MASTERCLASSES -->
        <div class="tj360-section-title">
            <span>🔥 Major MNC Off-Campus Recruitment Masterclasses</span>
            <a href="<?php echo home_url('/category/off-campus-drives-2026/'); ?>" style="font-size: 14px; color: #2563eb; text-decoration: none; font-weight: 600;">View All &rarr;</a>
        </div>
        <div class="tj360-tools-grid">
            <a href="<?php echo home_url('/tcs-nqt-2026-registration-open-syllabus-prep/'); ?>" class="tj360-tool-card">
                <div>
                    <span style="background: #e0f2fe; color: #0369a1; font-size: 11.5px; font-weight: 700; padding: 4px 10px; border-radius: 12px; display: inline-block; margin-bottom: 10px;">TATA CONSULTANCY SERVICES</span>
                    <h3 style="margin: 0 0 8px; font-size: 17px; font-weight: 700; color: #0f172a;">TCS NQT 2026: Ninja vs Digital vs Prime Syllabus &amp; Registration</h3>
                    <p style="margin: 0; font-size: 13.5px; color: #64748b; line-height: 1.5;">Complete iON test pattern, ₹3.36L–₹11.5L packages, and round-by-round interview questions.</p>
                </div>
                <div style="margin-top: 16px; color: #2563eb; font-weight: 700; font-size: 13.5px;">Read Full Guide &rarr;</div>
            </a>

            <a href="<?php echo home_url('/amazon-aws-india-off-campus-drive-2026-batch/'); ?>" class="tj360-tool-card">
                <div>
                    <span style="background: #fef3c7; color: #b45309; font-size: 11.5px; font-weight: 700; padding: 4px 10px; border-radius: 12px; display: inline-block; margin-bottom: 10px;">AMAZON AWS</span>
                    <h3 style="margin: 0 0 8px; font-size: 17px; font-weight: 700; color: #0f172a;">Amazon AWS India Drive: Cloud Support &amp; SDE Roles</h3>
                    <p style="margin: 0; font-size: 13.5px; color: #64748b; line-height: 1.5;">Base pay + RSUs + bonus breakdown, 16 Leadership Principles, and OA screening blueprint.</p>
                </div>
                <div style="margin-top: 16px; color: #2563eb; font-weight: 700; font-size: 13.5px;">Read Full Guide &rarr;</div>
            </a>

            <a href="<?php echo home_url('/google-india-off-campus-hiring-drive-2026-batch/'); ?>" class="tj360-tool-card">
                <div>
                    <span style="background: #fce7f3; color: #be185d; font-size: 11.5px; font-weight: 700; padding: 4px 10px; border-radius: 12px; display: inline-block; margin-bottom: 10px;">GOOGLE INDIA</span>
                    <h3 style="margin: 0 0 8px; font-size: 17px; font-weight: 700; color: #0f172a;">Google India Off-Campus Drive: L3 / L4 Software Engineering</h3>
                    <p style="margin: 0; font-size: 13.5px; color: #64748b; line-height: 1.5;">Google Online Challenge (GOC), DSA problem patterns, and Googliness evaluation.</p>
                </div>
                <div style="margin-top: 16px; color: #2563eb; font-weight: 700; font-size: 13.5px;">Read Full Guide &rarr;</div>
            </a>
        </div>

        <!-- 4. LATEST VERIFIED TECH JOBS FEED -->
        <div class="tj360-section-title">
            <span>⚡ Latest Verified Job Openings &amp; Drives</span>
            <a href="<?php echo home_url('/jobs/'); ?>" style="font-size: 14px; color: #2563eb; text-decoration: none; font-weight: 600;">Browse All Jobs &rarr;</a>
        </div>
        
        <?php
        $latest_jobs = get_posts([
            'post_type' => 'post',
            'posts_per_page' => 9,
            'post_status' => 'publish'
        ]);
        ?>
        <div class="tj360-jobs-grid">
            <?php foreach ($latest_jobs as $job): 
                $job_title = get_the_title($job->ID);
                $comp = get_post_meta($job->ID, '_company_name', true) ?: get_post_meta($job->ID, 'fsp_employer', true);
                if (!$comp && strpos($job_title, ' at ') !== false) {
                    $parts = explode(' at ', $job_title);
                    $comp = trim(end($parts));
                }
                if (!$comp) $comp = 'Top Tech Enterprise';
                
                $loc = get_post_meta($job->ID, '_job_location', true) ?: get_post_meta($job->ID, 'fsp_location', true);
                if (!$loc) $loc = 'India / Remote';
                
                $sal = get_post_meta($job->ID, 'fsp_salary', true) ?: '₹8L – ₹24L PA (Market Standard)';
            ?>
            <a href="<?php echo get_permalink($job->ID); ?>" class="tj360-job-card">
                <div>
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <span style="font-size: 12px; font-weight: 700; color: #2563eb; background: #eff6ff; padding: 3px 10px; border-radius: 10px;"><?php echo esc_html($comp); ?></span>
                        <span style="font-size: 12px; color: #16a34a; font-weight: 700;">🟢 Active</span>
                    </div>
                    <h3 style="margin: 0 0 10px; font-size: 16.5px; font-weight: 700; color: #0f172a; line-height: 1.4;"><?php echo esc_html($job_title); ?></h3>
                    <div style="font-size: 13px; color: #64748b; margin-bottom: 6px;">📍 <?php echo esc_html($loc); ?></div>
                    <div style="font-size: 13px; color: #16a34a; font-weight: 700;">💰 <?php echo esc_html($sal); ?></div>
                </div>
                <div style="margin-top: 16px; font-size: 13.5px; color: #2563eb; font-weight: 700;">Read Syllabus &amp; Apply &rarr;</div>
            </a>
            <?php endforeach; ?>
        </div>

        <!-- 5. FOOTER TRUST & NAVIGATION CLUSTERS -->
        <div style="background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 16px; padding: 32px; text-align: center; margin-top: 20px;">
            <h3 style="margin: 0 0 10px; font-size: 20px; font-weight: 800; color: #0f172a;">🛡️ 100% Free &amp; Verified Direct Applications</h3>
            <p style="margin: 0 0 20px; font-size: 14.5px; color: #64748b; max-width: 680px; margin-left: auto; margin-right: auto;">
                TechJobs360 never charges candidates. Every job links directly to official employer career gateways. Fact-checked by our engineering editorial team.
            </p>
            <div style="display: flex; justify-content: center; flex-wrap: wrap; gap: 12px;">
                <a href="<?php echo home_url('/about-us/'); ?>" style="color: #475569; font-size: 13px; text-decoration: none; font-weight: 600;">About Us</a>
                <span style="color: #cbd5e1;">•</span>
                <a href="<?php echo home_url('/editorial-policy/'); ?>" style="color: #475569; font-size: 13px; text-decoration: none; font-weight: 600;">Editorial Policy</a>
                <span style="color: #cbd5e1;">•</span>
                <a href="<?php echo home_url('/privacy-policy/'); ?>" style="color: #475569; font-size: 13px; text-decoration: none; font-weight: 600;">Privacy Policy</a>
                <span style="color: #cbd5e1;">•</span>
                <a href="<?php echo home_url('/contact-us/'); ?>" style="color: #475569; font-size: 13px; text-decoration: none; font-weight: 600;">Contact Us</a>
            </div>
        </div>

    </div>
    <?php
    return ob_get_clean();
}

// ============================================================
// 2. DISCOVER & GOOGLE QUALITY HEAD META & SCHEMA
// ============================================================
add_action('wp_head', 'tj360_google_quality_head', 1);
function tj360_google_quality_head(): void {
    echo '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">' . "\n";
    echo '<link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin>' . "\n";
    
    if (!is_singular(['post', 'job_listing'])) return;
    global $post;
    if (!$post) return;

    $title = get_the_title($post->ID);
    
    $comp = get_post_meta($post->ID, '_company_name', true) ?: get_post_meta($post->ID, 'fsp_employer', true);
    if (!$comp && strpos($title, ' at ') !== false) {
        $parts = explode(' at ', $title);
        $comp = trim(end($parts));
    }
    if (!$comp) $comp = 'TechJobs360 Verified Employer';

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

    echo "\n<!-- TechJobs360 Google Rich Results Schema -->\n";
    echo '<script type="application/ld+json">' . json_encode($job_schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE) . "</script>\n";
}

// ============================================================
// 3. E-E-A-T EDITORIAL BADGE & ZERO-CLS ADS
// ============================================================
add_filter('the_content', 'tj360_inject_eeat_and_ads', 25);
function tj360_inject_eeat_and_ads($content) {
    if (!is_singular(['post', 'job_listing']) || is_admin()) return $content;
    global $post;
    if (!$post) return $content;

    $pub_id = 'ca-pub-8459363476525914';

    $eeat_badge = '<div class="tj360-eeat-verification" style="background:#f8fafc;border:1px solid #e2e8f0;border-left:4px solid #16a34a;border-radius:0 12px 12px 0;padding:12px 18px;margin:0 0 24px 0;font-size:13.5px;color:#475569;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;">
        <div>
            <strong style="color:#0f172a;">🛡️ Editorial Standard:</strong> Verified &amp; Fact-Checked by <span style="color:#2563eb;font-weight:600;">TechJobs360 Engineering Board</span>
        </div>
        <div>
            <a href="' . home_url('/editorial-policy/') . '" style="color:#2563eb;text-decoration:none;font-weight:600;font-size:12.5px;">Editorial Guidelines &rarr;</a>
        </div>
    </div>';

    $ad_top = '<div class="tj360-ad-slot" style="margin:20px 0;text-align:center;min-height:100px;background:#fafafa;border-radius:10px;padding:10px;border:1px dashed #e2e8f0;">
        <span style="display:block;font-size:10px;letter-spacing:1px;color:#94a3b8;text-transform:uppercase;margin-bottom:6px;font-weight:700;">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

    $ad_bottom = '<div class="tj360-ad-slot" style="margin:28px 0;text-align:center;min-height:100px;background:#fafafa;border-radius:10px;padding:10px;border:1px dashed #e2e8f0;">
        <span style="display:block;font-size:10px;letter-spacing:1px;color:#94a3b8;text-transform:uppercase;margin-bottom:6px;font-weight:700;">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="' . $pub_id . '"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>';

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

res = requests.post(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    auth=auth,
    headers=headers,
    json={"code": php_code, "active": True}
)

print(f"Snippet 206 Deployment Status: {res.status_code}")
