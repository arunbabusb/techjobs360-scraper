<?php
/**
 * TJ360 Free Job Feeds — runs inside WordPress on TechJobs360's own server.
 *
 * New jobs keep arriving even when GitHub Actions, Apify or Claude are not
 * available: every 4 hours the site's own scheduler (WP-Cron) runs each
 * source in turn, 10 minutes apart. Company career pages go first
 * (direct jobs); aggregator jobs use the employer's own apply link when they
 * give one, and the engine then learns that company's board for next time.
 *
 * Free sources, no API keys: Remotive, Remote OK, Arbeitnow, Jobicy,
 * Himalayas, Hacker News "Who is hiring?", and company career boards on
 * Greenhouse, Lever and Ashby (startup and VC-portfolio companies).
 *
 * Safety: off until the deploy workflow has dry-run every source and
 * confirmed the site still loads. Max 10 new jobs and 4 new logos per source
 * run, 45 seconds of work per run, 300 jobs per day.
 * Descriptions are stripped of inline styles, classes, images and scripts
 * so job pages keep the site's own CSS.
 *
 * Deployed as a Code Snippets snippet by deploy_free_feeds.py.
 * Placeholders __TJ360FF_RULES__ and __TJ360FF_COMPANIES__ are filled at deploy time.
 */
if ( ! defined( 'ABSPATH' ) ) { return; }
if ( ! defined( 'TJ360FF_VERSION' ) ) {
define( 'TJ360FF_VERSION', '1.5.0' );
define( 'TJ360FF_TIME_BUDGET', 45 ); // seconds of work per source run, then stop
define( 'TJ360FF_LOGOS_PER_RUN', 4 );
define( 'TJ360FF_PER_RUN', 10 );
define( 'TJ360FF_PER_DAY', 300 );
define( 'TJ360FF_WORLD_PER_DAY', 60 ); // jobs outside India per day, so India jobs are not buried on the home page
define( 'TJ360FF_INTERVAL', 4 * HOUR_IN_SECONDS );
define( 'TJ360FF_MAX_AGE_DAYS', 30 );
define( 'TJ360FF_COMPANIES_PER_RUN', 10 );
define( 'TJ360FF_COMPANIES_URL', 'https://raw.githubusercontent.com/arunbabusb/techjobs360-scraper/main/ats_companies.json' );

/* Run order each cycle: direct company boards first, then aggregators. */
function tj360ff_sources() {
	return array( 'ats', 'hn', 'himalayas', 'remoteok', 'remotive', 'jobicy', 'arbeitnow' );
}

/* If a link points at a Greenhouse, Lever or Ashby board, remember that company. */
function tj360ff_board_from_url( $url ) {
	if ( preg_match( '#^https?://(?:boards|job-boards)\.(?:eu\.)?greenhouse\.io/(?:embed/job_board\?for=)?([a-z0-9_-]+)#i', $url, $m ) ) { $ats = 'greenhouse'; }
	elseif ( preg_match( '#^https?://jobs\.(?:eu\.)?lever\.co/([a-z0-9_.-]+)#i', $url, $m ) ) { $ats = 'lever'; }
	elseif ( preg_match( '#^https?://jobs\.ashbyhq\.com/([a-z0-9_.%-]+)#i', $url, $m ) ) { $ats = 'ashby'; }
	else { return null; }
	$token = strtolower( rawurldecode( $m[1] ) );
	if ( in_array( $token, array( 'embed', 'jobs', 'api' ), true ) ) { return null; }
	return array( $ats, $token );
}

function tj360ff_learn_board( $url, $company = '' ) {
	$b = tj360ff_board_from_url( $url );
	if ( ! $b ) { return; }
	list( $ats, $token ) = $b;
	$learned = get_option( 'tj360ff_learned', array() );
	if ( ! is_array( $learned ) ) { $learned = array(); }
	$k = $ats . ':' . $token;
	$company = tj360ff_text( $company, 80 );
	if ( isset( $learned[ $k ] ) ) {
		if ( $company && $learned[ $k ]['name'] === $token ) { $learned[ $k ]['name'] = $company; update_option( 'tj360ff_learned', $learned, false ); }
		return;
	}
	$learned[ $k ] = array( 'ats' => $ats, 'token' => $token, 'name' => $company ? $company : $token );
	if ( count( $learned ) > 600 ) { $learned = array_slice( $learned, -600, null, true ); }
	update_option( 'tj360ff_learned', $learned, false );
}

function tj360ff_rules() {
	static $r = null;
	if ( null === $r ) {
		$r = json_decode( <<<'JSON'
__TJ360FF_RULES__
JSON
, true );
		if ( ! is_array( $r ) ) { $r = array( 'exclude' => array(), 'core' => array(), 'rules' => array() ); }
	}
	return $r;
}

function tj360ff_default_companies() {
	$d = json_decode( <<<'JSON'
__TJ360FF_COMPANIES__
JSON
, true );
	return is_array( $d ) ? $d : array();
}

/* ---------- helpers ---------- */

function tj360ff_log( $msg ) {
	$log = get_option( 'tj360ff_log', array() );
	if ( ! is_array( $log ) ) { $log = array(); }
	$log[] = gmdate( 'Y-m-d H:i' ) . ' ' . $msg;
	update_option( 'tj360ff_log', array_slice( $log, -80 ), false );
}

function tj360ff_get_json( $url, $timeout = 25 ) {
	$r = wp_remote_get( $url, array(
		'timeout'     => $timeout,
		'redirection' => 3,
		'user-agent'  => 'TechJobs360 job feed (+https://techjobs360.com)',
		'headers'     => array( 'Accept' => 'application/json' ),
	) );
	if ( is_wp_error( $r ) ) { tj360ff_log( 'HTTP error ' . $url . ': ' . $r->get_error_message() ); return null; }
	$code = (int) wp_remote_retrieve_response_code( $r );
	if ( 200 !== $code ) { tj360ff_log( 'HTTP ' . $code . ' for ' . $url ); return null; }
	$d = json_decode( wp_remote_retrieve_body( $r ), true );
	return is_array( $d ) ? $d : null;
}

function tj360ff_text( $s, $max = 140 ) {
	$s = html_entity_decode( wp_strip_all_tags( (string) $s ), ENT_QUOTES | ENT_HTML5, 'UTF-8' );
	$s = trim( preg_replace( '/\s+/u', ' ', $s ) );
	return function_exists( 'mb_substr' ) ? mb_substr( $s, 0, $max ) : substr( $s, 0, $max );
}

function tj360ff_ts( $v ) {
	if ( is_numeric( $v ) ) { $v = (float) $v; return (int) ( $v > 20000000000 ? $v / 1000 : $v ); }
	$t = strtotime( (string) $v );
	return $t ? $t : 0;
}

function tj360ff_norm_url( $u ) {
	$p = wp_parse_url( trim( (string) $u ) );
	if ( empty( $p['host'] ) ) { return strtolower( trim( (string) $u ) ); }
	$q = '';
	if ( ! empty( $p['query'] ) ) {
		parse_str( $p['query'], $qa );
		foreach ( array_keys( $qa ) as $k ) {
			if ( preg_match( '/^(utm_|ref|source|src|gh_src|lever-source|fbclid|gclid)/i', $k ) ) { unset( $qa[ $k ] ); }
		}
		ksort( $qa );
		$q = $qa ? '?' . http_build_query( $qa ) : '';
	}
	$path = isset( $p['path'] ) ? rtrim( $p['path'], '/' ) : '';
	return strtolower( preg_replace( '/^www\./', '', $p['host'] ) ) . $path . $q;
}

/* Returns a job category slug, or null if the role isn't one the site lists. */
function tj360ff_classify( $title ) {
	$r = tj360ff_rules();
	$t = ' ' . strtolower( preg_replace( '/[\s,\/\(\)\|\-–—:]+/u', ' ', (string) $title ) ) . ' ';
	foreach ( $r['exclude'] as $x ) { if ( false !== strpos( $t, $x ) ) { return null; } }
	foreach ( $r['core'] as $x ) { if ( false !== strpos( $t, $x ) ) { return 'core-engineering'; } }
	foreach ( $r['rules'] as $rule ) {
		foreach ( $rule[1] as $x ) { if ( false !== strpos( $t, $x ) ) { return $rule[0]; } }
	}
	return null;
}

/* Keep only plain structure so the site's CSS styles the description. */
function tj360ff_clean_html( $h ) {
	$h = (string) $h;
	if ( false === strpos( $h, '<' ) && false !== strpos( $h, '&lt;' ) ) {
		$h = html_entity_decode( $h, ENT_QUOTES | ENT_HTML5, 'UTF-8' ); // Greenhouse sends escaped HTML
	}
	$h = preg_replace( '#<(script|style|iframe|form|object|svg|video|audio|noscript|head)\b[^>]*>.*?</\1>#is', '', $h );
	$h = preg_replace( '#<h[12]\b[^>]*>#i', '<h3>', $h );
	$h = preg_replace( '#</h[12]>#i', '</h3>', $h );
	$h = preg_replace( '#<br\s*/?>#i', "\n", $h );
	$h = preg_replace( '#</?(div|section|article|header|footer|table|tbody|thead|tr|td|th)\b[^>]*>#i', "\n", $h );
	$h = wp_kses( $h, array(
		'p' => array(), 'br' => array(), 'ul' => array(), 'ol' => array(), 'li' => array(),
		'strong' => array(), 'b' => array(), 'em' => array(), 'i' => array(),
		'h3' => array(), 'h4' => array(), 'blockquote' => array(),
		'a' => array( 'href' => true ),
	) );
	$h = preg_replace( '#<a\s+href=#i', '<a rel="nofollow noopener" target="_blank" href=', $h );
	$h = preg_replace( "/\n{3,}/", "\n\n", trim( $h ) );
	$h = wpautop( $h );
	$h = preg_replace( '#<p>\s*</p>#', '', $h );
	if ( strlen( trim( wp_strip_all_tags( $h ) ) ) < 40 ) {
		$h .= '<p>See the full job description on the employer\'s page using the Apply button.</p>';
	}
	return $h;
}

/* ---------- sources ---------- */

function tj360ff_fetch_remotive() {
	$d = tj360ff_get_json( 'https://remotive.com/api/remote-jobs?limit=150' );
	$out = array();
	foreach ( (array) ( isset( $d['jobs'] ) ? $d['jobs'] : array() ) as $j ) {
		$out[] = array(
			'title' => isset( $j['title'] ) ? $j['title'] : '', 'company' => isset( $j['company_name'] ) ? $j['company_name'] : '',
			'location' => ! empty( $j['candidate_required_location'] ) ? 'Remote (' . $j['candidate_required_location'] . ')' : 'Remote',
			'url' => isset( $j['url'] ) ? $j['url'] : '', 'remote' => 1, 'html' => isset( $j['description'] ) ? $j['description'] : '',
			'ts' => tj360ff_ts( isset( $j['publication_date'] ) ? $j['publication_date'] : '' ), 'logo' => isset( $j['company_logo'] ) ? $j['company_logo'] : '',
			'source_name' => 'Remotive', 'source_link' => isset( $j['url'] ) ? $j['url'] : 'https://remotive.com',
		);
	}
	return $out;
}

function tj360ff_fetch_remoteok() {
	$d = tj360ff_get_json( 'https://remoteok.com/api' );
	$out = array();
	foreach ( (array) $d as $j ) {
		if ( ! is_array( $j ) || empty( $j['position'] ) || empty( $j['url'] ) ) { continue; }
		$apply = ( ! empty( $j['apply_url'] ) && preg_match( '#^https?://#i', $j['apply_url'] ) && false === stripos( $j['apply_url'], 'remoteok.com' ) ) ? $j['apply_url'] : '';
		$out[] = array(
			'title' => $j['position'], 'company' => isset( $j['company'] ) ? $j['company'] : '',
			'location' => ! empty( $j['location'] ) ? 'Remote (' . $j['location'] . ')' : 'Remote',
			'url' => $apply ? $apply : $j['url'], 'direct' => $apply ? 1 : 0, 'remote' => 1, 'html' => isset( $j['description'] ) ? $j['description'] : '',
			'ts' => tj360ff_ts( isset( $j['epoch'] ) ? $j['epoch'] : ( isset( $j['date'] ) ? $j['date'] : '' ) ),
			'logo' => ! empty( $j['company_logo'] ) ? $j['company_logo'] : ( isset( $j['logo'] ) ? $j['logo'] : '' ),
			'source_name' => 'Remote OK', 'source_link' => $j['url'],
		);
	}
	return $out;
}

function tj360ff_fetch_arbeitnow() {
	$d = tj360ff_get_json( 'https://www.arbeitnow.com/api/job-board-api' );
	$out = array();
	foreach ( (array) ( isset( $d['data'] ) ? $d['data'] : array() ) as $j ) {
		$remote = ! empty( $j['remote'] );
		$out[] = array(
			'title' => isset( $j['title'] ) ? $j['title'] : '', 'company' => isset( $j['company_name'] ) ? $j['company_name'] : '',
			'location' => trim( ( isset( $j['location'] ) ? $j['location'] : '' ) . ( $remote ? ' (Remote)' : '' ) ),
			'url' => isset( $j['url'] ) ? $j['url'] : '', 'remote' => $remote ? 1 : 0, 'html' => isset( $j['description'] ) ? $j['description'] : '',
			'ts' => tj360ff_ts( isset( $j['created_at'] ) ? $j['created_at'] : '' ), 'logo' => '',
			'source_name' => 'Arbeitnow', 'source_link' => 'https://www.arbeitnow.com',
		);
	}
	return $out;
}

function tj360ff_fetch_jobicy() {
	$d = tj360ff_get_json( 'https://jobicy.com/api/v2/remote-jobs?count=50' );
	$out = array();
	foreach ( (array) ( isset( $d['jobs'] ) ? $d['jobs'] : array() ) as $j ) {
		$out[] = array(
			'title' => isset( $j['jobTitle'] ) ? $j['jobTitle'] : '', 'company' => isset( $j['companyName'] ) ? $j['companyName'] : '',
			'location' => ! empty( $j['jobGeo'] ) ? 'Remote (' . $j['jobGeo'] . ')' : 'Remote',
			'url' => isset( $j['url'] ) ? $j['url'] : '', 'remote' => 1, 'html' => isset( $j['jobDescription'] ) ? $j['jobDescription'] : '',
			'ts' => tj360ff_ts( isset( $j['pubDate'] ) ? $j['pubDate'] : '' ), 'logo' => isset( $j['companyLogo'] ) ? $j['companyLogo'] : '',
			'source_name' => 'Jobicy', 'source_link' => isset( $j['url'] ) ? $j['url'] : 'https://jobicy.com',
		);
	}
	return $out;
}

function tj360ff_fetch_himalayas() {
	$out = array();
	for ( $offset = 0; $offset < 60; $offset += 20 ) {
		$d = tj360ff_get_json( 'https://himalayas.app/jobs/api?limit=20&offset=' . $offset );
		$jobs = isset( $d['jobs'] ) ? (array) $d['jobs'] : array();
		foreach ( $jobs as $j ) {
			// Himalayas lists every country a remote role will hire in. Keeping
			// only the first three (to 15 Dec 2026) made a role open to twenty
			// countries look restricted to three, which is worse than saying
			// nothing. Keep up to eight and say plainly how many were left out.
			$lr  = ! empty( $j['locationRestrictions'] ) ? array_values( (array) $j['locationRestrictions'] ) : array();
			$loc = '';
			if ( $lr ) {
				$shown = array_slice( $lr, 0, 8 );
				$loc   = implode( ', ', $shown );
				if ( count( $lr ) > count( $shown ) ) {
					$loc .= ' and ' . ( count( $lr ) - count( $shown ) ) . ' more';
				}
			}
			$url = ! empty( $j['applicationLink'] ) ? $j['applicationLink'] : ( isset( $j['guid'] ) ? $j['guid'] : '' );
			$out[] = array(
				'title' => isset( $j['title'] ) ? $j['title'] : '', 'company' => isset( $j['companyName'] ) ? $j['companyName'] : '',
				'location' => $loc ? 'Remote (' . $loc . ')' : 'Remote', 'url' => $url, 'direct' => empty( $j['applicationLink'] ) ? 0 : 1, 'remote' => 1,
				'html' => isset( $j['description'] ) ? $j['description'] : '', 'ts' => tj360ff_ts( isset( $j['pubDate'] ) ? $j['pubDate'] : '' ),
				'logo' => isset( $j['companyLogo'] ) ? $j['companyLogo'] : '',
				'source_name' => 'Himalayas', 'source_link' => isset( $j['guid'] ) ? $j['guid'] : 'https://himalayas.app/jobs',
			);
		}
		if ( count( $jobs ) < 20 ) { break; }
	}
	return $out;
}

/* Parse one "Who is hiring?" comment: "Company | Role | Location | ..." */
function tj360ff_parse_hn_comment( $text ) {
	$first = preg_split( '#<p>#i', (string) $text );
	$first = tj360ff_text( $first[0], 400 );
	$parts = array_values( array_filter( array_map( 'trim', explode( '|', $first ) ) ) );
	if ( count( $parts ) < 2 || strlen( $parts[0] ) > 60 ) { return null; }
	$role = ''; $loc = '';
	foreach ( array_slice( $parts, 1 ) as $p ) {
		if ( '' === $role && strlen( $p ) <= 120 && tj360ff_classify( $p ) ) { $role = $p; continue; }
		if ( '' === $loc && preg_match( '/remote|onsite|on-site|hybrid|new york|nyc|san francisco|\bsf\b|london|berlin|bangalore|bengaluru|toronto|seattle|austin|boston|paris|amsterdam|singapore|india|usa|\bus\b|\buk\b|europe|emea/i', $p ) ) { $loc = $p; }
	}
	if ( '' === $role ) { return null; }
	$apply = '';
	if ( preg_match_all( '#href="([^"]+)"#i', (string) $text, $m ) ) {
		foreach ( $m[1] as $h ) {
			$h = html_entity_decode( $h, ENT_QUOTES );
			if ( preg_match( '#greenhouse\.io|lever\.co|ashbyhq\.com|workable\.com|/careers|/jobs|apply#i', $h ) ) { $apply = $h; break; }
		}
	}
	return array( 'company' => $parts[0], 'title' => $role, 'location' => $loc,
		'remote' => false !== stripos( $first, 'remote' ) ? 1 : 0, 'apply' => $apply );
}

function tj360ff_fetch_hn() {
	$thread = get_option( 'tj360ff_hn_thread', array() );
	if ( empty( $thread['id'] ) || time() - ( isset( $thread['checked'] ) ? $thread['checked'] : 0 ) > DAY_IN_SECONDS ) {
		$s = tj360ff_get_json( 'https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=10' );
		foreach ( (array) ( isset( $s['hits'] ) ? $s['hits'] : array() ) as $h ) {
			if ( isset( $h['title'] ) && false !== stripos( $h['title'], 'who is hiring' ) ) {
				$thread = array( 'id' => $h['objectID'], 'checked' => time() );
				break;
			}
		}
		$thread['checked'] = time();
		update_option( 'tj360ff_hn_thread', $thread, false );
	}
	if ( empty( $thread['id'] ) ) { return array(); }
	$t = tj360ff_get_json( 'https://hn.algolia.com/api/v1/items/' . intval( $thread['id'] ), 45 );
	$out = array();
	foreach ( (array) ( isset( $t['children'] ) ? $t['children'] : array() ) as $c ) {
		if ( empty( $c['text'] ) || empty( $c['id'] ) ) { continue; }
		$p = tj360ff_parse_hn_comment( $c['text'] );
		if ( ! $p ) { continue; }
		$hn = 'https://news.ycombinator.com/item?id=' . intval( $c['id'] );
		$out[] = array(
			'title' => $p['title'], 'company' => $p['company'], 'location' => $p['location'],
			'url' => $p['apply'] ? $p['apply'] : $hn, 'direct' => $p['apply'] ? 1 : 0, 'remote' => $p['remote'], 'html' => $c['text'],
			'ts' => tj360ff_ts( isset( $c['created_at_i'] ) ? $c['created_at_i'] : 0 ), 'logo' => '',
			'source_name' => 'Hacker News: Who is hiring?', 'source_link' => $hn,
		);
	}
	return array_reverse( $out ); // newest first
}

/* Company list: refreshed daily from the public repo, else the built-in copy. */
function tj360ff_companies() {
	$c = get_option( 'tj360ff_companies', array() );
	if ( empty( $c['list'] ) || time() - ( isset( $c['ts'] ) ? $c['ts'] : 0 ) > DAY_IN_SECONDS ) {
		$d = tj360ff_get_json( TJ360FF_COMPANIES_URL );
		$list = array();
		foreach ( (array) $d as $x ) {
			if ( is_array( $x ) && ! empty( $x['token'] ) && isset( $x['ats'] ) && in_array( $x['ats'], array( 'greenhouse', 'lever', 'ashby' ), true ) ) {
				$list[] = array( 'ats' => $x['ats'], 'token' => $x['token'], 'name' => isset( $x['name'] ) ? $x['name'] : $x['token'] );
			}
		}
		if ( count( $list ) < 5 ) { $list = ! empty( $c['list'] ) ? $c['list'] : tj360ff_default_companies(); }
		$c = array( 'list' => $list, 'ts' => time() );
		update_option( 'tj360ff_companies', $c, false );
	}
	$list = $c['list'];
	$have = array();
	foreach ( $list as $x ) { $have[ $x['ats'] . ':' . strtolower( $x['token'] ) ] = 1; }
	foreach ( (array) get_option( 'tj360ff_learned', array() ) as $k => $x ) { if ( ! isset( $have[ $k ] ) ) { $list[] = $x; } }
	return $list;
}

function tj360ff_company_name( $co, $fallback ) {
	// Some boards give an internal name ("Canonical_Managed_Posts"); use the board's own name then.
	if ( $fallback && ! preg_match( '/^[A-Za-z0-9]+(_[A-Za-z0-9]+)+$/', $fallback ) ) { return $fallback; }
	return ucwords( str_replace( array( '-', '_' ), ' ', $co['name'] ) );
}

/* Tidy a company name that came through as an internal id ("Canonical_Managed_Posts" -> "Canonical"). */
function tj360ff_clean_company( $s ) {
	$s = (string) $s;
	if ( ! preg_match( '/^[A-Za-z0-9]+(_[A-Za-z0-9]+)+$/', $s ) ) { return $s; }
	$s = preg_replace( '/_(managed_posts|managed|posts|careers|jobs)$/i', '', $s );
	return ucwords( str_replace( '_', ' ', $s ) );
}

/* Jobs in India (or open to India) stay in their tech category; everything else,
   on-site abroad or remote for another country, goes to Worldwide Remote Jobs
   with its real location shown (Arun, 30 Nov 2026). */
function tj360ff_is_india( $loc ) {
	return (bool) preg_match( '/\\bindia\\b|\bind\b|bengaluru|bangalore|hyderabad|pune|chennai|mumbai|delhi|gurgaon|gurugram|noida|kolkata|ahmedabad|kochi|cochin|coimbatore|jaipur|trivandrum|thiruvananthapuram|indore|chandigarh|mysore|mysuru|nagpur|vadodara|bhubaneswar|visakhapatnam/i', (string) $loc );
}
function tj360ff_worldwide_term() {
	return tj360ff_term( 'worldwide-remote-jobs', 'job_listing_category' );
}

function tj360ff_fetch_ats() {
	$list = tj360ff_companies();
	if ( ! $list ) { return array(); }
	$i   = (int) get_option( 'tj360ff_ats_cursor', 0 ) % count( $list );
	update_option( 'tj360ff_ats_cursor', ( $i + TJ360FF_COMPANIES_PER_RUN ) % count( $list ), false );
	$out = array();
	for ( $k = 0; $k < min( TJ360FF_COMPANIES_PER_RUN, count( $list ) ); $k++ ) {
		$co = $list[ ( $i + $k ) % count( $list ) ];
		$t  = rawurlencode( $co['token'] );
		if ( 'greenhouse' === $co['ats'] ) {
			$d = tj360ff_get_json( 'https://boards-api.greenhouse.io/v1/boards/' . $t . '/jobs', 30 ); // titles only: light on the server
			foreach ( (array) ( isset( $d['jobs'] ) ? $d['jobs'] : array() ) as $j ) {
				$loc = isset( $j['location']['name'] ) ? $j['location']['name'] : '';
				$out[] = array( 'title' => isset( $j['title'] ) ? $j['title'] : '', 'company' => tj360ff_company_name( $co, isset( $j['company_name'] ) ? $j['company_name'] : '' ),
					'location' => $loc, 'url' => isset( $j['absolute_url'] ) ? $j['absolute_url'] : '', 'remote' => false !== stripos( $loc, 'remote' ) ? 1 : 0,
					'html' => '', 'html_url' => 'https://boards-api.greenhouse.io/v1/boards/' . $t . '/jobs/' . ( isset( $j['id'] ) ? intval( $j['id'] ) : 0 ), 'ts' => tj360ff_ts( ! empty( $j['first_published'] ) ? $j['first_published'] : ( isset( $j['updated_at'] ) ? $j['updated_at'] : '' ) ),
					'logo' => '', 'direct' => 1, 'board' => array( $co['ats'], $co['token'] ), 'source_name' => 'company careers page', 'source_link' => isset( $j['absolute_url'] ) ? $j['absolute_url'] : '' );
			}
		} elseif ( 'lever' === $co['ats'] ) {
			$d = tj360ff_get_json( 'https://api.lever.co/v0/postings/' . $t . '?mode=json', 30 );
			foreach ( (array) $d as $j ) {
				if ( ! is_array( $j ) || empty( $j['text'] ) ) { continue; }
				$loc = isset( $j['categories']['location'] ) ? $j['categories']['location'] : '';
				$remote = ( isset( $j['workplaceType'] ) && 'remote' === $j['workplaceType'] ) || false !== stripos( $loc, 'remote' );
				$html = ( isset( $j['description'] ) ? $j['description'] : '' );
				foreach ( (array) ( isset( $j['lists'] ) ? $j['lists'] : array() ) as $l ) {
					$html .= '<h3>' . esc_html( isset( $l['text'] ) ? $l['text'] : '' ) . '</h3><ul>' . ( isset( $l['content'] ) ? $l['content'] : '' ) . '</ul>';
				}
				$out[] = array( 'title' => $j['text'], 'company' => tj360ff_company_name( $co, '' ), 'location' => $loc,
					'url' => isset( $j['hostedUrl'] ) ? $j['hostedUrl'] : '', 'remote' => $remote ? 1 : 0, 'html' => $html,
					'ts' => tj360ff_ts( isset( $j['createdAt'] ) ? $j['createdAt'] : 0 ), 'logo' => '', 'direct' => 1, 'board' => array( $co['ats'], $co['token'] ),
					'source_name' => 'company careers page', 'source_link' => isset( $j['hostedUrl'] ) ? $j['hostedUrl'] : '' );
			}
		} elseif ( 'ashby' === $co['ats'] ) {
			$d = tj360ff_get_json( 'https://api.ashbyhq.com/posting-api/job-board/' . $t, 30 );
			foreach ( (array) ( isset( $d['jobs'] ) ? $d['jobs'] : array() ) as $j ) {
				if ( isset( $j['isListed'] ) && ! $j['isListed'] ) { continue; }
				$out[] = array( 'title' => isset( $j['title'] ) ? $j['title'] : '', 'company' => tj360ff_company_name( $co, '' ),
					'location' => isset( $j['location'] ) ? $j['location'] : '', 'url' => ! empty( $j['jobUrl'] ) ? $j['jobUrl'] : ( isset( $j['applyUrl'] ) ? $j['applyUrl'] : '' ),
					'remote' => ! empty( $j['isRemote'] ) ? 1 : 0, 'html' => isset( $j['descriptionHtml'] ) ? $j['descriptionHtml'] : '',
					'ts' => tj360ff_ts( isset( $j['publishedAt'] ) ? $j['publishedAt'] : '' ), 'logo' => '', 'direct' => 1, 'board' => array( $co['ats'], $co['token'] ),
					'source_name' => 'company careers page', 'source_link' => isset( $j['jobUrl'] ) ? $j['jobUrl'] : '' );
			}
		}
	}
	usort( $out, function ( $a, $b ) { return $b['ts'] - $a['ts']; } ); // newest first
	return $out;
}

/* ---------- saving ---------- */

function tj360ff_exists( $key, $url, $nurl, $title, $company ) {
	global $wpdb;
	$id = $wpdb->get_var( $wpdb->prepare(
		"SELECT post_id FROM {$wpdb->postmeta} WHERE (meta_key = '_tj360_key' AND meta_value = %s) OR (meta_key = '_tj360_src_url' AND meta_value = %s) OR (meta_key = '_application' AND meta_value = %s) LIMIT 1",
		$key, $nurl, $url ) );
	if ( $id ) { return true; }
	$id = $wpdb->get_var( $wpdb->prepare(
		"SELECT p.ID FROM {$wpdb->posts} p JOIN {$wpdb->postmeta} m ON m.post_id = p.ID AND m.meta_key = '_company_name'
		 WHERE p.post_type = 'job_listing' AND p.post_status IN ('publish','expired','pending','draft') AND p.post_title = %s AND m.meta_value = %s LIMIT 1",
		$title, $company ) );
	return (bool) $id;
}

function tj360ff_term( $slug, $tax ) {
	$t = get_term_by( 'slug', $slug, $tax );
	return $t ? (int) $t->term_id : 0;
}

function tj360ff_author() {
	$u = get_users( array( 'role' => 'administrator', 'number' => 1, 'fields' => 'ID', 'orderby' => 'ID' ) );
	return $u ? (int) $u[0] : 1;
}

/* ---------- logos: same system as real_logos.py and the job-card snippet ----------
 * One 256x256 PNG per company, logo centred on white, saved in the media
 * library as tj360-logo-<key> (key = company name, lowercase letters and
 * digits). Job cards look logos up by that name; featured images are left
 * for the 1200px Google Discover cards. Never guessed from a company name. */

function tj360ff_logo_key( $company ) {
	return preg_replace( '/[^a-z0-9]+/', '', strtolower( html_entity_decode( (string) $company, ENT_QUOTES, 'UTF-8' ) ) );
}

function tj360ff_board_logo_url( $ats, $token ) {
	static $cache = array();
	$k = $ats . ':' . $token;
	if ( isset( $cache[ $k ] ) ) { return $cache[ $k ]; }
	$t = rawurlencode( $token );
	$url = 'ashby' === $ats ? 'https://jobs.ashbyhq.com/' . $t : ( 'lever' === $ats ? 'https://jobs.lever.co/' . $t : 'https://boards.greenhouse.io/' . $t );
	$r = wp_remote_get( $url, array( 'timeout' => 15, 'user-agent' => 'Mozilla/5.0 (compatible; TechJobs360 logo check)' ) );
	$page = is_wp_error( $r ) ? '' : (string) wp_remote_retrieve_body( $r );
	$logo = '';
	if ( 'ashby' === $ats && preg_match( '#"logoSquareImageUrl"\s*:\s*"(https:[^"]+)"#', $page, $m ) ) {
		$logo = (string) json_decode( '"' . $m[1] . '"' );
	} elseif ( 'lever' === $ats && preg_match( '#src="(https://lever-client-logos[^"]+)"#', $page, $m ) ) {
		$logo = html_entity_decode( $m[1], ENT_QUOTES );
	} elseif ( 'greenhouse' === $ats && preg_match( '#src="(https://[^"]*greenhouse\.io/external_greenhouse_job_boards/logos/[^"]+)"#', $page, $m ) ) {
		$logo = html_entity_decode( $m[1], ENT_QUOTES );
	}
	return $cache[ $k ] = $logo;
}

/* Raw image -> 256x256 PNG, logo trimmed and centred on white; null if unusable. */
function tj360ff_square_png( $bytes ) {
	if ( ! function_exists( 'imagecreatefromstring' ) ) { return null; }
	$src = @imagecreatefromstring( (string) $bytes );
	if ( ! $src ) { return null; }
	$w = imagesx( $src ); $h = imagesy( $src );
	if ( max( $w, $h ) < 64 ) { imagedestroy( $src ); return null; }
	if ( max( $w, $h ) > 512 ) { // shrink first so the margin scan stays quick
		$r = 512 / max( $w, $h ); $nw = max( 1, (int) round( $w * $r ) ); $nh = max( 1, (int) round( $h * $r ) );
		$tmp = imagecreatetruecolor( $nw, $nh );
		imagealphablending( $tmp, false ); imagesavealpha( $tmp, true );
		imagefill( $tmp, 0, 0, imagecolorallocatealpha( $tmp, 0, 0, 0, 127 ) );
		imagecopyresampled( $tmp, $src, 0, 0, 0, 0, $nw, $nh, $w, $h );
		imagedestroy( $src ); $src = $tmp; $w = $nw; $h = $nh;
	}
	$im = imagecreatetruecolor( $w, $h );
	imagefill( $im, 0, 0, imagecolorallocate( $im, 255, 255, 255 ) );
	imagealphablending( $im, true );
	imagecopy( $im, $src, 0, 0, 0, 0, $w, $h );
	imagedestroy( $src );
	$minx = $w; $miny = $h; $maxx = -1; $maxy = -1;
	for ( $y = 0; $y < $h; $y++ ) {
		for ( $x = 0; $x < $w; $x++ ) {
			$c = imagecolorat( $im, $x, $y );
			if ( 765 - ( ( $c >> 16 ) & 255 ) - ( ( $c >> 8 ) & 255 ) - ( $c & 255 ) > 48 ) {
				if ( $x < $minx ) { $minx = $x; } if ( $x > $maxx ) { $maxx = $x; }
				if ( $y < $miny ) { $miny = $y; } if ( $y > $maxy ) { $maxy = $y; }
			}
		}
	}
	if ( $maxx < 0 ) { imagedestroy( $im ); return null; } // white mark that vanishes on white
	$cw = $maxx - $minx + 1; $ch = $maxy - $miny + 1;
	$scale = 256 / ( max( $cw, $ch ) * 1.2 );
	$dw = max( 1, (int) round( $cw * $scale ) ); $dh = max( 1, (int) round( $ch * $scale ) );
	$out = imagecreatetruecolor( 256, 256 );
	imagefill( $out, 0, 0, imagecolorallocate( $out, 255, 255, 255 ) );
	imagecopyresampled( $out, $im, (int) ( ( 256 - $dw ) / 2 ), (int) ( ( 256 - $dh ) / 2 ), $minx, $miny, $dw, $dh, $cw, $ch );
	imagedestroy( $im );
	ob_start(); imagepng( $out, null, 9 ); $png = ob_get_clean();
	imagedestroy( $out );
	return $png ? $png : null;
}

function tj360ff_ensure_logo( $company, $urls ) {
	static $seen = array(), $made = 0;
	$key = tj360ff_logo_key( $company );
	if ( '' === $key || isset( $seen[ $key ] ) ) { return; }
	$seen[ $key ] = 1;
	global $wpdb;
	if ( $wpdb->get_var( $wpdb->prepare( "SELECT ID FROM {$wpdb->posts} WHERE post_type = 'attachment' AND post_name = %s LIMIT 1", 'tj360-logo-' . $key ) ) ) { return; }
	$miss = get_option( 'tj360ff_logo_miss', array() );
	if ( ! is_array( $miss ) ) { $miss = array(); }
	if ( isset( $miss[ $key ] ) && $miss[ $key ] > time() - 7 * DAY_IN_SECONDS ) { return; }
	if ( $made >= TJ360FF_LOGOS_PER_RUN ) { return; }
	foreach ( array_map( 'unserialize', array_unique( array_map( 'serialize', array_filter( (array) $urls ) ) ) ) as $u ) {
		if ( is_array( $u ) ) { $u = tj360ff_board_logo_url( $u[0], $u[1] ); }
		if ( ! $u || ! preg_match( '#^https://#i', $u ) ) { continue; }
		$r = wp_remote_get( $u, array( 'timeout' => 15, 'limit_response_size' => 3 * 1024 * 1024, 'user-agent' => 'Mozilla/5.0 (compatible; TechJobs360 logo check)' ) );
		if ( is_wp_error( $r ) || 200 !== (int) wp_remote_retrieve_response_code( $r ) ) { continue; }
		$png = tj360ff_square_png( wp_remote_retrieve_body( $r ) );
		if ( ! $png ) { continue; }
		$up = wp_upload_bits( 'tj360-logo-' . $key . '.png', null, $png );
		if ( ! empty( $up['error'] ) ) { tj360ff_log( 'Logo upload failed for ' . $company . ': ' . $up['error'] ); return; }
		$att = wp_insert_attachment( array( 'post_mime_type' => 'image/png', 'post_title' => $company . ' logo',
			'post_name' => 'tj360-logo-' . $key, 'post_status' => 'inherit', 'post_content' => '' ), $up['file'] );
		if ( is_wp_error( $att ) || ! $att ) { return; }
		$dir = wp_upload_dir();
		$rel = ltrim( str_replace( wp_normalize_path( $dir['basedir'] ), '', wp_normalize_path( $up['file'] ) ), '/' );
		wp_update_attachment_metadata( $att, array( 'width' => 256, 'height' => 256, 'file' => $rel, 'sizes' => array() ) );
		update_post_meta( $att, '_wp_attachment_image_alt', $company . ' logo' );
		$made++;
		return;
	}
	$miss[ $key ] = time();
	if ( count( $miss ) > 3000 ) { $miss = array_slice( $miss, -2500, null, true ); }
	update_option( 'tj360ff_logo_miss', $miss, false );
}

/* Tell Bing, Yandex and other IndexNow engines about new job pages. */
function tj360ff_indexnow( $urls ) {
	if ( ! $urls ) { return; }
	$key = (string) get_option( 'rank_math_indexnow_api_key', '' );
	$rm  = get_option( 'rank-math-options-instant-indexing' );
	if ( ! $key && is_array( $rm ) && ! empty( $rm['indexnow_api_key'] ) ) { $key = $rm['indexnow_api_key']; }
	if ( ! $key ) { $key = '45d7b3c29f8e4a1b8c2d6e7f0a9b3c4d'; }
	$r = wp_remote_post( 'https://api.indexnow.org/indexnow', array( 'timeout' => 15,
		'headers' => array( 'Content-Type' => 'application/json; charset=utf-8' ),
		'body' => wp_json_encode( array( 'host' => wp_parse_url( home_url(), PHP_URL_HOST ), 'key' => $key, 'urlList' => array_values( $urls ) ) ) ) );
	tj360ff_log( 'IndexNow ' . count( $urls ) . ' URLs: ' . ( is_wp_error( $r ) ? $r->get_error_message() : wp_remote_retrieve_response_code( $r ) ) );
}

function tj360ff_save( $j, $dry ) {
	$title   = tj360ff_text( $j['title'], 140 );
	$company = tj360ff_text( tj360ff_clean_company( $j['company'] ), 80 );
	$url     = trim( (string) $j['url'] );
	if ( '' === $title || '' === $company || ! preg_match( '#^https?://#i', $url ) ) { return 'skip:missing'; }
	if ( $j['ts'] && $j['ts'] < time() - TJ360FF_MAX_AGE_DAYS * DAY_IN_SECONDS ) { return 'skip:old'; }
	$cat = tj360ff_classify( $title );
	if ( ! $cat ) { return 'skip:not-tech'; }
	$key  = md5( strtolower( $title . '|' . $company ) );
	$nurl = tj360ff_norm_url( $url );
	if ( tj360ff_exists( $key, $url, $nurl, $title, $company ) ) { return 'skip:already-listed'; }
	$india = tj360ff_is_india( $j['location'] );
	$wd = get_option( 'tj360ff_world_day', array() );
	if ( ! is_array( $wd ) || ( isset( $wd['d'] ) ? $wd['d'] : '' ) !== gmdate( 'Ymd' ) ) { $wd = array( 'd' => gmdate( 'Ymd' ), 'n' => 0 ); }
	if ( ! $india && $wd['n'] >= TJ360FF_WORLD_PER_DAY ) { return 'skip:worldwide-daily-cap'; }
	if ( $dry ) { return 'new'; }

	if ( '' === trim( (string) $j['html'] ) && ! empty( $j['html_url'] ) ) { // description fetched only for jobs being added
		$d = tj360ff_get_json( $j['html_url'], 20 );
		$j['html'] = isset( $d['content'] ) ? $d['content'] : '';
	}
	$html  = tj360ff_clean_html( $j['html'] );
	$html .= '<p>Source: <a rel="nofollow noopener" target="_blank" href="' . esc_url( $j['source_link'] ? $j['source_link'] : $url ) . '">' . esc_html( $j['source_name'] ) . '</a></p>';
	$posted = ( $j['ts'] && $j['ts'] < time() && $j['ts'] > time() - TJ360FF_MAX_AGE_DAYS * DAY_IN_SECONDS ) ? $j['ts'] : time();
	$id = wp_insert_post( array(
		'post_date_gmt' => gmdate( 'Y-m-d H:i:s', $posted ), 'post_date' => get_date_from_gmt( gmdate( 'Y-m-d H:i:s', $posted ) ),
		'post_type' => 'job_listing', 'post_status' => 'publish', 'post_title' => $title,
		'post_content' => $html, 'post_author' => tj360ff_author(),
	), true );
	if ( is_wp_error( $id ) ) { return 'error:' . $id->get_error_message(); }
	$loc = tj360ff_text( $j['location'] ? $j['location'] : ( $j['remote'] ? 'Remote' : 'Location not stated' ), 100 );
	update_post_meta( $id, '_company_name', $company );
	update_post_meta( $id, '_job_location', $loc );
	update_post_meta( $id, '_application', $url );
	update_post_meta( $id, '_remote_position', $j['remote'] ? 1 : 0 );
	update_post_meta( $id, '_filled', 0 );
	update_post_meta( $id, '_featured', 0 );
	update_post_meta( $id, '_job_expires', gmdate( 'Y-m-d', time() + TJ360FF_MAX_AGE_DAYS * DAY_IN_SECONDS ) );
	update_post_meta( $id, '_tj360_key', $key );
	update_post_meta( $id, '_tj360_src_url', $nurl );
	update_post_meta( $id, '_tj360_source', $j['source_name'] );
	$c = tj360ff_is_india( $loc ) ? tj360ff_term( $cat, 'job_listing_category' ) : tj360ff_worldwide_term();
	if ( ! $c ) { $c = tj360ff_term( $cat, 'job_listing_category' ); }
	if ( ! $c ) { $c = tj360ff_term( 'software-engineering', 'job_listing_category' ); }
	if ( $c ) { wp_set_object_terms( $id, array( $c ), 'job_listing_category' ); }
	$type = preg_match( '/\bintern(ship)?\b/i', $title ) ? 'internship' : ( preg_match( '/\b(contract|freelance)\b/i', $title ) ? 'freelance' : 'full-time' );
	$tt = tj360ff_term( $type, 'job_listing_type' );
	if ( $tt ) { wp_set_object_terms( $id, array( $tt ), 'job_listing_type' ); }
	$board = ! empty( $j['board'] ) ? $j['board'] : tj360ff_board_from_url( $url );
	$logos = array();
	if ( $board && 'ashby' === $board[0] ) { $logos[] = $board; }
	if ( ! empty( $j['logo'] ) ) { $logos[] = $j['logo']; }
	if ( $board && 'ashby' !== $board[0] ) { $logos[] = $board; }
	tj360ff_ensure_logo( $company, $logos );
	if ( ! $india ) { $wd['n']++; update_option( 'tj360ff_world_day', $wd, false ); }
	$GLOBALS['tj360ff_new_urls'][] = get_permalink( $id );
	return 'added';
}

/* ---------- runner ---------- */

function tj360ff_run( $source = '', $dry = false, $force = false ) {
	if ( ! $dry && ! $force && ! get_option( 'tj360ff_enabled' ) ) { return array( 'status' => 'off' ); }
	$lock = 'tj360ff_lock_' . sanitize_key( $source ? $source : 'next' );
	if ( ! $dry ) {
		if ( get_transient( $lock ) ) { return array( 'status' => 'busy' ); }
		set_transient( $lock, 1, 10 * MINUTE_IN_SECONDS );
	}
	if ( function_exists( 'set_time_limit' ) ) { @set_time_limit( 240 ); }
	try {
		$all = tj360ff_sources();
		if ( ! $source ) {
			$i = (int) get_option( 'tj360ff_cursor', 0 );
			$source = $all[ $i % count( $all ) ];
			update_option( 'tj360ff_cursor', ( $i + 1 ) % count( $all ), false );
		}
		if ( ! in_array( $source, $all, true ) ) { return array( 'status' => 'unknown source' ); }
		$jobs = (array) call_user_func( 'tj360ff_fetch_' . $source );
		foreach ( $jobs as $j ) { if ( ! empty( $j['url'] ) ) { tj360ff_learn_board( $j['url'], isset( $j['company'] ) ? $j['company'] : '' ); } }
		usort( $jobs, function ( $a, $b ) {
			$d = ( empty( $b['direct'] ) ? 0 : 1 ) - ( empty( $a['direct'] ) ? 0 : 1 );
			return $d ? $d : ( ( isset( $b['ts'] ) ? $b['ts'] : 0 ) - ( isset( $a['ts'] ) ? $a['ts'] : 0 ) );
		} );
		$day  = get_option( 'tj360ff_day', array() );
		if ( ! is_array( $day ) || ( isset( $day['d'] ) ? $day['d'] : '' ) !== gmdate( 'Ymd' ) ) { $day = array( 'd' => gmdate( 'Ymd' ), 'n' => 0 ); }
		$res = array( 'source' => $source, 'fetched' => count( $jobs ), 'added' => 0, 'new' => 0, 'direct' => 0, 'skipped' => array(), 'examples' => array() );
		$checked = 0;
		$started = microtime( true );
		$GLOBALS['tj360ff_new_urls'] = array();
		$defaults = array( 'title' => '', 'company' => '', 'location' => '', 'url' => '', 'remote' => 0, 'html' => '', 'ts' => 0, 'logo' => '', 'source_name' => '', 'source_link' => '', 'html_url' => '' );
		foreach ( $jobs as $j ) {
			if ( $res['added'] + $res['new'] >= TJ360FF_PER_RUN || $day['n'] >= TJ360FF_PER_DAY || $checked >= 150 || microtime( true ) - $started > TJ360FF_TIME_BUDGET ) { break; }
			$j = array_merge( $defaults, (array) $j );
			$r = tj360ff_save( $j, $dry );
			if ( 'skip:already-listed' === $r || 'added' === $r || 'new' === $r ) { $checked++; }
			if ( 'added' === $r || 'new' === $r ) {
				$res[ $r ]++;
				if ( 'added' === $r ) { $day['n']++; }
				if ( ! empty( $j['direct'] ) ) { $res['direct']++; }
				if ( count( $res['examples'] ) < 5 ) { $res['examples'][] = tj360ff_text( $j['title'], 70 ) . ' — ' . tj360ff_text( $j['company'], 40 ); }
			} else {
				$res['skipped'][ $r ] = isset( $res['skipped'][ $r ] ) ? $res['skipped'][ $r ] + 1 : 1;
			}
		}
		if ( ! $dry ) {
			tj360ff_indexnow( array_filter( (array) $GLOBALS['tj360ff_new_urls'] ) );
			update_option( 'tj360ff_day', $day, false );
			update_option( 'tj360ff_last', array_merge( array( 'time' => gmdate( 'c' ) ), $res ), false );
			tj360ff_log( $source . ': fetched ' . $res['fetched'] . ', added ' . $res['added'] );
		}
		return $res;
	} catch ( Throwable $e ) {
		tj360ff_log( 'Error in ' . $source . ': ' . $e->getMessage() );
		return array( 'status' => 'error', 'message' => $e->getMessage() );
	} finally {
		if ( ! $dry ) { delete_transient( $lock ); }
	}
}

/* ---------- schedule ---------- */

add_filter( 'cron_schedules', function ( $s ) {
	$s['tj360ff_4h'] = array( 'interval' => TJ360FF_INTERVAL, 'display' => 'Every 4 hours (TJ360 job feeds)' );
	return $s;
} );
/* Every 4 hours: queue each source as its own short run, 2 minutes apart. */
add_action( 'tj360ff_cron', function () {
	if ( ! get_option( 'tj360ff_enabled' ) ) { return; }
	foreach ( tj360ff_sources() as $i => $src ) {
		wp_schedule_single_event( time() + 60 + $i * 600, 'tj360ff_source', array( $src ) ); // 10 minutes apart
	}
} );
add_action( 'tj360ff_source', function ( $src ) { tj360ff_run( $src ); } );
function tj360ff_ensure_schedule() {
	$e = function_exists( 'wp_get_scheduled_event' ) ? wp_get_scheduled_event( 'tj360ff_cron' ) : null;
	if ( $e && 'tj360ff_4h' !== $e->schedule ) { wp_clear_scheduled_hook( 'tj360ff_cron' ); $e = null; }
	if ( ! $e ) { wp_schedule_event( time() + 120, 'tj360ff_4h', 'tj360ff_cron' ); }
}
add_action( 'init', function () {
	if ( get_option( 'tj360ff_enabled' ) ) { tj360ff_ensure_schedule(); }
} );

/* ---------- admin-only REST endpoints (used by the deploy check) ---------- */

add_action( 'rest_api_init', function () {
	$admin = function () { return current_user_can( 'manage_options' ); };
	register_rest_route( 'tj360ff/v1', '/status', array( 'methods' => 'GET', 'permission_callback' => $admin, 'callback' => function () {
		$c = get_option( 'tj360ff_companies', array() );
		return array(
			'version' => TJ360FF_VERSION, 'enabled' => (bool) get_option( 'tj360ff_enabled' ),
			'next_run' => wp_next_scheduled( 'tj360ff_cron' ) ? gmdate( 'c', wp_next_scheduled( 'tj360ff_cron' ) ) : null,
			'wp_cron_disabled' => defined( 'DISABLE_WP_CRON' ) && DISABLE_WP_CRON,
			'today' => get_option( 'tj360ff_day', array() ), 'last' => get_option( 'tj360ff_last', array() ),
			'companies' => isset( $c['list'] ) ? count( $c['list'] ) : 0, 'learned_companies' => count( (array) get_option( 'tj360ff_learned', array() ) ), 'log' => array_slice( (array) get_option( 'tj360ff_log', array() ), -15 ),
		);
	} ) );
	register_rest_route( 'tj360ff/v1', '/run', array( 'methods' => 'POST', 'permission_callback' => $admin, 'callback' => function ( $req ) {
		return tj360ff_run( sanitize_key( (string) $req->get_param( 'source' ) ), (bool) $req->get_param( 'dry' ), true );
	} ) );
	/* One-off tidy of jobs this engine already published: non-India jobs to
	   Worldwide Remote Jobs (location kept), internal company ids cleaned. */
	register_rest_route( 'tj360ff/v1', '/recat', array( 'methods' => 'POST', 'permission_callback' => $admin, 'callback' => function ( $req ) {
		$dry = (bool) $req->get_param( 'dry' );
		$ww  = tj360ff_worldwide_term();
		if ( ! $ww ) { return array( 'status' => 'no worldwide-remote-jobs category' ); }
		$ids = get_posts( array( 'post_type' => 'job_listing', 'post_status' => 'publish', 'numberposts' => 3000, 'fields' => 'ids',
			'meta_query' => array( array( 'key' => '_tj360_source', 'compare' => 'EXISTS' ) ) ) );
		$res = array( 'dry' => $dry, 'checked' => 0, 'moved' => 0, 'india_kept' => 0, 'already_worldwide' => 0, 'company_fixed' => 0, 'examples' => array() );
		foreach ( $ids as $id ) {
			$res['checked']++;
			$co = (string) get_post_meta( $id, '_company_name', true );
			$fixed = tj360ff_clean_company( $co );
			if ( $fixed !== $co ) { $res['company_fixed']++; if ( ! $dry ) { update_post_meta( $id, '_company_name', $fixed ); } }
			$loc = (string) get_post_meta( $id, '_job_location', true );
			if ( tj360ff_is_india( $loc ) ) { $res['india_kept']++; continue; }
			$terms = wp_get_object_terms( $id, 'job_listing_category', array( 'fields' => 'ids' ) );
			if ( ! is_wp_error( $terms ) && array( (int) $ww ) === array_map( 'intval', (array) $terms ) ) { $res['already_worldwide']++; continue; }
			$res['moved']++;
			if ( count( $res['examples'] ) < 8 ) { $res['examples'][] = tj360ff_text( get_the_title( $id ), 60 ) . ' | ' . $loc; }
			if ( ! $dry ) { wp_set_object_terms( $id, array( (int) $ww ), 'job_listing_category' ); clean_post_cache( $id ); }
		}
		if ( ! $dry && ( $res['moved'] || $res['company_fixed'] ) ) { do_action( 'litespeed_purge_all' ); }
		return $res;
	} ) );
	register_rest_route( 'tj360ff/v1', '/enable', array( 'methods' => 'POST', 'permission_callback' => $admin, 'callback' => function ( $req ) {
		$on = (bool) $req->get_param( 'on' );
		update_option( 'tj360ff_enabled', $on ? 1 : 0, true );
		if ( ! $on ) { wp_clear_scheduled_hook( 'tj360ff_cron' ); }
		else { tj360ff_ensure_schedule(); }
		return array( 'enabled' => $on, 'next_run' => wp_next_scheduled( 'tj360ff_cron' ) ? gmdate( 'c', wp_next_scheduled( 'tj360ff_cron' ) ) : null );
	} ) );
} );
}
