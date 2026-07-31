<?php
/**
 * Plugin Name: TechJobs360 IndexNow
 * Description: Serves the IndexNow key file at /{key}.txt for Bing/Yandex/Seznam verification. Auto-submits newly published job URLs to api.indexnow.org on publish for instant crawling across all IndexNow member search engines. No API credentials needed — the shared key is self-contained.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// Public IndexNow key — must match the content served at /{key}.txt below.
define('TJ360_INDEXNOW_KEY', '7f3a2b8c4d9e1f5a0b6c3d8e2f4a7b1c');

// ── Serve the IndexNow key verification file ──────────────────────────────────
// IndexNow requires: GET /{key}.txt  →  plain-text response = the key itself.
// WordPress would normally 404 this path; intercept it early.

add_action('template_redirect', 'tj360_serve_indexnow_key', 1);
function tj360_serve_indexnow_key(): void {
    if (is_admin() || (defined('DOING_AJAX') && DOING_AJAX)) return;
    $path = (string) parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH);
    if ($path !== '/' . TJ360_INDEXNOW_KEY . '.txt') return;

    status_header(200);
    header('Content-Type: text/plain; charset=utf-8');
    header('Cache-Control: public, max-age=86400');
    echo TJ360_INDEXNOW_KEY;
    exit;
}

// ── Submit to IndexNow on job publish ────────────────────────────────────────
// Fires non-blocking (fire-and-forget) so it doesn't slow down the publish
// request. Works for new jobs (status_to=publish) and re-publishes.

add_action('transition_post_status', 'tj360_indexnow_on_publish', 20, 3);
function tj360_indexnow_on_publish(string $new_status, string $old_status, WP_Post $post): void {
    if ($new_status !== 'publish') return;
    if ($post->post_type !== 'job_listing') return;

    $url = get_permalink($post);
    if (!$url || !filter_var($url, FILTER_VALIDATE_URL)) return;

    $host        = (string) parse_url(home_url(), PHP_URL_HOST);
    $key_location = home_url('/' . TJ360_INDEXNOW_KEY . '.txt');

    wp_remote_post('https://api.indexnow.org/IndexNow', [
        'body'     => wp_json_encode([
            'host'        => $host,
            'key'         => TJ360_INDEXNOW_KEY,
            'keyLocation' => $key_location,
            'urlList'     => [$url],
        ]),
        'headers'  => ['Content-Type' => 'application/json; charset=utf-8'],
        'timeout'  => 5,
        'blocking' => false, // fire-and-forget; don't block the publish request
    ]);
}
