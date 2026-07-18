<?php
/**
 * Plugin Name: TechJobs360 Job Retention
 * Description: Keeps the database lean on autopilot. 1) Jobs whose _job_expires date passed more than 14 days ago are moved to Trash (they are already noindexed and out of the sitemap by then; the grace window keeps the "expired" notice page up for stragglers arriving from old links). 2) Trashed job_listings older than 30 days are permanently deleted — WordPress core's own trash purge depends on wp-cron behaviour this host doesn't guarantee. Runs twice daily via WP-Cron in bounded batches (250 posts / 20 s per phase) so a backlog drains over days without ever starving PHP workers. Deleted URLs are handled by the SEO Enhancer's 410 + the Speed Fix's lightweight 410 page.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

define('TJ360_RETENTION_VERSION', '1.0.0');

// Tunables (filterable so they can be adjusted without redeploying).
function tj360_retention_opts(): array {
    return apply_filters('tj360_retention_opts', array(
        'expired_grace_days'   => 14,   // expired -> trash after this many days
        'trash_retention_days' => 30,   // trash -> permanent delete after this
        'batch'                => 250,  // max posts per phase per run
        'time_budget'          => 20,   // seconds per phase per run
    ));
}

// ── Scheduling ───────────────────────────────────────────────────────────────
// Twice daily is enough to drain a backlog (500/day) yet trivial in load.
// Re-arm on init in case the event was ever cleared (plugin toggles, cache
// plugins wiping the cron array, etc.) — this is what makes it lifetime-safe.

add_action('init', 'tj360_retention_schedule');
function tj360_retention_schedule(): void {
    if (!wp_next_scheduled('tj360_retention_run')) {
        wp_schedule_event(time() + 5 * MINUTE_IN_SECONDS, 'twicedaily', 'tj360_retention_run');
    }
}

add_action('tj360_retention_run', 'tj360_retention_do_run');
function tj360_retention_do_run(): void {
    $o = tj360_retention_opts();
    $trashed = tj360_retention_trash_expired((int) $o['expired_grace_days'], (int) $o['batch'], (int) $o['time_budget']);
    $deleted = tj360_retention_empty_trash((int) $o['trash_retention_days'], (int) $o['batch'], (int) $o['time_budget']);

    // Keep a small rolling log for observability from wp-admin / REST options.
    $log   = get_option('tj360_retention_log', array());
    $log[] = array(
        'when'    => gmdate('Y-m-d H:i:s'),
        'trashed' => $trashed,
        'deleted' => $deleted,
        'version' => TJ360_RETENTION_VERSION,
    );
    update_option('tj360_retention_log', array_slice($log, -14), false);

    if ($trashed > 0) {
        // Dead links may have just left "Latest Jobs" — refresh the cached
        // homepage/archive once per run (the Speed Fix also does this on the
        // first trash of the request; this covers cron contexts explicitly).
        do_action('litespeed_purge_url', home_url('/'));
        do_action('litespeed_purge_url', home_url('/jobs/'));
    }
}

// ── Phase A: expired-past-grace -> Trash ─────────────────────────────────────
// _job_expires is written by the scraper/backfills as Y-m-d, which compares
// correctly as a plain string. Only publish/expired statuses are eligible —
// drafts/pending are someone's work in progress, not ours to remove.

function tj360_retention_trash_expired(int $grace_days, int $batch, int $time_budget): int {
    $cutoff = gmdate('Y-m-d', time() - $grace_days * DAY_IN_SECONDS);
    $ids = get_posts(array(
        'post_type'      => 'job_listing',
        'post_status'    => array('publish', 'expired'),
        'posts_per_page' => $batch,
        'fields'         => 'ids',
        'no_found_rows'  => true,
        'orderby'        => 'ID',
        'order'          => 'ASC',
        'meta_query'     => array(array(
            'key'     => '_job_expires',
            'value'   => $cutoff,
            'compare' => '<',
            'type'    => 'CHAR', // Y-m-d sorts lexicographically; CHAR avoids MySQL date-cast surprises on malformed rows
        )),
    ));
    $count = 0;
    $stop  = microtime(true) + $time_budget;
    foreach ($ids as $id) {
        if (microtime(true) > $stop) break;
        // Belt and braces: never act on a malformed/empty expiry value.
        $expires = (string) get_post_meta($id, '_job_expires', true);
        if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $expires) || $expires >= $cutoff) continue;
        if (wp_trash_post($id)) $count++;
    }
    return $count;
}

// ── Phase B: old trash -> permanent delete ───────────────────────────────────
// Trashing stamps _wp_trash_meta_time; use it when present, fall back to
// post_modified_gmt (both mark when the post entered the trash).

function tj360_retention_empty_trash(int $retention_days, int $batch, int $time_budget): int {
    $cutoff_ts = time() - $retention_days * DAY_IN_SECONDS;
    $ids = get_posts(array(
        'post_type'      => 'job_listing',
        'post_status'    => 'trash',
        'posts_per_page' => $batch,
        'fields'         => 'ids',
        'no_found_rows'  => true,
        'orderby'        => 'modified',
        'order'          => 'ASC',
    ));
    $count = 0;
    $stop  = microtime(true) + $time_budget;
    foreach ($ids as $id) {
        if (microtime(true) > $stop) break;
        $trashed_at = (int) get_post_meta($id, '_wp_trash_meta_time', true);
        if (!$trashed_at) {
            $trashed_at = (int) get_post_timestamp($id, 'modified');
        }
        if (!$trashed_at || $trashed_at > $cutoff_ts) continue; // too recent (or unknown) — keep restorable
        if (wp_delete_post($id, true)) $count++;
    }
    return $count;
}
