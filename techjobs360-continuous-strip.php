<?php
/**
 * TJ360 Continuous CSS-Strip
 *
 * Some scraper is inserting job_listing posts via direct $wpdb->insert(),
 * bypassing all WP hooks (wp_insert_post_data, save_post, etc.). The CSS
 * stripper in tj360-scraper-trace.php cannot catch them.
 *
 * This mu-plugin schedules a per-minute cron that scans for jobs containing
 * <style id="tjobs360-styles"> or embedded JobPosting JSON-LD and strips
 * them via direct SQL UPDATE — so the polluted state survives at most
 * ~60 seconds.
 *
 * It ALSO hooks save_post_job_listing as a belt-and-suspenders cleanup
 * for the cases where the polluter does use wp_insert_post.
 */
if (!defined('ABSPATH')) exit;

const TJ360_STRIP_HOOK = 'tj360_continuous_strip';

// Schedule the cron on every load (cheap, idempotent)
add_action('init', function () {
    if (!wp_next_scheduled(TJ360_STRIP_HOOK)) {
        wp_schedule_event(time() + 30, 'every_minute', TJ360_STRIP_HOOK);
    }
});

// Register the "every minute" interval
add_filter('cron_schedules', function ($s) {
    if (!isset($s['every_minute'])) {
        $s['every_minute'] = ['interval' => 60, 'display' => 'Every minute'];
    }
    return $s;
});

function tj360_strip_polluted_jobs() {
    global $wpdb;
    // Catch THREE pollution patterns in one pass:
    //   (a) <style id="tjobs360-styles"> block (Azure polluter signature)
    //   (b) embedded JobPosting JSON-LD inside post_content
    //   (c) HTML-entity-encoded content where the post stores literal
    //       "&lt;div&gt;" instead of "<div>" (Greenhouse ATS pattern —
    //       posts render with raw HTML markup visible as text)
    $rows = $wpdb->get_results($wpdb->prepare(
        "SELECT ID, post_content FROM {$wpdb->posts}
         WHERE post_type='job_listing' AND post_status='publish'
           AND (
               post_content LIKE %s OR post_content LIKE %s
            OR post_content LIKE %s OR post_content LIKE %s
           )
         LIMIT 200",
        '%<style id="tjobs360-styles">%',
        '%<style id=\'tjobs360-styles\'>%',
        '&lt;div%',
        '%&lt;p%&gt;&lt;span%'
    ));
    if (!$rows) return;

    $cleaned = 0;
    $log = WP_CONTENT_DIR . '/tj360-continuous-strip.log';
    foreach ($rows as $r) {
        $orig = $r->post_content;
        // Strip the <style> block (both quote styles)
        $c = preg_replace('#<style\s+id=["\']tjobs360-styles["\'][^>]*>.*?</style>\s*#is', '', $orig);
        // Strip embedded JobPosting JSON-LD
        $c = preg_replace('#<script\s+type=["\']application/ld\+json["\']>\s*\{[^<]*"JobPosting"[^<]*</script>\s*#is', '', $c);
        // Decode HTML entities if the content is encoded as text (Greenhouse pattern)
        // Detect: content begins with "&lt;" or has "&lt;p&gt;&lt;" pattern
        if (strpos($c, '&lt;div') === 0
            || strpos($c, '&lt;p') === 0
            || (strpos($c, '&lt;p') !== false && strpos($c, '&gt;&lt;span') !== false)) {
            $decoded = html_entity_decode($c, ENT_QUOTES | ENT_HTML5, 'UTF-8');
            // Sometimes double-encoded — second pass
            if ($decoded !== $c && (strpos($decoded, '&lt;') !== false || strpos($decoded, '&amp;') !== false)) {
                $decoded = html_entity_decode($decoded, ENT_QUOTES | ENT_HTML5, 'UTF-8');
            }
            $c = $decoded;
        }
        $c = ltrim($c);
        if ($c !== $orig) {
            $wpdb->update($wpdb->posts, ['post_content' => $c], ['ID' => $r->ID], ['%s'], ['%d']);
            clean_post_cache($r->ID);
            $cleaned++;
        }
    }
    if ($cleaned > 0) {
        @file_put_contents(
            $log,
            gmdate('c') . " cleaned=$cleaned\n",
            FILE_APPEND
        );
        if (class_exists('\LiteSpeed\Purge')) {
            do_action('litespeed_purge_all');
        }
    }
}

add_action(TJ360_STRIP_HOOK, 'tj360_strip_polluted_jobs');

// Also wire to save_post for the cases that DO use wp_insert_post
add_action('save_post_job_listing', function ($post_id, $post, $update) {
    if (wp_is_post_revision($post_id) || wp_is_post_autosave($post_id)) return;
    $c = $post->post_content ?? '';
    if (strpos($c, 'tjobs360-styles') === false && strpos($c, 'application/ld+json') === false) return;
    $clean = preg_replace('#<style\s+id=["\']tjobs360-styles["\'][^>]*>.*?</style>\s*#is', '', $c);
    $clean = preg_replace('#<script\s+type=["\']application/ld\+json["\']>\s*\{[^<]*"JobPosting"[^<]*</script>\s*#is', '', $clean);
    $clean = ltrim($clean);
    if ($clean !== $c) {
        global $wpdb;
        // Use direct UPDATE so we don't re-trigger save_post
        $wpdb->update($wpdb->posts, ['post_content' => $clean], ['ID' => $post_id], ['%s'], ['%d']);
        clean_post_cache($post_id);
    }
}, 5, 3);
