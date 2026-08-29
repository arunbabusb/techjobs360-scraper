<?php
/**
 * TechJobs360 Blog-to-Job Linking System
 * Creates bidirectional links between blog articles and relevant job listings
 * to drive conversion from content to job applications.
 */

if (!defined('ABSPATH')) exit;

class TJ_Blog_Job_Linking {

    // True while a related-content section is being built. Both renderers run inside
    // `the_content`, and building one runs a secondary WP_Query whose posts can
    // themselves apply `the_content` — without this guard that recurses until the
    // request dies (a 500 after the PHP time limit, which is what job pages hit).
    private static $rendering = false;

    /**
     * Excerpt for a post in a secondary loop, without ever applying `the_content`.
     * get_the_excerpt() falls through to wp_trim_excerpt(), which does apply it —
     * that is the recursion this whole class has to avoid.
     */
    private static function safe_excerpt($post, $words = 20) {
        $text = $post->post_excerpt !== '' ? $post->post_excerpt : $post->post_content;
        return wp_trim_words(wp_strip_all_tags(strip_shortcodes($text)), $words);
    }

    /**
     * Get jobs related to a blog post
     */
    public static function get_related_jobs($post_id, $limit = 5) {
        $post = get_post($post_id);
        if (!$post) return [];

        // Extract keywords from post title and content
        $keywords = self::extract_keywords($post->post_title . ' ' . $post->post_content);

        // Get jobs matching these keywords
        $args = [
            'post_type'      => ['post', 'job_listing'],
            'posts_per_page' => $limit,
            'post_status'    => 'publish',
            's'              => implode(' ', array_slice($keywords, 0, 2)),
            'tax_query'      => [
                [
                    'taxonomy' => 'category',
                    'field'    => 'slug',
                    'terms'    => ['software-engineering', 'backend-developer', 'cloud-devops', 'data-science-ai'],
                    'operator' => 'IN'
                ]
            ]
        ];

        $query = new WP_Query($args);
        $jobs = [];

        if ($query->have_posts()) {
            while ($query->have_posts()) {
                $query->the_post();
                $job_id = get_the_ID();

                // Extract job details from the raw stored content. get_the_content()
                // is safe here, but read the post object directly so nothing in this
                // loop can reach a filter that re-enters the renderer.
                $job_post = get_post($job_id);
                $content = $job_post ? $job_post->post_content : '';
                $company = self::extract_field($content, ['Employer / Company:', 'Hiring Enterprise:', 'Company:']);
                $location = self::extract_field($content, ['Work Location:', 'Location:', 'Primary Location:']);
                $salary = self::extract_field($content, ['Annual CTC Package:', 'Salary:', 'Compensation Range:']);

                $jobs[] = [
                    'id'       => $job_id,
                    'title'    => get_the_title(),
                    'url'      => get_permalink(),
                    'company'  => $company ?: 'Verified Tech Partner',
                    'location' => $location ?: 'India',
                    'salary'   => $salary ?: 'Competitive',
                    'excerpt'  => $job_post ? self::safe_excerpt($job_post, 20) : '',
                ];
            }
            wp_reset_postdata();
        }

        return $jobs;
    }

    /**
     * Get blog posts related to a job
     * Returns blog articles that discuss this type of role/skill
     */
    public static function get_related_blog_posts($job_id, $limit = 3) {
        $post = get_post($job_id);
        if (!$post) return [];

        // Map job categories to blog categories for matching
        $category_mapping = [
            'software-engineering' => ['ats-optimization', 'coding-interview', 'resume'],
            'backend-developer'    => ['backend-guide', 'api-design', 'databases'],
            'cloud-devops'         => ['devops-guide', 'cloud-platforms', 'aws'],
            'data-science-ai'      => ['data-science', 'machine-learning', 'ai'],
            'qa-automation-testing' => ['testing-guide', 'automation', 'qa'],
        ];

        // Get job category
        $job_categories = wp_get_post_categories($job_id, ['fields' => 'slugs']);

        // Match to blog categories
        $blog_categories = [];
        foreach ($job_categories as $cat_slug) {
            if (isset($category_mapping[$cat_slug])) {
                $blog_categories = array_merge($blog_categories, $category_mapping[$cat_slug]);
            }
        }

        // Query blog posts
        $args = [
            'post_type'      => 'post',
            'posts_per_page' => $limit,
            'post_status'    => 'publish',
            'orderby'        => 'date',
            'order'          => 'DESC',
            'tax_query'      => [
                [
                    'taxonomy' => 'category',
                    'field'    => 'slug',
                    'terms'    => $blog_categories,
                    'operator' => 'IN'
                ]
            ]
        ];

        $query = new WP_Query($args);
        $posts = [];

        if ($query->have_posts()) {
            while ($query->have_posts()) {
                $query->the_post();
                $blog_post = get_post(get_the_ID());
                $posts[] = [
                    'id'       => get_the_ID(),
                    'title'    => get_the_title(),
                    'url'      => get_permalink(),
                    'excerpt'  => $blog_post ? self::safe_excerpt($blog_post, 20) : '',
                    'date'     => get_the_date('F j, Y'),
                ];
            }
            wp_reset_postdata();
        }

        return $posts;
    }

    /**
     * Extract keywords from text
     */
    private static function extract_keywords($text) {
        // Remove HTML
        $text = wp_strip_all_tags($text);

        // Stopwords to ignore
        $stopwords = ['the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'is', 'are', 'was', 'were'];

        // Extract words
        preg_match_all('/\b[a-z]{4,}\b/i', $text, $matches);
        $words = array_map('strtolower', $matches[0]);
        $words = array_filter($words, fn($w) => !in_array($w, $stopwords));

        // Return top words
        $word_freq = array_count_values($words);
        arsort($word_freq);
        return array_keys(array_slice($word_freq, 0, 5));
    }

    /**
     * Extract field from job content
     */
    private static function extract_field($content, $labels) {
        foreach ($labels as $label) {
            if (preg_match('/' . preg_quote($label, '/') . '.*?<strong[^>]*>(.*?)<\/strong>/s', $content, $m)) {
                return trim(wp_strip_all_tags(html_entity_decode($m[1])));
            }
        }
        return '';
    }

    /**
     * Render related jobs section for blog posts
     */
    public static function render_related_jobs($post_id, $limit = 5) {
        if (self::$rendering) return '';
        self::$rendering = true;
        $jobs = self::get_related_jobs($post_id, $limit);
        self::$rendering = false;

        if (empty($jobs)) return '';

        $html = '<section class="tj-blog-related-jobs" style="margin: 40px 0; padding: 30px; background: #f0fdf4; border-left: 4px solid #16a34a; border-radius: 8px;">';
        $html .= '<h3 style="margin: 0 0 20px 0; font-size: 1.4rem; color: #14532d; font-weight: 700;">💼 Related Tech Jobs</h3>';
        $html .= '<p style="margin: 0 0 20px 0; color: #166534;">These roles match the skills discussed in this article:</p>';
        $html .= '<div style="display: grid; gap: 16px;">';

        foreach ($jobs as $job) {
            $html .= sprintf(
                '<div style="background: white; padding: 16px; border-radius: 6px; border: 1px solid #d1fae5; display: flex; justify-content: space-between; align-items: start; gap: 16px;">
                    <div style="flex: 1;">
                        <h4 style="margin: 0 0 6px 0; font-size: 1.05rem; color: %s;"><a href="%s" style="text-decoration: none; color: inherit;">%s</a></h4>
                        <p style="margin: 0 0 8px 0; color: #6b7280; font-size: 0.9rem;"><strong>%s</strong> • %s</p>
                        <p style="margin: 0; color: #4b5563; font-size: 0.9rem;">%s</p>
                    </div>
                    <a href="%s" style="background: #16a34a; color: white; padding: 10px 16px; border-radius: 6px; text-decoration: none; font-weight: 600; font-size: 0.9rem; white-space: nowrap; display: inline-block; margin-top: 4px;">Apply Now →</a>
                </div>',
                '#14532d',
                esc_url($job['url']),
                esc_html($job['title']),
                esc_html($job['company']),
                esc_html($job['location']),
                esc_html($job['excerpt']),
                esc_url($job['url'])
            );
        }

        $html .= '</div>';
        $html .= '<p style="margin: 20px 0 0 0; font-size: 0.85rem; color: #166534;"><a href="' . esc_url(home_url('/')) . '" style="color: #16a34a; text-decoration: none; font-weight: 600;">View All Jobs →</a></p>';
        $html .= '</section>';

        return $html;
    }

    /**
     * Render related blog posts for job listings
     */
    public static function render_related_blog_posts($job_id, $limit = 3) {
        if (self::$rendering) return '';
        self::$rendering = true;
        $posts = self::get_related_blog_posts($job_id, $limit);
        self::$rendering = false;

        if (empty($posts)) return '';

        $html = '<section class="tj-job-related-blogs" style="margin: 40px 0; padding: 30px; background: #eff6ff; border-left: 4px solid #2563eb; border-radius: 8px;">';
        $html .= '<h3 style="margin: 0 0 20px 0; font-size: 1.4rem; color: #1e40af; font-weight: 700;">📚 Learn About This Role</h3>';
        $html .= '<p style="margin: 0 0 20px 0; color: #1e3a8a;">Read expert guides on preparing for this type of position:</p>';
        $html .= '<div style="display: grid; gap: 12px;">';

        foreach ($posts as $post) {
            $html .= sprintf(
                '<div style="background: white; padding: 14px; border-radius: 6px; border-left: 3px solid #2563eb; display: flex; justify-content: space-between; align-items: start; gap: 12px;">
                    <div style="flex: 1;">
                        <a href="%s" style="text-decoration: none; color: #1e40af; font-weight: 600; font-size: 0.95rem;">%s</a>
                        <p style="margin: 4px 0 0 0; color: #6b7280; font-size: 0.8rem;">%s</p>
                    </div>
                    <a href="%s" style="color: #2563eb; font-size: 0.85rem; text-decoration: none; font-weight: 600; white-space: nowrap;">Read →</a>
                </div>',
                esc_url($post['url']),
                esc_html($post['title']),
                esc_html($post['date']),
                esc_url($post['url'])
            );
        }

        $html .= '</div>';
        $html .= '<p style="margin: 20px 0 0 0; font-size: 0.85rem;"><a href="' . esc_url(home_url('/blog/')) . '" style="color: #2563eb; text-decoration: none; font-weight: 600;">Browse All Articles →</a></p>';
        $html .= '</section>';

        return $html;
    }
}

// Hook into blog post content to add related jobs
add_filter('the_content', function($content) {
    if (!is_singular('post') || !is_main_query() || is_admin()) {
        return $content;
    }

    // A scraped job listing is also a 'post' with categories, and it gets the blog
    // section from the filter below instead — never the job section.
    if (function_exists('tj_pro_is_job_single') && tj_pro_is_job_single()) {
        return $content;
    }

    // Check if this is a tech career blog post (has category)
    $post_id = get_the_ID();
    $categories = wp_get_post_categories($post_id);
    if (!$categories) {
        return $content;
    }

    // Add related jobs section at end of post
    return $content . TJ_Blog_Job_Linking::render_related_jobs($post_id, 5);
}, 20);

// Hook into job single pages to show related blog content
add_filter('the_content', function($content) {
    // Only on job single pages
    if (!function_exists('tj_pro_is_job_single') || !tj_pro_is_job_single() || !is_main_query() || is_admin()) {
        return $content;
    }

    // Add related blog posts section after job content
    return $content . TJ_Blog_Job_Linking::render_related_blog_posts(get_the_ID(), 3);
}, 20);
