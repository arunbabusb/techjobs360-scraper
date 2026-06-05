<?php
/**
 * Plugin Name: TJ360 Content Quality Gate (mu-plugin)
 * Description: Rejects junk job postings at the moment of insert. Catches
 *              the RemoteOK truncation pattern (ECSTATIC/ROjox marker
 *              watermark), LinkedIn-truncation stubs, and obvious
 *              non-tech roles.
 *
 *              Trashes (not deletes) so the admin can review what was
 *              filtered. View at WP Admin → Job Listings → Trash.
 *
 *              Acts BEFORE wp_insert_post_data runs (priority 1) so even
 *              if a downstream filter mangles the data, our reject still
 *              fires first.
 */
if (!defined('ABSPATH')) exit;

// Patterns that mark a job as a stub / truncated / wrong-domain post.
// Each pattern is a substring match (case-insensitive).
const TJ360_CQG_REJECT_PATTERNS = [
    'ECSTATIC',                                 // RemoteOK anti-spam watermark
    'ROjox',                                    // same — hashtag form
    '#ROjox',
    'See this and similar jobs on LinkedIn',    // LinkedIn truncation message
    'mention the word **',                      // RemoteOK-style anti-spam preamble
    'This is a beta feature to avoid spam',     // RemoteOK explanation text
];

// Minimum description length — anything shorter is a stub
const TJ360_CQG_MIN_CONTENT = 350;

// Title patterns that signal a non-tech role
const TJ360_CQG_REJECT_TITLE_PATTERNS = [
    'recepcionista',         // receptionist (PT)
    'camareira',             // maid
    'pasantia',              // internship (ES) — usually finance/HR
    'asset protection',      // retail security
    'house cleaner',
    'babysit',
    'delivery driver',
];

add_filter('wp_insert_post_data', function ($data, $postarr) {
    if (($data['post_type'] ?? '') !== 'job_listing') return $data;

    $title    = (string) ($data['post_title']   ?? '');
    $content  = (string) ($data['post_content'] ?? '');
    $reject_reason = null;

    // 1. RemoteOK / LinkedIn marker patterns
    foreach (TJ360_CQG_REJECT_PATTERNS as $needle) {
        if (stripos($content, $needle) !== false) {
            $reject_reason = "marker:$needle";
            break;
        }
    }

    // 2. Stub: very short content (after stripping HTML)
    if (!$reject_reason) {
        $plain = trim(wp_strip_all_tags($content));
        if (strlen($plain) < TJ360_CQG_MIN_CONTENT) {
            $reject_reason = 'too_short:' . strlen($plain);
        }
    }

    // 3. Non-tech title patterns
    if (!$reject_reason) {
        $title_lc = strtolower($title);
        foreach (TJ360_CQG_REJECT_TITLE_PATTERNS as $bad) {
            if (strpos($title_lc, $bad) !== false) {
                $reject_reason = "non_tech:$bad";
                break;
            }
        }
    }

    if (!$reject_reason) return $data;

    // Reject: force the post to land in trash so admin can review the
    // filtered output without it ever going public. Also log for the
    // daily quality report to count.
    $data['post_status'] = 'trash';

    @file_put_contents(
        WP_CONTENT_DIR . '/tj360-content-gate-rejects.log',
        gmdate('c') . ' ' . $reject_reason . ' "' . substr($title, 0, 80) . '"' . "\n",
        FILE_APPEND
    );

    return $data;
}, 1, 2);

// Belt-and-suspenders: a save_post action that catches anything that
// somehow slipped past wp_insert_post_data (e.g. direct $wpdb->insert
// followed by wp_update_post). Trashes after the fact.
add_action('save_post_job_listing', function ($post_id, $post, $update) {
    if (wp_is_post_revision($post_id) || wp_is_post_autosave($post_id)) return;
    if (($post->post_status ?? '') !== 'publish') return;

    $content = (string) ($post->post_content ?? '');
    foreach (TJ360_CQG_REJECT_PATTERNS as $needle) {
        if (stripos($content, $needle) !== false) {
            // Move to trash via direct SQL so this hook doesn't re-trigger
            global $wpdb;
            $wpdb->update($wpdb->posts, ['post_status' => 'trash'], ['ID' => $post_id], ['%s'], ['%d']);
            clean_post_cache($post_id);
            @file_put_contents(
                WP_CONTENT_DIR . '/tj360-content-gate-rejects.log',
                gmdate('c') . ' POST_SAVE marker:' . $needle . ' ID=' . $post_id . "\n",
                FILE_APPEND
            );
            return;
        }
    }
}, 5, 3);
