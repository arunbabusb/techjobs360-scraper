<?php
/**
 * Performance module. The big wins on techjobs360.com are architectural (this
 * plugin renders sections server-side + cached instead of admin-ajax +
 * skeletons, and takeover mode removes two duplicate design systems), but the
 * classic WordPress trims below stack on top.
 *
 * NOTE for the site's optimizer stack (LiteSpeed + Perfmatters):
 *  - Exclude the `tj360p-board-pro` style handle from "Delay/Remove Unused CSS".
 *    The inline critical block keeps first paint correct either way, but the
 *    full sheet should not wait for user interaction.
 *  - The old `tj360-design` / `techjobs360-ui-kit` handles are dequeued by
 *    takeover mode; remove their Perfmatters exclusions if any existed.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'init', function () {
	if ( ! tj360p_on( 'enable_perf' ) ) {
		return;
	}

	// Emoji detection script + styles (two requests + inline JS on every page).
	remove_action( 'wp_head', 'print_emoji_detection_script', 7 );
	remove_action( 'wp_print_styles', 'print_emoji_styles' );
	remove_action( 'admin_print_scripts', 'print_emoji_detection_script' );
	remove_action( 'admin_print_styles', 'print_emoji_styles' );
	add_filter( 'emoji_svg_url', '__return_false' );

	// oEmbed discovery + wp-embed.js — a job board never embeds itself.
	remove_action( 'wp_head', 'wp_oembed_add_discovery_links' );
	remove_action( 'wp_head', 'wp_oembed_add_host_js' );

	// Misc head noise.
	remove_action( 'wp_head', 'rsd_link' );
	remove_action( 'wp_head', 'wlwmanifest_link' );
	remove_action( 'wp_head', 'wp_generator' );
	remove_action( 'wp_head', 'wp_shortlink_wp_head' );
} );

/**
 * WP Job Manager enqueues select2 + its frontend CSS/JS on EVERY page.
 * Keep them only where the [jobs] form can actually appear.
 */
add_action( 'wp_enqueue_scripts', function () {
	if ( ! tj360p_on( 'enable_perf' ) || is_admin() ) {
		return;
	}
	if ( is_singular( 'job_listing' ) || is_post_type_archive( 'job_listing' ) || is_tax( array( TJ360P_TAX_CATEGORY, TJ360P_TAX_TYPE, TJ360P_TAX_REGION ) ) ) {
		return;
	}
	$page = get_post();
	if ( $page && ( has_shortcode( (string) $page->post_content, 'jobs' ) || has_shortcode( (string) $page->post_content, 'submit_job_form' ) ) ) {
		return;
	}
	foreach ( array( 'select2', 'wp-job-manager-frontend' ) as $handle ) {
		wp_dequeue_style( $handle );
		wp_dequeue_script( $handle );
	}
}, 99 );

/**
 * The first job-card logos are above the fold on archive pages — exclude
 * them from native lazy-loading so LCP isn't waiting on a lazy image.
 */
add_filter( 'wp_omit_loading_attr_threshold', function () {
	return 3;
} );

/** Resource hints for the origins the pages actually use. */
add_filter( 'wp_resource_hints', function ( $urls, $relation_type ) {
	if ( ! tj360p_on( 'enable_perf' ) ) {
		return $urls;
	}
	if ( 'preconnect' === $relation_type ) {
		$urls[] = array( 'href' => 'https://fonts.gstatic.com', 'crossorigin' );
	}
	return $urls;
}, 10, 2 );

/**
 * Purge LiteSpeed's page cache for the front page + jobs archive whenever a
 * job is published, so the "Latest Jobs" section never shows stale content
 * even with aggressive page caching.
 *
 * Debounced: with jobs publishing roughly once a minute, purging on every
 * single one meant the archive page cache was almost never warm, forcing a
 * full uncached WP_Query render (over a job_listing table with 20k+ posts)
 * on nearly every visitor hit. A few minutes of staleness on "Latest Jobs"
 * is a fair trade for the archive actually staying cached.
 */
add_action( 'save_post_job_listing', function () {
	if ( ! has_action( 'litespeed_purge_url' ) ) {
		return;
	}
	$lock = 'tj360p_purge_lock';
	if ( get_transient( $lock ) ) {
		return;
	}
	set_transient( $lock, 1, 3 * MINUTE_IN_SECONDS );
	do_action( 'litespeed_purge_url', home_url( '/' ) );
	do_action( 'litespeed_purge_url', tj360p_jobs_page_url() );
} );
