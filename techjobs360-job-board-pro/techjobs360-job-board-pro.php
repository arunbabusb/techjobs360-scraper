<?php
/**
 * Plugin Name: TechJobs360 Job Board Pro
 * Plugin URI:  https://www.techjobs360.com
 * Description: The complete front-end suite for the TechJobs360 job board. Replaces the scattered pro-v9 / UI-kit / Additional-CSS patches with ONE plugin: server-rendered homepage sections driven by real taxonomy data (categories are always visible, with live counts), richer job cards (salary, work-mode, seniority badges, logo fallbacks), an upgraded single-job page (quick facts, related jobs, share/save, sticky mobile apply, expired notice), saved-jobs & recently-viewed, email job alerts with a daily digest, dark mode, and a performance module (transient caching, inline critical CSS, no admin-ajax skeletons).
 * Version:     1.7.0
 * Author:      TechJobs360
 * License:     GPL-2.0-or-later
 * Text Domain: tj360p
 * Requires at least: 6.0
 * Requires PHP: 7.4
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'TJ360P_VERSION', '1.7.0' );
define( 'TJ360P_FILE', __FILE__ );
define( 'TJ360P_DIR', plugin_dir_path( __FILE__ ) );
define( 'TJ360P_URL', plugin_dir_url( __FILE__ ) );

// Canonical taxonomy / meta names (shared with job_scraper.py + smart filters).
define( 'TJ360P_TAX_CATEGORY', 'job_listing_category' );
define( 'TJ360P_TAX_TYPE', 'job_listing_type' );
define( 'TJ360P_TAX_REGION', 'job_listing_region' );
define( 'TJ360P_META_COMPANY', '_company_name' );
define( 'TJ360P_META_LOCATION', '_job_location' );
define( 'TJ360P_META_APPLY', '_application' );
define( 'TJ360P_META_EXPIRES', '_job_expires' );
define( 'TJ360P_META_FEATURED', '_featured' );
define( 'TJ360P_META_FILLED', '_filled' );
define( 'TJ360P_META_MODE', '_tj_work_mode' );
define( 'TJ360P_META_SENIORITY', '_tj_seniority' );
define( 'TJ360P_META_SALARY_MIN', '_tj_salary_min' );
define( 'TJ360P_META_SALARY_MAX', '_tj_salary_max' );
define( 'TJ360P_META_SALARY_CUR', '_tj_salary_currency' );

require_once TJ360P_DIR . 'includes/helpers.php';
require_once TJ360P_DIR . 'includes/shortcodes-home.php';
require_once TJ360P_DIR . 'includes/single-job.php';
require_once TJ360P_DIR . 'includes/extras.php';
require_once TJ360P_DIR . 'includes/alerts.php';
require_once TJ360P_DIR . 'includes/schema.php';
require_once TJ360P_DIR . 'includes/performance.php';
require_once TJ360P_DIR . 'includes/ads.php';

if ( is_admin() ) {
	require_once TJ360P_DIR . 'includes/admin.php';
}

/**
 * Default option set. Every module can be switched off individually so the
 * plugin can coexist with (or gradually replace) the older snippets.
 */
function tj360p_defaults() {
	return array(
		'enable_design'        => 1, // enqueue the design system CSS/JS
		'enable_home'          => 1, // homepage shortcodes
		'enable_single'        => 1, // single job page enhancements
		'enable_extras'        => 1, // saved jobs / recently viewed / dark mode
		'enable_alerts'        => 1, // email job alerts + daily digest
		'enable_schema'        => 0, // JobPosting JSON-LD (off: SEO Enhancer already emits it)
		'enable_perf'          => 1, // performance tweaks
		'enable_ads'           => 1, // AdSense loader in <head> + manual ad units
		'takeover'             => 1, // dequeue legacy pro-v9 / ui-kit styles to stop CSS fights
		'categories_count'     => 12,
		'featured_count'       => 6,
		'latest_count'         => 10,
		'companies_count'      => 6,
		'related_count'        => 5,
		'cache_ttl'            => 900,  // seconds for job lists
		'cache_ttl_terms'      => 3600, // seconds for term counts / stats
		'brand_color'          => '#654cf6',
		'alerts_from'          => '',   // empty = WordPress default
		'digest_hour'          => 8,    // local hour to send the daily digest
		// AdSense. Slots are blank by default: each placement stays unrendered
		// until its unit is created in AdSense and its ID pasted in, so the
		// site never ships an empty <ins> that reserves space and never fills.
		'ads_loader'           => 1,  // print adsbygoogle.js in <head>; off when Site Kit does it
		'ads_client'           => 'ca-pub-8459363476525914',
		'ads_slot_infeed'      => '',
		'ads_slot_incontent'   => '',
		'ads_slot_sidebar'     => '',
		'ads_infeed_after'     => 4, // insert the in-feed unit after the Nth job card
	);
}

function tj360p_opt( $key ) {
	static $opts = null;
	if ( null === $opts ) {
		$opts = wp_parse_args( (array) get_option( 'tj360p_options', array() ), tj360p_defaults() );
	}
	return isset( $opts[ $key ] ) ? $opts[ $key ] : null;
}

function tj360p_on( $key ) {
	return (bool) tj360p_opt( $key );
}

register_activation_hook( __FILE__, function () {
	if ( ! get_option( 'tj360p_options' ) ) {
		add_option( 'tj360p_options', tj360p_defaults() );
	}
	tj360p_alerts_schedule();
	tj360p_flush_caches();
	tj360p_ensure_pages();
} );

/**
 * Ensure the WordPress pages the plugin's own shortcodes live on actually
 * exist. Without these, the bookmark icon links to /saved-jobs/ (404) and
 * the "Job Alerts" call-to-action goes nowhere — the shortcodes ship in
 * the plugin but a fresh install has no page to render them on. Idempotent,
 * versioned so future additions can bump the flag and re-scan.
 */
function tj360p_ensure_pages() {
	if ( get_option( 'tj360p_pages_ensured_v1' ) ) {
		return;
	}
	$needed = array(
		'saved-jobs' => array( 'Saved Jobs',
			"<!-- wp:shortcode -->[tj360_saved_jobs]<!-- /wp:shortcode -->" ),
		'job-alerts' => array( 'Job Alerts',
			"<!-- wp:shortcode -->[tj360_job_alerts]<!-- /wp:shortcode -->" ),
	);
	foreach ( $needed as $slug => $spec ) {
		list( $title, $content ) = $spec;
		if ( get_page_by_path( $slug, OBJECT, 'page' ) ) {
			continue;
		}
		wp_insert_post( array(
			'post_title'   => $title,
			'post_name'    => $slug,
			'post_status'  => 'publish',
			'post_type'    => 'page',
			'post_content' => $content,
			'post_author'  => 1,
		) );
	}
	update_option( 'tj360p_pages_ensured_v1', 1, false );
}
// Also runs on every request until the flag is set, so an existing install
// that never fired the activation hook (upgraded in place, or restored via
// file-drop) still gets the pages on the next front-end hit.
add_action( 'init', 'tj360p_ensure_pages', 20 );

/**
 * Register the scraper-written meta for REST. The scraper POSTs
 * _job_source (which feed created the listing) and _job_fingerprint
 * (content dedup hash) on every insert, but WordPress silently DROPS
 * underscore-prefixed meta from REST payloads unless it is registered
 * with show_in_rest + an auth_callback. That registration used to live
 * only in the fsposter-wjm-bridge plugin — whenever that plugin is
 * inactive, every new job lands untagged (the daily quality report's
 * "orphans" count: 682 of 704 new jobs in one 24h window). Registering
 * here too makes source tagging independent of the bridge's status.
 * register_post_meta is idempotent, so double registration while the
 * bridge IS active is harmless.
 */
add_action( 'init', function () {
	foreach ( array( '_job_source', '_job_fingerprint' ) as $key ) {
		register_post_meta( 'job_listing', $key, array(
			'show_in_rest'  => true,
			'single'        => true,
			'type'          => 'string',
			'auth_callback' => function () {
				return current_user_can( 'edit_posts' );
			},
		) );
	}
}, 5 );

/**
 * Run-once: decode stray HTML entities in job titles ("Design &amp;
 * Layout Engineer"). Some feeds double-encode; the scraper's single
 * html.unescape pass left one level behind, and older posts predate the
 * unescape entirely (208 affected per the 2026-07-18 quality report).
 * Batched at 120 per request so a cold hit never stalls; the guard
 * option flips only when a scan pass finds nothing left to fix.
 */
add_action( 'init', function () {
	if ( get_option( 'tj360p_titles_decoded_v1' ) ) {
		return;
	}
	global $wpdb;
	$rows = $wpdb->get_results(
		"SELECT ID, post_title FROM {$wpdb->posts}
		 WHERE post_type = 'job_listing' AND post_status IN ('publish', 'draft')
		 AND post_title REGEXP '&(#[0-9]+|[a-zA-Z]{2,8});'
		 LIMIT 120"
	);
	if ( ! $rows ) {
		update_option( 'tj360p_titles_decoded_v1', 1, false );
		return;
	}
	foreach ( $rows as $row ) {
		$title = $row->post_title;
		// Decode repeatedly: "&amp;amp;" needs two passes. Cap at 3.
		for ( $i = 0; $i < 3; $i++ ) {
			$decoded = html_entity_decode( $title, ENT_QUOTES | ENT_HTML5, 'UTF-8' );
			if ( $decoded === $title ) {
				break;
			}
			$title = $decoded;
		}
		// Entity-encoded HTML is a known pollution vector on this site
		// (&lt;div&gt;… in content) — decoding must never turn a title into
		// live markup. Strip any tags the decode may have surfaced.
		$title = trim( wp_strip_all_tags( $title ) );
		if ( '' !== $title && $title !== $row->post_title ) {
			// Direct query: wp_update_post would re-fire save hooks (channel
			// poster, SEO enhancer, cache purges) for 200+ posts.
			$wpdb->update( $wpdb->posts, array( 'post_title' => $title ), array( 'ID' => $row->ID ) );
			clean_post_cache( $row->ID );
		}
	}
}, 30 );

register_deactivation_hook( __FILE__, function () {
	wp_clear_scheduled_hook( 'tj360p_daily_digest' );
	tj360p_flush_caches();
} );

/**
 * Front-end assets. The critical tokens + above-the-fold rules are inlined so
 * the page is correctly styled even when an optimizer (Perfmatters/LiteSpeed)
 * delays external stylesheets; the full sheet loads normally.
 */
add_action( 'wp_enqueue_scripts', function () {
	if ( ! tj360p_on( 'enable_design' ) ) {
		return;
	}

	$css = TJ360P_DIR . 'assets/css/tj360-pro.css';
	wp_enqueue_style(
		'tj360p-board-pro',
		TJ360P_URL . 'assets/css/tj360-pro.css',
		array(),
		file_exists( $css ) ? filemtime( $css ) : TJ360P_VERSION
	);

	// Inline critical CSS: design tokens + the rules that keep first paint sane.
	$critical = TJ360P_DIR . 'assets/css/tj360-critical.css';
	if ( file_exists( $critical ) ) {
		$inline = file_get_contents( $critical );
		$brand  = sanitize_hex_color( tj360p_opt( 'brand_color' ) );
		if ( $brand && '#654cf6' !== strtolower( $brand ) ) {
			$inline .= ':root{--tj-brand:' . $brand . ';}';
		}
		wp_add_inline_style( 'tj360p-board-pro', $inline );
	}

	$js = TJ360P_DIR . 'assets/js/tj360-pro.js';
	wp_enqueue_script(
		'tj360p-board-pro',
		TJ360P_URL . 'assets/js/tj360-pro.js',
		array(),
		file_exists( $js ) ? filemtime( $js ) : TJ360P_VERSION,
		true
	);
	wp_localize_script( 'tj360p-board-pro', 'TJ360P', array(
		'savedPage' => esc_url( home_url( '/saved-jobs/' ) ),
	) );
}, 20 );

/**
 * Set the saved theme before first paint so dark-mode users don't get a
 * white flash (the main JS loads in the footer).
 */
add_action( 'wp_head', function () {
	if ( ! tj360p_on( 'enable_extras' ) ) {
		return;
	}
	?>
	<script>(function(){try{var t=JSON.parse(localStorage.getItem('tj360-theme'));if(!t){t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}document.documentElement.setAttribute('data-tj-theme',t);}catch(e){}})();</script>
	<?php
}, 1 );

/**
 * Takeover mode: remove the legacy stylesheets that fight each other with
 * !important stacks (pro-v9 design css, the old UI kit, its extra Google
 * Fonts). One design system instead of three.
 */
function tj360p_takeover_dequeue() {
	if ( ! tj360p_on( 'takeover' ) ) {
		return;
	}
	$handles = array( 'tj360-design', 'tj360-premium', 'tj360-premium-style', 'techjobs360-ui-kit', 'techjobs360-google-fonts' );
	// On the front page every section is ours, so also drop pro-v9's inline
	// core CSS (it ghosts category icons with opacity:.15 and forces white
	// cards over our dark-mode tokens). Other pages may still rely on it
	// until pro-v9 is deactivated, so leave it there.
	if ( is_front_page() ) {
		$handles[] = 'tj360-pro-core';
		$handles[] = 'tj360-fixes';
	}
	foreach ( $handles as $handle ) {
		wp_dequeue_style( $handle );
		wp_deregister_style( $handle );
	}
}
// Both hooks: pro-v9 registers some styles later than wp_enqueue_scripts:99,
// so catch them again right before styles are printed.
add_action( 'wp_enqueue_scripts', 'tj360p_takeover_dequeue', 999 );
add_action( 'wp_print_styles', 'tj360p_takeover_dequeue', 0 );
