<?php
/**
 * TJ360 Job Intelligence Pro — Admin Stats Helper
 */

if (!defined('ABSPATH')) exit;

class TJ360_Admin_Stats {

    public function get_total_jobs() {
        $counts = wp_count_posts('job_listing');
        return (int) $counts->publish + (int) $counts->pending;
    }

    public function get_total_processed() {
        global $wpdb;
        return (int) $wpdb->get_var($wpdb->prepare(
            "SELECT COUNT(*) FROM {$wpdb->postmeta} m
             INNER JOIN {$wpdb->posts} p ON p.ID = m.post_id
             WHERE m.meta_key = '_tj360_processed' AND m.meta_value = %s
               AND p.post_type = 'job_listing' AND p.post_status IN ('publish','pending')",
            TJ360_JIP_ENGINE_VERSION
        ));
    }

    public function get_pending_count() {
        global $wpdb;
        return (int) $wpdb->get_var($wpdb->prepare(
            "SELECT COUNT(*) FROM {$wpdb->posts} p
             LEFT JOIN {$wpdb->postmeta} m ON m.post_id = p.ID AND m.meta_key = '_tj360_processed'
             WHERE p.post_type = 'job_listing' AND p.post_status IN ('publish','pending')
               AND (m.meta_value IS NULL OR m.meta_value != %s)",
            TJ360_JIP_ENGINE_VERSION
        ));
    }

    /** Published jobs carrying no job_listing_category term at all. */
    public function get_uncategorized_count() {
        global $wpdb;
        return (int) $wpdb->get_var(
            "SELECT COUNT(*) FROM {$wpdb->posts} p
             WHERE p.post_type = 'job_listing' AND p.post_status = 'publish'
               AND NOT EXISTS (
                   SELECT 1 FROM {$wpdb->term_relationships} tr
                   INNER JOIN {$wpdb->term_taxonomy} tt ON tt.term_taxonomy_id = tr.term_taxonomy_id
                   WHERE tr.object_id = p.ID AND tt.taxonomy = 'job_listing_category'
               )"
        );
    }

    public function get_avg_confidence() {
        global $wpdb;
        $avg = $wpdb->get_var(
            "SELECT AVG(CAST(meta_value AS DECIMAL(5,1))) FROM {$wpdb->postmeta}
             WHERE meta_key = '_tj360_confidence' AND meta_value != ''"
        );
        return $avg ? round((float) $avg) : 0;
    }

    public function get_low_confidence_count($threshold = 40) {
        global $wpdb;
        return (int) $wpdb->get_var($wpdb->prepare(
            "SELECT COUNT(*) FROM {$wpdb->postmeta}
             WHERE meta_key = '_tj360_confidence'
               AND CAST(meta_value AS DECIMAL(5,1)) < %d",
            $threshold
        ));
    }

    public function get_duplicates_count() {
        global $wpdb;
        return (int) $wpdb->get_var(
            "SELECT COUNT(*) FROM {$wpdb->postmeta} WHERE meta_key = '_tj360_duplicate_of'"
        );
    }

    public function get_recent_processed($limit = 10) {
        return get_posts(array(
            'post_type'      => 'job_listing',
            'post_status'    => array('publish', 'pending'),
            'posts_per_page' => $limit,
            'orderby'        => 'meta_value',
            'meta_key'       => '_tj360_processed_at',
            'order'          => 'DESC',
        ));
    }
}
