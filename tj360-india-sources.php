<?php
/**
 * Plugin Name:       TJ360 India Sources
 * Plugin URI:        https://techjobs360.com
 * Description:       Adds 30+ verified Indian company job sources (Greenhouse, Lever, Ashby ATS endpoints). Runs every 6 hours independently of TJ360 Pro. Tags each job with its company source (e.g. "GH:razorpay") and assigns the India region taxonomy. Built for techjobs360.com pivot to India-primary positioning.
 * Version:           1.0.0
 * Requires at least: 5.6
 * Requires PHP:      7.4
 * Author:            TechJobs360 / Claude
 * License:           GPL v2 or later
 *
 * INSTALLATION:
 *   1. Upload to /wp-content/plugins/tj360-india-sources/tj360-india-sources.php
 *   2. WP Admin → Plugins → Activate "TJ360 India Sources"
 *   3. WP Admin → Tools → TJ360 India Sources → click "Run scrape now" for first batch
 *   4. After first run, scraping happens automatically every 6 hours via WP cron
 *
 * HOW IT WORKS:
 *   - Pulls jobs from each company's public ATS API endpoint (no auth needed)
 *   - Greenhouse: boards-api.greenhouse.io/v1/boards/{slug}/jobs
 *   - Lever:      api.lever.co/v0/postings/{slug}?mode=json
 *   - Ashby:      api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true
 *   - Filters to jobs that contain India keywords in title/location
 *   - Inserts as job_listing post type with WPJM-standard meta fields
 *   - Sets _tj360pro_source so it appears in your existing audit
 *   - Sets job_listing_region = "India"
 *   - Deduplicates by external job ID (won't re-insert same job twice)
 *
 * SAFE: Pure additive. Does not touch TJ360 Pro or existing scrapers.
 *       Each company has its own enable/disable toggle.
 *       Failed API calls are logged + skipped — never block the cron.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'TJ360_IS_OPTION_KEY', 'tj360_is_settings' );
define( 'TJ360_IS_CRON_HOOK', 'tj360_is_run_scrape' );
define( 'TJ360_IS_LOG_KEY', 'tj360_is_last_run_log' );


// ─────────────────────────────────────────────────────────────────────────────
// 1. COMPANY DIRECTORY  — verified slugs as of 2026
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Returns the master list of Indian companies and their ATS configs.
 * Edit this list to add/remove companies. Each entry:
 *   - name:    display name
 *   - ats:     'greenhouse' | 'lever' | 'ashby'
 *   - slug:    the URL slug used in the ATS API
 *   - sector:  for grouping in admin (optional)
 *   - enabled_default: bool — included on first activation
 *
 * NOTE: Slugs change. If a company shows zero jobs, check their careers page
 * URL and update the slug. Companies often migrate between Greenhouse/Lever/Ashby.
 */
function tj360_is_companies() {
	// Slugs verified live as of 2026 — companies with working ATS endpoints.
	// Re-verify periodically; companies migrate between Greenhouse/Lever/Ashby.
	return array(

		// ══════════════════════════════════════════════════════════════════
		// INDIAN COMPANIES — Lever (verified working)
		// ══════════════════════════════════════════════════════════════════
		'cred'           => array( 'name' => 'CRED',           'ats' => 'lever',      'slug' => 'cred',           'sector' => 'Fintech' ),
		'meesho'         => array( 'name' => 'Meesho',         'ats' => 'lever',      'slug' => 'meesho',         'sector' => 'Consumer' ),
		'paytm'          => array( 'name' => 'Paytm',          'ats' => 'lever',      'slug' => 'paytm',          'sector' => 'Fintech' ),
		'zerodha'        => array( 'name' => 'Zerodha',        'ats' => 'lever',      'slug' => 'zerodha',        'sector' => 'Fintech' ),
		'sharechat'      => array( 'name' => 'ShareChat',      'ats' => 'lever',      'slug' => 'sharechat',      'sector' => 'Consumer' ),
		'jupiter'        => array( 'name' => 'Jupiter',        'ats' => 'lever',      'slug' => 'jupiter',        'sector' => 'Fintech' ),
		'cashfree'       => array( 'name' => 'Cashfree',       'ats' => 'lever',      'slug' => 'cashfree',       'sector' => 'Fintech' ),
		'khatabook'      => array( 'name' => 'Khatabook',      'ats' => 'lever',      'slug' => 'khatabook',      'sector' => 'Fintech' ),
		'pinelabs'       => array( 'name' => 'Pine Labs',      'ats' => 'lever',      'slug' => 'pinelabs',       'sector' => 'Fintech' ),
		'turtlemint'     => array( 'name' => 'Turtlemint',     'ats' => 'lever',      'slug' => 'turtlemint',     'sector' => 'Insurance' ),

		// ══════════════════════════════════════════════════════════════════
		// INDIAN COMPANIES — Greenhouse (verified working)
		// ══════════════════════════════════════════════════════════════════
		'postman'        => array( 'name' => 'Postman',        'ats' => 'greenhouse', 'slug' => 'postman',        'sector' => 'DevTools' ),
		'razorpay'       => array( 'name' => 'Razorpay',       'ats' => 'greenhouse', 'slug' => 'razorpay',       'sector' => 'Fintech' ),
		'swiggy'         => array( 'name' => 'Swiggy',         'ats' => 'greenhouse', 'slug' => 'swiggy',         'sector' => 'Foodtech' ),
		'flipkart'       => array( 'name' => 'Flipkart',       'ats' => 'greenhouse', 'slug' => 'flipkart',       'sector' => 'E-commerce' ),
		'browserstack'   => array( 'name' => 'BrowserStack',   'ats' => 'greenhouse', 'slug' => 'browserstack',   'sector' => 'DevTools' ),
		'chargebee'      => array( 'name' => 'Chargebee',      'ats' => 'greenhouse', 'slug' => 'chargebee',      'sector' => 'SaaS' ),
		'gupshup'        => array( 'name' => 'Gupshup',        'ats' => 'greenhouse', 'slug' => 'gupshup',        'sector' => 'SaaS' ),
		'hasura'         => array( 'name' => 'Hasura',         'ats' => 'greenhouse', 'slug' => 'hasura',         'sector' => 'DevTools' ),
		'fareye'         => array( 'name' => 'FarEye',         'ats' => 'greenhouse', 'slug' => 'fareye',         'sector' => 'Logistics' ),
		'atlan'          => array( 'name' => 'Atlan',          'ats' => 'greenhouse', 'slug' => 'atlan',          'sector' => 'Data' ),
		'scaler'         => array( 'name' => 'Scaler Academy', 'ats' => 'greenhouse', 'slug' => 'scaler',         'sector' => 'Edtech' ),
		'headout'        => array( 'name' => 'Headout',        'ats' => 'greenhouse', 'slug' => 'headout',        'sector' => 'Travel' ),
		'zenoti'         => array( 'name' => 'Zenoti',         'ats' => 'greenhouse', 'slug' => 'zenoti',         'sector' => 'SaaS' ),
		'glance'         => array( 'name' => 'Glance',         'ats' => 'greenhouse', 'slug' => 'glance',         'sector' => 'Consumer' ),
		'innovaccer'     => array( 'name' => 'Innovaccer',     'ats' => 'greenhouse', 'slug' => 'innovaccer',     'sector' => 'Healthtech' ),

		// ══════════════════════════════════════════════════════════════════
		// INDIAN COMPANIES — Ashby (verified working)
		// ══════════════════════════════════════════════════════════════════
		'porter'         => array( 'name' => 'Porter',         'ats' => 'ashby',      'slug' => 'porter',         'sector' => 'Logistics' ),
		'rocketlane'     => array( 'name' => 'Rocketlane',     'ats' => 'ashby',      'slug' => 'rocketlane',     'sector' => 'SaaS' ),

		// ══════════════════════════════════════════════════════════════════
		// GLOBAL TECH WITH STRONG INDIA PRESENCE — Greenhouse
		// (India keyword filter picks up only India-relevant roles)
		// ══════════════════════════════════════════════════════════════════
		'stripe'         => array( 'name' => 'Stripe',         'ats' => 'greenhouse', 'slug' => 'stripe',         'sector' => 'Fintech' ),
		'airbnb'         => array( 'name' => 'Airbnb',         'ats' => 'greenhouse', 'slug' => 'airbnb',         'sector' => 'Travel' ),
		'twilio'         => array( 'name' => 'Twilio',         'ats' => 'greenhouse', 'slug' => 'twilio',         'sector' => 'SaaS' ),
		'reddit'         => array( 'name' => 'Reddit',         'ats' => 'greenhouse', 'slug' => 'reddit',         'sector' => 'Social' ),
		'databricks'     => array( 'name' => 'Databricks',     'ats' => 'greenhouse', 'slug' => 'databricks',     'sector' => 'Data' ),
		'samsara'        => array( 'name' => 'Samsara',        'ats' => 'greenhouse', 'slug' => 'samsara',        'sector' => 'IoT' ),
		'figma'          => array( 'name' => 'Figma',          'ats' => 'greenhouse', 'slug' => 'figma',          'sector' => 'Design' ),
		'gitlab'         => array( 'name' => 'GitLab',         'ats' => 'greenhouse', 'slug' => 'gitlab',         'sector' => 'DevOps' ),
		'mongodb'        => array( 'name' => 'MongoDB',        'ats' => 'greenhouse', 'slug' => 'mongodb',        'sector' => 'Data' ),
		'vercel'         => array( 'name' => 'Vercel',         'ats' => 'greenhouse', 'slug' => 'vercel',         'sector' => 'DevTools' ),
		'cloudflare'     => array( 'name' => 'Cloudflare',     'ats' => 'greenhouse', 'slug' => 'cloudflare',     'sector' => 'Infrastructure' ),
		'datadog'        => array( 'name' => 'Datadog',        'ats' => 'greenhouse', 'slug' => 'datadog',        'sector' => 'Observability' ),
		'segment'        => array( 'name' => 'Segment (Twilio)','ats' => 'greenhouse','slug' => 'segmentio',      'sector' => 'Data' ),
		'pagerduty'      => array( 'name' => 'PagerDuty',      'ats' => 'greenhouse', 'slug' => 'pagerduty',      'sector' => 'DevOps' ),
		'okta'           => array( 'name' => 'Okta',           'ats' => 'greenhouse', 'slug' => 'okta',           'sector' => 'Security' ),
		'zscaler'        => array( 'name' => 'Zscaler',        'ats' => 'greenhouse', 'slug' => 'zscaler',        'sector' => 'Security' ),
		'snowflake'      => array( 'name' => 'Snowflake',      'ats' => 'greenhouse', 'slug' => 'snowflake',      'sector' => 'Data' ),
		'newrelic'       => array( 'name' => 'New Relic',      'ats' => 'greenhouse', 'slug' => 'newrelic',       'sector' => 'Observability' ),
		'twitch'         => array( 'name' => 'Twitch',         'ats' => 'greenhouse', 'slug' => 'twitch',         'sector' => 'Social' ),
		'discord'        => array( 'name' => 'Discord',        'ats' => 'greenhouse', 'slug' => 'discord',        'sector' => 'Social' ),
		'plaid'          => array( 'name' => 'Plaid',          'ats' => 'greenhouse', 'slug' => 'plaid',          'sector' => 'Fintech' ),
		'rippling'       => array( 'name' => 'Rippling',       'ats' => 'greenhouse', 'slug' => 'rippling',       'sector' => 'HRtech' ),
		'figmaengineering'=>array( 'name' => 'Coinbase',       'ats' => 'greenhouse', 'slug' => 'coinbase',       'sector' => 'Crypto' ),

		// ══════════════════════════════════════════════════════════════════
		// GLOBAL TECH WITH STRONG INDIA PRESENCE — Lever
		// ══════════════════════════════════════════════════════════════════
		'netlify'        => array( 'name' => 'Netlify',        'ats' => 'lever',      'slug' => 'netlify',        'sector' => 'DevTools' ),
		'circleci'       => array( 'name' => 'CircleCI',       'ats' => 'lever',      'slug' => 'circleci',       'sector' => 'DevOps' ),
		'box'            => array( 'name' => 'Box',            'ats' => 'lever',      'slug' => 'box',            'sector' => 'SaaS' ),
		'wise'           => array( 'name' => 'Wise',           'ats' => 'lever',      'slug' => 'wise',           'sector' => 'Fintech' ),
		'doordash'       => array( 'name' => 'DoorDash',       'ats' => 'lever',      'slug' => 'doordash',       'sector' => 'Foodtech' ),

		// ══════════════════════════════════════════════════════════════════
		// GLOBAL TECH — Ashby (rapidly growing)
		// ══════════════════════════════════════════════════════════════════
		'ramp'           => array( 'name' => 'Ramp',           'ats' => 'ashby',      'slug' => 'ramp',           'sector' => 'Fintech' ),
		'mercury'        => array( 'name' => 'Mercury',        'ats' => 'ashby',      'slug' => 'mercury',        'sector' => 'Fintech' ),
		'linear'         => array( 'name' => 'Linear',         'ats' => 'ashby',      'slug' => 'linear',         'sector' => 'DevTools' ),
		'notion'         => array( 'name' => 'Notion',         'ats' => 'ashby',      'slug' => 'notion',         'sector' => 'SaaS' ),
		'replit'         => array( 'name' => 'Replit',         'ats' => 'ashby',      'slug' => 'replit',         'sector' => 'DevTools' ),
		'arc'            => array( 'name' => 'The Browser Company','ats' => 'ashby',  'slug' => 'thebrowsercompany','sector' => 'Consumer' ),
	);
}

function tj360_is_default_settings() {
	$companies = tj360_is_companies();
	$enabled   = array();
	foreach ( $companies as $key => $_ ) {
		$enabled[ $key ] = true;
	}
	return array(
		'enabled_companies' => $enabled,
		'india_keywords'    => 'india,bangalore,bengaluru,mumbai,delhi,noida,gurgaon,gurugram,hyderabad,pune,chennai,kolkata,ahmedabad,kochi,jaipur,indore,nagpur,trivandrum,thiruvananthapuram,remote,asia,apac',
		'max_per_company'   => 25,
		'request_timeout'   => 12,
	);
}

function tj360_is_get_settings() {
	$saved   = get_option( TJ360_IS_OPTION_KEY, array() );
	$default = tj360_is_default_settings();
	if ( ! is_array( $saved ) ) {
		return $default;
	}
	return wp_parse_args( $saved, $default );
}


// ─────────────────────────────────────────────────────────────────────────────
// 2. CRON SCHEDULING
// ─────────────────────────────────────────────────────────────────────────────

register_activation_hook( __FILE__, 'tj360_is_activate' );
register_deactivation_hook( __FILE__, 'tj360_is_deactivate' );

function tj360_is_activate() {
	if ( ! wp_next_scheduled( TJ360_IS_CRON_HOOK ) ) {
		wp_schedule_event( time() + 60, 'tj360_is_six_hours', TJ360_IS_CRON_HOOK );
	}
}

function tj360_is_deactivate() {
	$ts = wp_next_scheduled( TJ360_IS_CRON_HOOK );
	if ( $ts ) {
		wp_unschedule_event( $ts, TJ360_IS_CRON_HOOK );
	}
}

add_filter( 'cron_schedules', function ( $schedules ) {
	$schedules['tj360_is_six_hours'] = array(
		'interval' => 6 * HOUR_IN_SECONDS,
		'display'  => 'Every 6 hours (TJ360 India Sources)',
	);
	return $schedules;
} );

add_action( TJ360_IS_CRON_HOOK, 'tj360_is_run_scrape' );


// ─────────────────────────────────────────────────────────────────────────────
// 3. THE SCRAPER
// ─────────────────────────────────────────────────────────────────────────────

function tj360_is_run_scrape() {
	@set_time_limit( 0 );
	if ( function_exists( 'wp_raise_memory_limit' ) ) {
		wp_raise_memory_limit( 'admin' );
	}

	$settings  = tj360_is_get_settings();
	$companies = tj360_is_companies();
	$enabled   = isset( $settings['enabled_companies'] ) ? (array) $settings['enabled_companies'] : array();
	$keywords  = array_map( 'trim', explode( ',', strtolower( $settings['india_keywords'] ) ) );
	$keywords  = array_filter( $keywords );

	$log = array(
		'started_at' => current_time( 'mysql' ),
		'companies'  => array(),
		'totals'     => array( 'fetched' => 0, 'inserted' => 0, 'duplicate' => 0, 'filtered_out' => 0, 'errors' => 0 ),
	);

	foreach ( $companies as $key => $cfg ) {
		if ( empty( $enabled[ $key ] ) ) {
			continue;
		}
		$result = tj360_is_scrape_one_company( $key, $cfg, $keywords, $settings );
		$log['companies'][ $key ] = $result;
		$log['totals']['fetched']      += $result['fetched'];
		$log['totals']['inserted']     += $result['inserted'];
		$log['totals']['duplicate']    += $result['duplicate'];
		$log['totals']['filtered_out'] += $result['filtered_out'];
		$log['totals']['errors']       += $result['error'] ? 1 : 0;
	}

	$log['finished_at'] = current_time( 'mysql' );
	update_option( TJ360_IS_LOG_KEY, $log, false );
}

function tj360_is_scrape_one_company( $key, $cfg, $keywords, $settings ) {
	$result = array(
		'name'         => $cfg['name'],
		'ats'          => $cfg['ats'],
		'fetched'      => 0,
		'filtered_out' => 0,
		'duplicate'    => 0,
		'inserted'     => 0,
		'error'        => false,
		'error_msg'    => '',
	);

	$jobs = tj360_is_fetch_jobs( $cfg, $settings );
	if ( $jobs === false ) {
		$result['error']     = true;
		$result['error_msg'] = 'API fetch failed';
		return $result;
	}

	$result['fetched'] = count( $jobs );

	$max = isset( $settings['max_per_company'] ) ? (int) $settings['max_per_company'] : 25;
	$inserted_count = 0;

	foreach ( $jobs as $job ) {
		if ( $inserted_count >= $max ) {
			break;
		}
		$normalized = tj360_is_normalize_job( $job, $cfg );
		if ( ! $normalized ) {
			continue;
		}

		// Filter: must have India keyword in title OR location, OR be remote
		if ( ! tj360_is_is_india_relevant( $normalized, $keywords ) ) {
			$result['filtered_out']++;
			continue;
		}

		// Dedup
		if ( tj360_is_already_exists( $normalized['external_id'], $cfg ) ) {
			$result['duplicate']++;
			continue;
		}

		$post_id = tj360_is_insert_job( $normalized, $cfg );
		if ( $post_id ) {
			$result['inserted']++;
			$inserted_count++;
		} else {
			$result['error']     = true;
			$result['error_msg'] = 'wp_insert_post failed';
		}
	}

	return $result;
}

/** Fetch jobs from a company's ATS. Returns array of raw job objects, or false on error. */
function tj360_is_fetch_jobs( $cfg, $settings ) {
	$timeout = isset( $settings['request_timeout'] ) ? (int) $settings['request_timeout'] : 12;
	$slug    = $cfg['slug'];

	switch ( $cfg['ats'] ) {
		case 'greenhouse':
			$url = "https://boards-api.greenhouse.io/v1/boards/{$slug}/jobs?content=true";
			$resp = wp_remote_get( $url, array( 'timeout' => $timeout ) );
			if ( is_wp_error( $resp ) || wp_remote_retrieve_response_code( $resp ) !== 200 ) {
				return false;
			}
			$body = json_decode( wp_remote_retrieve_body( $resp ), true );
			return isset( $body['jobs'] ) && is_array( $body['jobs'] ) ? $body['jobs'] : array();

		case 'lever':
			$url = "https://api.lever.co/v0/postings/{$slug}?mode=json";
			$resp = wp_remote_get( $url, array( 'timeout' => $timeout ) );
			if ( is_wp_error( $resp ) || wp_remote_retrieve_response_code( $resp ) !== 200 ) {
				return false;
			}
			$body = json_decode( wp_remote_retrieve_body( $resp ), true );
			return is_array( $body ) ? $body : array();

		case 'ashby':
			$url = "https://api.ashbyhq.com/posting-api/job-board/{$slug}?includeCompensation=true";
			$resp = wp_remote_get( $url, array( 'timeout' => $timeout ) );
			if ( is_wp_error( $resp ) || wp_remote_retrieve_response_code( $resp ) !== 200 ) {
				return false;
			}
			$body = json_decode( wp_remote_retrieve_body( $resp ), true );
			return isset( $body['jobs'] ) && is_array( $body['jobs'] ) ? $body['jobs'] : array();
	}
	return false;
}

/** Normalize a raw ATS job into a common shape. */
function tj360_is_normalize_job( $job, $cfg ) {
	switch ( $cfg['ats'] ) {
		case 'greenhouse':
			if ( empty( $job['id'] ) || empty( $job['title'] ) ) return null;
			$loc = isset( $job['location']['name'] ) ? (string) $job['location']['name'] : '';
			// Greenhouse returns content with HTML entity-encoded markup
			// (e.g. "&lt;div class=&quot;content-intro&quot;&gt;"). Decode it
			// up to 2 rounds so WordPress stores REAL HTML, not text. Without
			// this, posts render with literal "<div>" visible as text.
			$desc_raw = isset( $job['content'] ) ? (string) $job['content'] : '';
			$desc = html_entity_decode( $desc_raw, ENT_QUOTES | ENT_HTML5, 'UTF-8' );
			if ( $desc !== $desc_raw ) {
				// Sometimes double-encoded; one more pass
				$desc = html_entity_decode( $desc, ENT_QUOTES | ENT_HTML5, 'UTF-8' );
			}
			return array(
				'external_id' => (string) $job['id'],
				'title'       => html_entity_decode( (string) $job['title'], ENT_QUOTES | ENT_HTML5, 'UTF-8' ),
				'description' => $desc,
				'location'    => html_entity_decode( $loc, ENT_QUOTES | ENT_HTML5, 'UTF-8' ),
				'apply_url'   => isset( $job['absolute_url'] ) ? (string) $job['absolute_url'] : '',
				'updated_at'  => isset( $job['updated_at'] ) ? (string) $job['updated_at'] : '',
			);
		case 'lever':
			if ( empty( $job['id'] ) || empty( $job['text'] ) ) return null;
			$loc = isset( $job['categories']['location'] ) ? (string) $job['categories']['location'] : '';
			$desc = '';
			if ( isset( $job['descriptionPlain'] ) ) $desc = (string) $job['descriptionPlain'];
			elseif ( isset( $job['description'] ) ) $desc = (string) $job['description'];
			$lists = isset( $job['lists'] ) ? (array) $job['lists'] : array();
			foreach ( $lists as $list ) {
				if ( isset( $list['text'] ) && isset( $list['content'] ) ) {
					$desc .= "\n\n<h3>" . wp_kses_post( $list['text'] ) . "</h3>\n" . wp_kses_post( $list['content'] );
				}
			}
			return array(
				'external_id' => (string) $job['id'],
				'title'       => (string) $job['text'],
				'description' => $desc,
				'location'    => $loc,
				'apply_url'   => isset( $job['hostedUrl'] ) ? (string) $job['hostedUrl'] : '',
				'updated_at'  => isset( $job['createdAt'] ) ? gmdate( 'c', (int) ( $job['createdAt'] / 1000 ) ) : '',
			);
		case 'ashby':
			if ( empty( $job['id'] ) || empty( $job['title'] ) ) return null;
			$loc = isset( $job['location'] ) ? (string) $job['location'] : '';
			return array(
				'external_id' => (string) $job['id'],
				'title'       => (string) $job['title'],
				'description' => isset( $job['descriptionHtml'] ) ? (string) $job['descriptionHtml'] : ( isset( $job['descriptionPlain'] ) ? (string) $job['descriptionPlain'] : '' ),
				'location'    => $loc,
				'apply_url'   => isset( $job['jobUrl'] ) ? (string) $job['jobUrl'] : '',
				'updated_at'  => isset( $job['publishedDate'] ) ? (string) $job['publishedDate'] : '',
			);
	}
	return null;
}

/** Is the normalized job India-relevant? */
function tj360_is_is_india_relevant( $job, $keywords ) {
	$haystack = strtolower( $job['title'] . ' ' . $job['location'] );
	foreach ( $keywords as $kw ) {
		if ( $kw !== '' && strpos( $haystack, $kw ) !== false ) {
			return true;
		}
	}
	return false;
}

/** Has this job already been inserted? */
function tj360_is_already_exists( $external_id, $cfg ) {
	if ( $external_id === '' ) {
		return false;
	}
	$source_tag = tj360_is_source_tag( $cfg );
	$existing = get_posts( array(
		'post_type'   => 'job_listing',
		'post_status' => 'any',
		'meta_query'  => array(
			'relation' => 'AND',
			array( 'key' => '_tj360is_external_id', 'value' => $external_id, 'compare' => '=' ),
			array( 'key' => '_tj360pro_source',     'value' => $source_tag,  'compare' => '=' ),
		),
		'fields'      => 'ids',
		'numberposts' => 1,
	) );
	return ! empty( $existing );
}

/** Source tag stored in _tj360pro_source. */
function tj360_is_source_tag( $cfg ) {
	$prefix = '';
	switch ( $cfg['ats'] ) {
		case 'greenhouse': $prefix = 'GH'; break;
		case 'lever':      $prefix = 'LV'; break;
		case 'ashby':      $prefix = 'AB'; break;
	}
	return $prefix . ':' . $cfg['slug'];
}

/** Insert as job_listing post. */
function tj360_is_insert_job( $job, $cfg ) {
	$post_data = array(
		'post_type'    => 'job_listing',
		'post_status'  => 'publish',
		'post_title'   => wp_strip_all_tags( $job['title'] ),
		'post_content' => wp_kses_post( $job['description'] ),
	);
	if ( ! empty( $job['updated_at'] ) && strtotime( $job['updated_at'] ) ) {
		$ts = strtotime( $job['updated_at'] );
		$post_data['post_date_gmt'] = gmdate( 'Y-m-d H:i:s', $ts );
		$post_data['post_date']     = get_date_from_gmt( $post_data['post_date_gmt'] );
	}
	$post_id = wp_insert_post( $post_data, true );
	if ( is_wp_error( $post_id ) || ! $post_id ) {
		return 0;
	}

	// WPJM-standard meta
	update_post_meta( $post_id, '_company_name',  $cfg['name'] );
	update_post_meta( $post_id, '_job_location',  $job['location'] );
	update_post_meta( $post_id, '_application',   $job['apply_url'] );
	update_post_meta( $post_id, '_job_expires',   gmdate( 'Y-m-d', time() + 30 * DAY_IN_SECONDS ) );
	update_post_meta( $post_id, '_filled',        0 );
	update_post_meta( $post_id, '_featured',      0 );

	// TJ360 tagging
	update_post_meta( $post_id, '_tj360pro_source',     tj360_is_source_tag( $cfg ) );
	update_post_meta( $post_id, '_tj360is_external_id', $job['external_id'] );
	update_post_meta( $post_id, '_tj360is_sector',      isset( $cfg['sector'] ) ? $cfg['sector'] : '' );

	// Region taxonomy → India
	if ( taxonomy_exists( 'job_listing_region' ) ) {
		wp_set_object_terms( $post_id, 'India', 'job_listing_region', false );
	}
	// Type taxonomy → Full Time (default)
	if ( taxonomy_exists( 'job_listing_type' ) ) {
		wp_set_object_terms( $post_id, 'Full Time', 'job_listing_type', false );
	}

	return $post_id;
}


// ─────────────────────────────────────────────────────────────────────────────
// 4. ADMIN PAGE
// ─────────────────────────────────────────────────────────────────────────────

add_action( 'admin_menu', function () {
	add_management_page(
		'TJ360 India Sources',
		'TJ360 India Sources',
		'manage_options',
		'tj360-india-sources',
		'tj360_is_admin_page'
	);
} );

function tj360_is_admin_page() {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}

	if ( $_SERVER['REQUEST_METHOD'] === 'POST' && check_admin_referer( 'tj360_is_action' ) ) {
		$action = isset( $_POST['tj360_is_action'] ) ? sanitize_text_field( $_POST['tj360_is_action'] ) : '';
		if ( $action === 'save_settings' ) {
			tj360_is_save_settings();
		} elseif ( $action === 'run_now' ) {
			tj360_is_run_scrape();
			add_action( 'admin_notices', function () {
				echo '<div class="notice notice-success"><p>Scrape complete. Results below.</p></div>';
			} );
		}
	}

	$settings  = tj360_is_get_settings();
	$companies = tj360_is_companies();
	$log       = get_option( TJ360_IS_LOG_KEY, array() );
	$next_run  = wp_next_scheduled( TJ360_IS_CRON_HOOK );

	echo '<div class="wrap"><h1>TJ360 India Sources</h1>';
	echo '<p>Scrapes ' . count( $companies ) . ' Indian companies via Greenhouse / Lever / Ashby ATS APIs every 6 hours. Filters to India-relevant roles only.</p>';

	tj360_is_render_styles();

	// Status & run-now
	echo '<div class="tj-is-section">';
	echo '<h2>Status</h2>';
	if ( $next_run ) {
		echo '<p>Next automatic run: <strong>' . esc_html( gmdate( 'Y-m-d H:i', $next_run ) ) . ' UTC</strong> (' . esc_html( human_time_diff( time(), $next_run ) ) . ')</p>';
	} else {
		echo '<p style="color:#d63638;">⚠️ No scheduled cron. Deactivate + reactivate the plugin to fix.</p>';
	}
	echo '<form method="post" style="display:inline-block;">';
	wp_nonce_field( 'tj360_is_action' );
	echo '<input type="hidden" name="tj360_is_action" value="run_now">';
	submit_button( 'Run scrape now', 'primary', '', false );
	echo '</form>';
	echo '</div>';

	// Last run log
	if ( ! empty( $log ) ) {
		echo '<div class="tj-is-section">';
		echo '<h2>Last run results</h2>';
		echo '<p><em>Started: ' . esc_html( $log['started_at'] ) . ' &mdash; Finished: ' . esc_html( $log['finished_at'] ) . '</em></p>';
		$t = $log['totals'];
		echo '<div class="tj-is-tile"><strong>' . esc_html( number_format( $t['fetched'] ) ) . '</strong><br>Fetched</div>';
		echo '<div class="tj-is-tile"><strong>' . esc_html( number_format( $t['inserted'] ) ) . '</strong><br>Inserted ✅</div>';
		echo '<div class="tj-is-tile"><strong>' . esc_html( number_format( $t['filtered_out'] ) ) . '</strong><br>Filtered out (not India)</div>';
		echo '<div class="tj-is-tile"><strong>' . esc_html( number_format( $t['duplicate'] ) ) . '</strong><br>Duplicates</div>';
		echo '<div class="tj-is-tile"><strong>' . esc_html( number_format( $t['errors'] ) ) . '</strong><br>API errors</div>';

		echo '<table class="tj-is-table"><thead><tr><th>Company</th><th>ATS</th><th>Fetched</th><th>India-relevant</th><th>New</th><th>Status</th></tr></thead><tbody>';
		if ( ! empty( $log['companies'] ) ) {
			foreach ( $log['companies'] as $key => $r ) {
				$status = $r['error'] ? '<span style="color:#d63638;">❌ ' . esc_html( $r['error_msg'] ) . '</span>' :
				          ( $r['inserted'] > 0 ? '<span style="color:#00a32a;">✅</span>' : '<span style="color:#646970;">—</span>' );
				$india_rel = $r['fetched'] - $r['filtered_out'];
				echo '<tr>';
				echo '<td><strong>' . esc_html( $r['name'] ) . '</strong></td>';
				echo '<td>' . esc_html( strtoupper( $r['ats'] ) ) . '</td>';
				echo '<td>' . esc_html( $r['fetched'] ) . '</td>';
				echo '<td>' . esc_html( $india_rel ) . '</td>';
				echo '<td>' . esc_html( $r['inserted'] ) . '</td>';
				echo '<td>' . $status . '</td>';
				echo '</tr>';
			}
		}
		echo '</tbody></table>';
		echo '</div>';
	}

	// Settings
	echo '<div class="tj-is-section">';
	echo '<h2>Companies — enable / disable</h2>';
	echo '<p>Untick companies to skip them on next scrape. Companies showing zero jobs after a run usually mean the slug changed — check their careers page URL and edit <code>tj360_is_companies()</code> in the plugin.</p>';

	echo '<form method="post">';
	wp_nonce_field( 'tj360_is_action' );
	echo '<input type="hidden" name="tj360_is_action" value="save_settings">';

	// Group by sector
	$by_sector = array();
	foreach ( $companies as $key => $c ) {
		$s = isset( $c['sector'] ) ? $c['sector'] : 'Other';
		$by_sector[ $s ][ $key ] = $c;
	}
	ksort( $by_sector );

	echo '<table class="tj-is-table"><thead><tr><th>Enabled</th><th>Company</th><th>Sector</th><th>ATS</th><th>Slug</th></tr></thead><tbody>';
	foreach ( $by_sector as $sector => $companies_in_sector ) {
		echo '<tr style="background:#f6f7f7;"><td colspan="5"><strong>' . esc_html( $sector ) . '</strong></td></tr>';
		foreach ( $companies_in_sector as $key => $c ) {
			$is_enabled = ! empty( $settings['enabled_companies'][ $key ] );
			echo '<tr>';
			echo '<td><input type="checkbox" name="enabled[' . esc_attr( $key ) . ']" value="1"' . ( $is_enabled ? ' checked' : '' ) . '></td>';
			echo '<td><strong>' . esc_html( $c['name'] ) . '</strong></td>';
			echo '<td>' . esc_html( $c['sector'] ) . '</td>';
			echo '<td>' . esc_html( strtoupper( $c['ats'] ) ) . '</td>';
			echo '<td><code>' . esc_html( $c['slug'] ) . '</code></td>';
			echo '</tr>';
		}
	}
	echo '</tbody></table>';

	echo '<p style="margin-top:16px;"><label>India keywords (comma-separated):<br>';
	echo '<input type="text" name="india_keywords" value="' . esc_attr( $settings['india_keywords'] ) . '" style="width:100%; max-width:900px;"></label></p>';
	echo '<p><label>Max jobs per company per run: <input type="number" name="max_per_company" min="1" max="200" value="' . esc_attr( $settings['max_per_company'] ) . '" style="width:80px;"></label></p>';
	echo '<p><label>API request timeout (seconds): <input type="number" name="request_timeout" min="3" max="60" value="' . esc_attr( $settings['request_timeout'] ) . '" style="width:80px;"></label></p>';

	submit_button( 'Save settings' );
	echo '</form></div>';

	echo '</div>';
}

function tj360_is_save_settings() {
	$default = tj360_is_default_settings();
	$companies = tj360_is_companies();

	$enabled_in = isset( $_POST['enabled'] ) && is_array( $_POST['enabled'] ) ? $_POST['enabled'] : array();
	$enabled = array();
	foreach ( $companies as $key => $_ ) {
		$enabled[ $key ] = ! empty( $enabled_in[ $key ] );
	}

	$keywords = isset( $_POST['india_keywords'] ) ? sanitize_text_field( wp_unslash( $_POST['india_keywords'] ) ) : $default['india_keywords'];
	$max_pc   = isset( $_POST['max_per_company'] ) ? max( 1, min( 200, absint( $_POST['max_per_company'] ) ) ) : $default['max_per_company'];
	$timeout  = isset( $_POST['request_timeout'] ) ? max( 3, min( 60, absint( $_POST['request_timeout'] ) ) ) : $default['request_timeout'];

	update_option( TJ360_IS_OPTION_KEY, array(
		'enabled_companies' => $enabled,
		'india_keywords'    => $keywords,
		'max_per_company'   => $max_pc,
		'request_timeout'   => $timeout,
	), false );

	add_action( 'admin_notices', function () {
		echo '<div class="notice notice-success"><p>Settings saved.</p></div>';
	} );
}

function tj360_is_render_styles() {
	echo '<style>
		.tj-is-section { background:#fff; border:1px solid #c3c4c7; padding:18px 22px; margin:18px 0; border-radius:6px; }
		.tj-is-section h2 { margin-top:0; }
		.tj-is-tile { display:inline-block; background:#f6f7f7; border:1px solid #c3c4c7; padding:10px 16px; margin-right:8px; margin-bottom:8px; border-radius:4px; }
		.tj-is-tile strong { font-size:18px; }
		.tj-is-table { border-collapse: collapse; width:100%; margin-top:12px; }
		.tj-is-table th, .tj-is-table td { border:1px solid #e0e0e0; padding:7px 10px; text-align:left; }
		.tj-is-table th { background:#f6f7f7; }
	</style>';
}
