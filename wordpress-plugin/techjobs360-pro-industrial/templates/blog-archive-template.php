<?php
/**
 * TechJobs360 Blog Archive Template
 * Used for /blog/ index page to display all published blog articles
 * with filtering, search, and category browsing.
 */
if (!defined('ABSPATH')) exit;
?>
<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0">
    <title>Tech Career Blog - TechJobs360</title>
    <meta name="description" content="Discover expert guides on ATS resumes, salary benchmarks, interview prep, and tech hiring trends. Updated weekly with in-depth tech career advice.">
    <link rel="canonical" href="<?php echo esc_url(home_url('/blog/')); ?>">

    <!-- Open Graph -->
    <meta property="og:type" content="website">
    <meta property="og:title" content="Tech Career Blog - TechJobs360">
    <meta property="og:description" content="Expert guides on ATS resumes, salary benchmarks, interview prep, and tech hiring trends.">
    <meta property="og:url" content="<?php echo esc_url(home_url('/blog/')); ?>">

    <!-- Schema.org Blog -->
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "Blog",
      "name": "TechJobs360 Tech Career Blog",
      "description": "Expert guides on ATS resumes, salary benchmarks, and tech hiring",
      "url": "<?php echo esc_url(home_url('/blog/')); ?>",
      "publisher": {
        "@type": "Organization",
        "name": "TechJobs360",
        "url": "<?php echo esc_url(home_url()); ?>"
      }
    }
    </script>

    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        :root {
            --primary: #4F46E5;
            --primary-light: #EEF2FF;
            --text-dark: #1F2937;
            --text-muted: #6B7280;
            --border: #E5E7EB;
            --bg-light: #F9FAFB;
            --radius-md: 8px;
            --radius-lg: 12px;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            color: var(--text-dark);
            background: #ffffff;
            line-height: 1.6;
        }

        .blog-container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 20px;
        }

        .blog-hero {
            background: linear-gradient(135deg, var(--primary), #667eea);
            color: white;
            padding: 60px 20px;
            text-align: center;
            margin-bottom: 50px;
        }

        .blog-hero h1 {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 12px;
        }

        .blog-hero p {
            font-size: 1.1rem;
            opacity: 0.95;
            max-width: 600px;
            margin: 0 auto;
        }

        .blog-search {
            max-width: 400px;
            margin: 30px auto 0;
        }

        .blog-search input {
            width: 100%;
            padding: 12px 16px;
            border: none;
            border-radius: var(--radius-md);
            font-size: 1rem;
        }

        .blog-main {
            display: grid;
            grid-template-columns: 1fr 280px;
            gap: 40px;
            margin-bottom: 60px;
        }

        .blog-posts {
            display: grid;
            gap: 24px;
        }

        .blog-card {
            border: 1px solid var(--border);
            border-radius: var(--radius-lg);
            overflow: hidden;
            transition: box-shadow 0.3s, transform 0.3s;
            background: white;
        }

        .blog-card:hover {
            box-shadow: 0 12px 24px rgba(0, 0, 0, 0.08);
            transform: translateY(-2px);
        }

        .blog-card-header {
            background: var(--primary-light);
            padding: 20px;
            border-bottom: 1px solid var(--border);
        }

        .blog-card h3 {
            font-size: 1.4rem;
            font-weight: 600;
            margin-bottom: 8px;
            color: var(--text-dark);
        }

        .blog-card-meta {
            display: flex;
            gap: 16px;
            font-size: 0.9rem;
            color: var(--text-muted);
            margin-bottom: 12px;
        }

        .blog-card-excerpt {
            padding: 20px;
            color: var(--text-muted);
            line-height: 1.7;
        }

        .blog-card-footer {
            padding: 16px 20px;
            background: var(--bg-light);
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-top: 1px solid var(--border);
        }

        .blog-card-categories {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }

        .category-tag {
            display: inline-block;
            background: var(--primary);
            color: white;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 600;
        }

        .read-more {
            color: var(--primary);
            text-decoration: none;
            font-weight: 600;
            display: inline-flex;
            align-items: center;
            gap: 6px;
        }

        .read-more:hover {
            text-decoration: underline;
        }

        .blog-sidebar {
            background: var(--bg-light);
            padding: 24px;
            border-radius: var(--radius-lg);
            height: fit-content;
            position: sticky;
            top: 20px;
        }

        .sidebar-title {
            font-size: 1.1rem;
            font-weight: 700;
            margin-bottom: 16px;
            color: var(--text-dark);
        }

        .sidebar-section {
            margin-bottom: 24px;
        }

        .sidebar-section:last-child {
            margin-bottom: 0;
        }

        .category-list {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }

        .category-link {
            padding: 8px 12px;
            border-radius: var(--radius-md);
            text-decoration: none;
            color: var(--primary);
            background: white;
            border: 1px solid var(--border);
            transition: background 0.2s;
        }

        .category-link:hover {
            background: white;
            border-color: var(--primary);
        }

        .category-link.active {
            background: var(--primary);
            color: white;
            border-color: var(--primary);
        }

        .no-posts {
            text-align: center;
            padding: 60px 20px;
            color: var(--text-muted);
        }

        .no-posts h3 {
            font-size: 1.5rem;
            margin-bottom: 12px;
            color: var(--text-dark);
        }

        .pagination {
            display: flex;
            justify-content: center;
            gap: 8px;
            margin: 40px 0;
        }

        .pagination a, .pagination span {
            padding: 8px 12px;
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            text-decoration: none;
            color: var(--primary);
        }

        .pagination .current {
            background: var(--primary);
            color: white;
            border-color: var(--primary);
        }

        @media (max-width: 768px) {
            .blog-hero h1 {
                font-size: 1.8rem;
            }

            .blog-main {
                grid-template-columns: 1fr;
            }

            .blog-sidebar {
                position: static;
            }
        }
    </style>
</head>
<body>
    <div class="blog-hero">
        <h1>Tech Career Blog</h1>
        <p>Expert guides on ATS resumes, salary benchmarks, interview prep, and tech hiring trends</p>
        <div class="blog-search">
            <input type="text" id="blog-search" placeholder="Search articles..." aria-label="Search blog articles">
        </div>
    </div>

    <div class="blog-container">
        <div class="blog-main">
            <div class="blog-posts" id="blog-posts-container">
                <?php
                $paged = max(1, get_query_var('paged'));
                $args = [
                    'post_type'      => 'post',
                    'posts_per_page' => 12,
                    'paged'          => $paged,
                    'post_status'    => 'publish',
                    'orderby'        => 'date',
                    'order'          => 'DESC',
                ];

                $query = new WP_Query($args);

                if ($query->have_posts()) {
                    while ($query->have_posts()) {
                        $query->the_post();
                        $categories = wp_get_post_categories(get_the_ID(), ['fields' => 'all']);
                        $cat_tags = array_map(function($cat) {
                            return sprintf('<span class="category-tag">%s</span>', esc_html($cat->name));
                        }, $categories);
                        ?>
                        <article class="blog-card">
                            <div class="blog-card-header">
                                <div class="blog-card-meta">
                                    <time><?php echo get_the_date('F j, Y'); ?></time>
                                    <span><?php
                                        $word_count = str_word_count(wp_strip_all_tags(get_the_content()));
                                        $read_time = max(1, ceil($word_count / 200));
                                        echo $read_time;
                                    ?> min read</span>
                                </div>
                                <h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3>
                                <p style="margin: 0; color: var(--text-muted); font-size: 0.95rem;">
                                    <?php echo wp_strip_all_tags(get_the_excerpt() ?: wp_trim_words(get_the_content(), 20)); ?>
                                </p>
                            </div>
                            <div class="blog-card-footer">
                                <div class="blog-card-categories">
                                    <?php echo implode(' ', $cat_tags); ?>
                                </div>
                                <a href="<?php the_permalink(); ?>" class="read-more">Read More →</a>
                            </div>
                        </article>
                        <?php
                    }
                    wp_reset_postdata();

                    if ($query->max_num_pages > 1) {
                        echo '<div class="pagination">';
                        echo paginate_links([
                            'total'   => $query->max_num_pages,
                            'current' => $paged,
                            'type'    => 'list',
                        ]);
                        echo '</div>';
                    }
                } else {
                    echo '<div class="no-posts"><h3>No articles found</h3><p>Try adjusting your search or filter.</p></div>';
                }
                ?>
            </div>

            <aside class="blog-sidebar">
                <div class="sidebar-section">
                    <h4 class="sidebar-title">Categories</h4>
                    <div class="category-list">
                        <?php
                        $categories = get_categories(['hide_empty' => true]);
                        foreach ($categories as $cat) {
                            printf(
                                '<a href="%s" class="category-link">%s <span style="font-size: 0.85rem; opacity: 0.7;">(%d)</span></a>',
                                esc_url(get_category_link($cat->term_id)),
                                esc_html($cat->name),
                                $cat->count
                            );
                        }
                        ?>
                    </div>
                </div>

                <div class="sidebar-section">
                    <?php
                    $sidebar_ad = tj_get_sidebar_ad();
                    if (!empty($sidebar_ad)) {
                        echo $sidebar_ad;
                    }
                    ?>
                </div>

                <div class="sidebar-section">
                    <h4 class="sidebar-title">Recent Posts</h4>
                    <div class="category-list">
                        <?php
                        $recent = wp_get_recent_posts(['numberposts' => 5, 'post_status' => 'publish']);
                        foreach ($recent as $post) {
                            printf(
                                '<a href="%s" class="category-link" style="font-size: 0.9rem;">%s</a>',
                                get_permalink($post['ID']),
                                esc_html($post['post_title'])
                            );
                        }
                        ?>
                    </div>
                </div>
            </aside>
        </div>
    </div>

    <script>
        function reading_time(content) {
            const words = content.trim().split(/\s+/).length;
            return Math.max(1, Math.ceil(words / 200));
        }

        document.getElementById('blog-search').addEventListener('input', function(e) {
            const query = e.target.value.toLowerCase();
            document.querySelectorAll('.blog-card').forEach(card => {
                const text = card.textContent.toLowerCase();
                card.style.display = text.includes(query) ? '' : 'none';
            });
        });
    </script>
</body>
</html>
