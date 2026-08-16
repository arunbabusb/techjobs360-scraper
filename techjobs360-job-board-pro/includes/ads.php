<?php
/**
 * AdSense placement module.
 *
 * Fixes two revenue problems that survived the earlier ad work
 * (techjobs360-ad-revenue-fix.php un-delayed and un-clipped the ads, but did
 * not address either of these):
 *
 *  1. The AdSense loader was injected by an Ad Inserter footer block, landing
 *     ~84-88% of the way through the document — roughly 80KB *after* </head>.
 *     Auto ads need the loader in <head>; served from the footer, Google is
 *     asked to place ads only once the page has essentially finished
 *     rendering, which suppresses above-the-fold placements and delays every
 *     ad request. This module prints the loader at wp_head priority 1.
 *
 *  2. The site carried zero manual ad units — not one <ins class="adsbygoogle">
 *     on the homepage or on a job page — so every impression depended on what
 *     Auto ads chose to inject. A job board's highest-value inventory (between
 *     listing cards, and inside a long job description) is exactly what Auto
 *     ads is worst at finding, because it cannot see where a listing ends.
 *     This module renders explicit in-feed, in-content and sidebar units.
 *
 * Every unit is opt-in: a placement renders only once its AdSense slot ID is
 * filled in under Job Listings → Job Board Pro. With no slot configured the
 * markup is omitted entirely rather than emitting an empty <ins> that would
 * reserve space and never fill.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/** Placement key => option name holding that placement's AdSense slot ID. */
function tj360p_ads_placements() {
	return array(
		'infeed'    => 'ads_slot_infeed',
		'incontent' => 'ads_slot_incontent',
		'sidebar'   => 'ads_slot_sidebar',
	);
}

/**
 * Is Site Kit active? Site Kit's AdSense module prints its own loader in
 * <head>, so the two can collide. This only detects that the plugin is
 * installed and running — it cannot tell whether its AdSense module is
 * switched on — so it drives a warning, never an automatic decision. The
 * 'ads_loader' setting is what actually decides.
 */
function tj360p_ads_sitekit_active() {
	return defined( 'GOOGLESITEKIT_VERSION' ) || class_exists( '\\Google\\Site_Kit\\Plugin' );
}

add_action( 'init', function () {
	if ( ! tj360p_on( 'enable_ads' ) ) {
		return;
	}
	// Priority 1: the loader must be the first thing Google sees in <head>.
	// Separately switchable from the ad units below: when Site Kit (or any
	// other plugin) already prints the loader, this one must be turned off so
	// adsbygoogle.js is not fetched twice — while the units keep rendering.
	add_action( 'wp_head', 'tj360p_ads_loader', 1 );

	// In-content unit sits after the description but before the related-jobs
	// block (tj360p_single_footer_blocks runs on the same hook at 20).
	add_action( 'single_job_listing_end', 'tj360p_ads_single_incontent', 10 );

	add_shortcode( 'tj360_ad', 'tj360p_sc_ad' );
} );

/**
 * Validated publisher ID, or '' when it is unset/malformed. Everything else in
 * this file no-ops on an empty client, so a bad value degrades to "no ads"
 * rather than to broken markup.
 */
function tj360p_ads_client() {
	$client = trim( (string) tj360p_opt( 'ads_client' ) );
	return preg_match( '/^ca-pub-[0-9]{10,20}$/', $client ) ? $client : '';
}

/**
 * The adsbygoogle.js loader, in <head>. See the file header for why position
 * matters. Guarded against double-printing within a request; the *other*
 * duplicate risk — the legacy Ad Inserter footer block — cannot be switched
 * off from here and is flagged by the admin notice below.
 */
function tj360p_ads_loader() {
	static $printed = false;
	if ( $printed || ! tj360p_on( 'ads_loader' ) ) {
		return;
	}
	$client = tj360p_ads_client();
	if ( ! $client ) {
		return;
	}
	$printed = true;
	$src     = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' . rawurlencode( $client );
	printf(
		'<script async src="%s" crossorigin="anonymous" data-tj360p-loader="1"></script>' . "\n",
		esc_url( $src )
	);
}

/**
 * Render one ad unit. Returns '' when the placement has no slot configured, so
 * callers can concatenate the result unconditionally.
 *
 * Uses a responsive display unit (data-ad-format="auto") for every placement,
 * including in-feed. A true AdSense "In-feed" unit additionally needs a
 * per-unit data-ad-layout-key generated in the AdSense UI; a responsive
 * display unit needs only the slot ID and performs comparably between cards,
 * so the setup cost stays at "create a unit, paste the number".
 *
 * @param string $placement One of the keys from tj360p_ads_placements().
 * @return string HTML, or '' when not configured.
 */
function tj360p_ad_unit( $placement ) {
	$client     = tj360p_ads_client();
	$placements = tj360p_ads_placements();
	if ( ! $client || ! isset( $placements[ $placement ] ) ) {
		return '';
	}

	// AdSense slot IDs are numeric; strip anything else rather than trusting
	// whatever was pasted into the settings field.
	$slot = preg_replace( '/[^0-9]/', '', (string) tj360p_opt( $placements[ $placement ] ) );
	if ( '' === $slot ) {
		return '';
	}

	return sprintf(
		'<div class="tj360-ad tj360-ad--%1$s">'
			. '<span class="tj360-ad__label">%2$s</span>'
			. '<ins class="adsbygoogle" style="display:block" data-ad-client="%3$s" data-ad-slot="%4$s" data-ad-format="auto" data-full-width-responsive="true"></ins>'
			. '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script>'
			. '</div>',
		esc_attr( $placement ),
		esc_html__( 'Advertisement', 'tj360p' ),
		esc_attr( $client ),
		esc_attr( $slot )
	);
}

/**
 * Splice the in-feed unit into a list of rendered job cards.
 *
 * Takes an array of card HTML rather than a concatenated blob so the ad lands
 * cleanly between two cards. The unit is wrapped in .tj360-ad, which also
 * means the legacy `.tj-jobs-list .adsbygoogle:nth-child(n+2) { display:none }`
 * rule cannot match it — the <ins> is no longer a direct child of the list.
 *
 * @param string[] $cards Rendered job-card HTML, in order.
 * @return string Concatenated list HTML.
 */
function tj360p_ads_splice_into_list( array $cards ) {
	if ( ! tj360p_on( 'enable_ads' ) ) {
		return implode( '', $cards );
	}
	$ad = tj360p_ad_unit( 'infeed' );
	if ( '' === $ad ) {
		return implode( '', $cards );
	}
	$after = max( 1, (int) tj360p_opt( 'ads_infeed_after' ) );

	// Only insert when at least one card follows the ad. A trailing ad reads as
	// the end of the list and viewability suffers.
	if ( count( $cards ) <= $after ) {
		return implode( '', $cards );
	}
	array_splice( $cards, $after, 0, array( $ad ) );
	return implode( '', $cards );
}

/** In-content unit on single job pages, between description and related jobs. */
function tj360p_ads_single_incontent() {
	echo tj360p_ad_unit( 'incontent' ); // phpcs:ignore WordPress.Security.EscapeOutput
}

/**
 * [tj360_ad placement="sidebar"] — for widget areas and page builders, which
 * is the only practical way to reach this theme's sidebar without overriding
 * templates.
 */
function tj360p_sc_ad( $atts = array() ) {
	$atts = shortcode_atts( array( 'placement' => 'sidebar' ), $atts, 'tj360_ad' );
	return tj360p_ad_unit( (string) $atts['placement'] );
}

/**
 * Admin notice: the head loader this module prints is only a net win once the
 * old footer-injected loader is gone. Two loaders on one page means
 * adsbygoogle.js is fetched twice, which AdSense treats as a setup error.
 * Ad Inserter's blocks live in its own options and cannot be reliably switched
 * off from another plugin, so this is a prompt rather than an automatic fix.
 */
add_action( 'admin_notices', function () {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	if ( ! tj360p_on( 'enable_ads' ) || ! tj360p_ads_client() ) {
		return;
	}

	// Site Kit collision outranks the generic reminder and is NOT dismissible:
	// two loaders is a live misconfiguration, not a one-time setup chore, and
	// it can appear later (the day Site Kit gets installed) rather than now.
	if ( tj360p_ads_sitekit_active() && tj360p_on( 'ads_loader' ) ) {
		echo '<div class="notice notice-error"><p><strong>'
			. esc_html__( 'Job Board Pro — AdSense:', 'tj360p' ) . '</strong> '
			. esc_html__( 'Site Kit is active. If its AdSense module is connected, it prints the ad loader too — meaning adsbygoogle.js loads twice, which AdSense treats as a setup error. Keep one: either turn off Site Kit\'s AdSense snippet, or switch off "Print the AdSense loader" below.', 'tj360p' )
			. ' <a href="' . esc_url( admin_url( 'edit.php?post_type=job_listing&page=tj360p' ) ) . '">'
			. esc_html__( 'Open settings', 'tj360p' ) . '</a></p></div>';
		return;
	}

	if ( get_option( 'tj360p_ads_loader_ack' ) || ! tj360p_on( 'ads_loader' ) ) {
		return;
	}
	echo '<div class="notice notice-warning is-dismissible"><p><strong>'
		. esc_html__( 'Job Board Pro — AdSense:', 'tj360p' ) . '</strong> '
		. esc_html__( 'the loader script is now printed in <head>. If Ad Inserter (or any snippet) still injects adsbygoogle.js in the footer, disable that block now — loading it twice is an AdSense setup error. Then purge all caches.', 'tj360p' )
		. ' <a href="' . esc_url( add_query_arg( 'tj360p_ads_ack', '1' ) ) . '">'
		. esc_html__( 'Done — dismiss', 'tj360p' ) . '</a></p></div>';
} );

add_action( 'admin_init', function () {
	if ( isset( $_GET['tj360p_ads_ack'] ) && current_user_can( 'manage_options' ) ) {
		update_option( 'tj360p_ads_loader_ack', 1, false );
	}
} );
