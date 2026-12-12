<?php
/**
 * TJ360 Smart Job Search — makes the job search find what a visitor typed.
 *
 * What WP Job Manager 2.4 does on its own, and what this changes:
 *
 * 1. Keywords. WPJM matches LIKE '%term%' across the title, excerpt, the whole
 *    description, every category name and six meta fields (the apply URL among
 *    them), then sorts newest first. So "nurse" matched "nurseries" in a company
 *    blurb, "java" matched every JavaScript job, and none of the 25 newest
 *    "python" results had Python in the title. Here every typed word must match
 *    as a whole word; a match in the title, company, category or location counts
 *    for far more than one in the description; best matches come first. Common
 *    abbreviations and city spellings match each other (js/javascript,
 *    k8s/kubernetes, bangalore/bengaluru). Filler words ("jobs in") are ignored.
 *
 * 2. Homepage category. The homepage lists jobs without WPJM's filter bar, and in
 *    that mode WPJM reads ?search_category= only to pre-select a dropdown it never
 *    draws, so the visitor's choice was dropped. It now reaches the query.
 *
 * 3. Category twins. Many jobs are filed under the blog category of the same name
 *    ("Bangalore Tech Jobs": 641 jobs) while the job category the dropdown filters
 *    on is empty. Choosing a category now also finds jobs in its blog twin.
 *
 * 4. Dropdown. 44 of its 68 entries returned no jobs. It now lists only
 *    categories with open jobs (never fewer than none: if counting fails, all stay).
 *
 * 5. Location. "Bengaluru" finds jobs listed as "Bangalore", and so on.
 *
 * 6. Empty results. A search that finds nothing said "There are currently no
 *    vacancies." — as if the site were empty. It now says no job matched, and
 *    offers popular searches and a link back to all jobs.
 *
 * 7. Filter chips above the homepage list, as on LinkedIn: Location (India, its
 *    main cities, or Worldwide), Date posted, Experience, Job type (only types
 *    with open jobs) and Remote, plus Clear filters. They keep whatever was typed
 *    in the search box, and survive moving to page 2.
 *
 * Safety: every database step is checked. If the database cannot run the
 * whole-word match, or any query fails, search falls back to WPJM's own
 * behaviour rather than erroring. Results are cached until jobs change.
 *
 * Deployed as a Code Snippets snippet by deploy_smart_search.py.
 */
if ( ! defined( 'ABSPATH' ) ) { return; }
if ( ! defined( 'TJ360SS_VERSION' ) ) {
define( 'TJ360SS_VERSION', '1.1.0' );
define( 'TJ360SS_MAX_TERMS', 6 );

/* How much one whole-word match counts, by where it is found. Descriptions are
 * long and name many skills in passing, so a match there is worth least. */
function tj360ss_weights() {
	return array( 'title' => 10, 'company' => 6, 'terms' => 5, 'location' => 4, 'content' => 1 );
}

/* Words that say nothing about which job is wanted. On a tech job board "tech" is one of them. */
function tj360ss_stopwords() {
	return array(
		'a', 'an', 'and', 'or', 'the', 'in', 'at', 'for', 'of', 'to', 'with', 'on', 'near', 'from',
		'job', 'jobs', 'role', 'roles', 'position', 'positions', 'opening', 'openings',
		'vacancy', 'vacancies', 'hiring', 'career', 'careers', 'tech', 'it',
	);
}

/* Each row is one meaning: typing any of its words finds all of them. */
function tj360ss_synonyms() {
	return array(
		array( 'js', 'javascript' ),
		array( 'ts', 'typescript' ),
		array( 'golang', 'go lang' ),
		array( 'ml', 'machine learning' ),
		array( 'ai', 'artificial intelligence' ),
		array( 'genai', 'gen ai', 'generative ai' ),
		array( 'llm', 'llms', 'large language model', 'large language models' ),
		array( 'k8s', 'kubernetes' ),
		array( 'postgres', 'postgresql' ),
		array( 'react', 'reactjs', 'react.js' ),
		array( 'node', 'nodejs', 'node.js' ),
		array( 'vue', 'vuejs', 'vue.js' ),
		array( 'angular', 'angularjs' ),
		array( 'dotnet', '.net', 'asp.net' ),
		array( 'csharp', 'c#' ),
		array( 'cpp', 'c++' ),
		array( 'sde', 'software development engineer' ),
		array( 'swe', 'software engineer' ),
		array( 'sre', 'site reliability' ),
		array( 'qa', 'quality assurance', 'tester' ),
		array( 'ux', 'user experience' ),
		array( 'devops', 'dev ops' ),
		array( 'gcp', 'google cloud' ),
		array( 'aws', 'amazon web services' ),
		array( 'fresher', 'freshers', 'entry level', 'entry-level', 'graduate', 'new grad' ),
		array( 'intern', 'interns', 'internship', 'internships' ),
		array( 'wfh', 'remote', 'work from home' ),
		array( 'bangalore', 'bengaluru' ),
		array( 'gurgaon', 'gurugram' ),
		array( 'mumbai', 'bombay' ),
		array( 'chennai', 'madras' ),
		array( 'kolkata', 'calcutta' ),
	);
}

/* City names that mean the same place, for the Location box. */
function tj360ss_city_synonyms() {
	return array(
		array( 'bangalore', 'bengaluru' ),
		array( 'gurgaon', 'gurugram' ),
		array( 'mumbai', 'bombay' ),
		array( 'chennai', 'madras' ),
		array( 'kolkata', 'calcutta' ),
		array( 'delhi', 'new delhi', 'ncr' ),
	);
}

/* Job categories whose jobs live under a blog category with a different name.
 * Keyed by the job category's slug or its name made into a slug; values are blog
 * category slugs. Exact same-name pairs are found without being listed here. */
function tj360ss_aliases() {
	return array(
		'data-ai'                      => array( 'data-science-ai' ),
		'data-science-analytics'       => array( 'data-science-ai' ),
		'machine-learning-genai'       => array( 'data-science-ai' ),
		'devops-sre'                   => array( 'cloud-devops' ),
		'cloud-security'               => array( 'cloud-devops' ),
		'general-software-engineering' => array( 'software-engineering' ),
		'it-software'                  => array( 'software-engineering' ),
		'mobile-development'           => array( 'android-mobile-developer' ),
		'remote-india'                 => array( 'remote-tech-jobs' ),
	);
}

/* First run of a new version: clear the page cache, so visitors get the new
 * search at once rather than when LiteSpeed's cached pages expire. */
function tj360ss_after_update() {
	if ( TJ360SS_VERSION === get_option( 'tj360ss_installed' ) ) { return; }
	update_option( 'tj360ss_installed', TJ360SS_VERSION, false );
	do_action( 'litespeed_purge_all' );
}
add_action( 'init', 'tj360ss_after_update' );

/* Bumps whenever WPJM sees a job change, so cached answers never go stale. */
function tj360ss_cache_ver() {
	$v = class_exists( 'WP_Job_Manager_Cache_Helper' ) ? WP_Job_Manager_Cache_Helper::get_transient_version( 'get_job_listings' ) : '0';
	return TJ360SS_VERSION . '_' . $v;
}

/* The typed words as groups of alternatives, e.g. "python jobs in bengaluru"
 * -> [ [python], [bangalore, bengaluru] ]. Empty when nothing meaningful was typed. */
function tj360ss_parse( $keywords ) {
	$s = function_exists( 'mb_strtolower' ) ? mb_strtolower( (string) $keywords, 'UTF-8' ) : strtolower( (string) $keywords );
	$tokens = array();
	if ( preg_match_all( '/"([^"]+)"/u', $s, $m ) ) { // "quoted phrase" stays one term
		foreach ( $m[1] as $phrase ) { $tokens[] = trim( preg_replace( '/\s+/u', ' ', $phrase ) ); }
		$s = preg_replace( '/"[^"]*"/u', ' ', $s );
	}
	foreach ( preg_split( '/[\s,|;]+/u', $s, -1, PREG_SPLIT_NO_EMPTY ) as $t ) { $tokens[] = $t; }

	$stop   = array_flip( tj360ss_stopwords() );
	$groups = array();
	$seen   = array();
	foreach ( $tokens as $token ) {
		$alts = array();
		foreach ( explode( '/', $token ) as $t ) { // "react/vue", "ui/ux": either one will do
			$t   = preg_replace( '/[^\p{L}\p{N}+#.\- ]/u', '', $t );
			$t   = trim( rtrim( $t, '.' ), '- ' ); // a sentence's full stop, stray hyphens
			$len = function_exists( 'mb_strlen' ) ? mb_strlen( $t, 'UTF-8' ) : strlen( $t );
			if ( '' === $t || isset( $stop[ $t ] ) || $len < 2 || isset( $seen[ $t ] ) ) { continue; }
			$seen[ $t ] = true;
			$alts[]     = $t;
			foreach ( tj360ss_synonyms() as $row ) {
				if ( in_array( $t, $row, true ) ) { $alts = array_merge( $alts, $row ); }
			}
			// "engineers" also finds "engineer" (and the regex lets "engineer" find "engineers").
			if ( preg_match( '/^[a-z]{4,}s$/', $t ) && ! preg_match( '/(ss|us|is|ics|ops)$/', $t ) ) { $alts[] = substr( $t, 0, -1 ); }
		}
		if ( ! $alts ) { continue; }
		$groups[] = array_values( array_unique( $alts ) );
		if ( count( $groups ) >= TJ360SS_MAX_TERMS ) { break; }
	}
	return $groups;
}

/* One alternative as a whole-word regex that means the same in MySQL 5.7,
 * MySQL 8 and MariaDB: punctuation is bracketed so it stays literal, a space
 * also matches a hyphen, and the boundary is only required next to a letter or
 * digit — so "c++" and ".net" still match. */
function tj360ss_alt_regex( $alt, $l, $r ) {
	$out = '';
	foreach ( preg_split( '//u', $alt, -1, PREG_SPLIT_NO_EMPTY ) as $ch ) {
		if ( preg_match( '/[\p{L}\p{N}]/u', $ch ) ) {
			$out .= $ch;
		} elseif ( ' ' === $ch ) {
			$out .= '[[:space:]-]+';
		} else {
			$out .= '[' . $ch . ']';
		}
	}
	if ( preg_match( '/^[a-z]{4,}$/', $alt ) && 's' !== substr( $alt, -1 ) ) { $out .= 's?'; }
	$first = preg_match( '/^[\p{L}\p{N}]/u', $alt );
	$last  = preg_match( '/[\p{L}\p{N}]$/u', $alt );
	return ( $first ? $l : '' ) . $out . ( $last ? $r : '' );
}

function tj360ss_group_regex( $alts, $d ) {
	$parts = array();
	foreach ( $alts as $a ) { $parts[] = tj360ss_alt_regex( $a, $d['l'], $d['r'] ); }
	return '(' . implode( '|', $parts ) . ')';
}

/* Which whole-word syntax this database speaks: MySQL 8 and MariaDB take \b,
 * MySQL 5.7 takes [[:<:]] [[:>:]]. Worked out once by asking the database, and
 * re-checked weekly in case the host changes database. */
function tj360ss_dialect() {
	static $d = null;
	if ( null !== $d ) { return $d; }
	$saved = get_option( 'tj360ss_dialect' );
	if ( is_array( $saved ) && isset( $saved['v'], $saved['t'] ) && TJ360SS_VERSION === $saved['v'] && time() - (int) $saved['t'] < WEEK_IN_SECONDS ) {
		$d = $saved;
		return $d;
	}
	global $wpdb;
	$d    = array( 'v' => TJ360SS_VERSION, 't' => time(), 'ok' => false, 'l' => '', 'r' => '', 'lower' => false );
	$prev = $wpdb->suppress_errors( true );
	foreach ( array( array( '\\b', '\\b' ), array( '[[:<:]]', '[[:>:]]' ) ) as $wb ) {
		$wpdb->last_error = '';
		$hit  = $wpdb->get_var( $wpdb->prepare( 'SELECT %s REGEXP %s', 'senior python dev', $wb[0] . 'python' . $wb[1] ) );
		$miss = $wpdb->get_var( $wpdb->prepare( 'SELECT %s REGEXP %s', 'in 1 in 3 us nurseries', $wb[0] . 'nurse' . $wb[1] ) );
		if ( '' === $wpdb->last_error && '1' === (string) $hit && '0' === (string) $miss ) {
			$d['ok'] = true;
			$d['l']  = $wb[0];
			$d['r']  = $wb[1];
			$ci      = $wpdb->get_var( $wpdb->prepare( 'SELECT %s REGEXP %s', 'Senior Python Dev', $wb[0] . 'python' . $wb[1] ) );
			$d['lower'] = ( '1' !== (string) $ci ); // case-sensitive database: compare lowercased
			break;
		}
	}
	$wpdb->suppress_errors( $prev );
	update_option( 'tj360ss_dialect', $d, false );
	return $d;
}

/* IDs of open jobs matching the keywords, best match first.
 * Returns false if the search could not run (the caller keeps WPJM's own),
 * 'all' if nothing meaningful was typed (no keyword filter), else an array. */
function tj360ss_ranked_ids( $keywords ) {
	$groups = tj360ss_parse( $keywords );
	if ( ! $groups ) { return 'all'; }
	$d = tj360ss_dialect();
	if ( empty( $d['ok'] ) ) { return false; }

	$key    = 'tj360ss_q_' . md5( wp_json_encode( $groups ) . tj360ss_cache_ver() );
	$cached = get_transient( $key );
	if ( is_array( $cached ) ) { return $cached; }

	$ids = tj360ss_query( $groups, $d, true );
	if ( array() === $ids && count( $groups ) > 1 ) {
		// Nothing has every word: show jobs with any of them, those with most words first.
		$ids = tj360ss_query( $groups, $d, false );
	}
	if ( false === $ids ) { return false; }
	set_transient( $key, $ids, HOUR_IN_SECONDS );
	return $ids;
}

function tj360ss_query( $groups, $d, $require_all ) {
	global $wpdb;
	$col = array(
		'title'    => 'x.post_title',
		'company'  => 'x.company',
		'terms'    => 'x.names',
		'location' => 'x.location',
		'content'  => 'x.post_content',
	);
	if ( $d['lower'] ) {
		foreach ( $col as $k => $c ) { $col[ $k ] = "LOWER($c)"; }
	}
	$cols   = array();
	$params = array();
	foreach ( $groups as $i => $alts ) {
		$re    = tj360ss_group_regex( $alts, $d );
		$parts = array();
		foreach ( tj360ss_weights() as $field => $weight ) {
			$parts[]  = '(' . $col[ $field ] . ' REGEXP %s) * ' . (int) $weight;
			$params[] = $re;
		}
		$cols[] = '(' . implode( ' + ', $parts ) . ') AS s' . (int) $i;
	}
	$phrase = '';
	if ( count( $groups ) > 1 ) { // all the words together, in order, in the title
		$words = array();
		foreach ( $groups as $alts ) { $words[] = $alts[0]; }
		$cols[]   = '(' . $col['title'] . ' REGEXP %s) * 15 AS sp';
		$params[] = tj360ss_alt_regex( implode( ' ', $words ), $d['l'], $d['r'] );
		$phrase   = ' + sp';
	}

	$taxes = array( 'job_listing_category', 'job_listing_type', 'category' );
	foreach ( array( 'job_listing_tag', 'post_tag' ) as $t ) {
		if ( taxonomy_exists( $t ) ) { $taxes[] = $t; }
	}
	$taxlist = "'" . implode( "','", array_map( 'esc_sql', $taxes ) ) . "'";
	$sum     = array();
	$need    = array();
	foreach ( array_keys( $groups ) as $i ) {
		$sum[]  = 's' . (int) $i;
		$need[] = 's' . (int) $i . ' > 0';
	}
	$where = implode( $require_all ? ' AND ' : ' OR ', $need );

	// phpcs:disable WordPress.DB.PreparedSQL -- table names and column expressions are ours; values go through prepare().
	$sql = "SELECT ID FROM (
		SELECT x.ID, x.post_date, " . implode( ', ', $cols ) . "
		FROM (
			SELECT p.ID, p.post_date, p.post_title, p.post_content,
				COALESCE( ( SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id = p.ID AND meta_key = '_company_name' LIMIT 1 ), '' ) AS company,
				COALESCE( ( SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id = p.ID AND meta_key = '_job_location' LIMIT 1 ), '' ) AS location,
				COALESCE( ( SELECT GROUP_CONCAT( t.name SEPARATOR ' | ' )
					FROM {$wpdb->term_relationships} tr
					JOIN {$wpdb->term_taxonomy} tt ON tt.term_taxonomy_id = tr.term_taxonomy_id
					JOIN {$wpdb->terms} t ON t.term_id = tt.term_id
					WHERE tr.object_id = p.ID AND tt.taxonomy IN ($taxlist) ), '' ) AS names
			FROM {$wpdb->posts} p
			WHERE p.post_type = 'job_listing' AND p.post_status = 'publish'
		) x
	) y
	WHERE $where
	ORDER BY (" . implode( ' + ', $sum ) . "$phrase) DESC, post_date DESC, ID DESC";

	$prev             = $wpdb->suppress_errors( true );
	$wpdb->last_error = '';
	$rows             = $wpdb->get_col( $wpdb->prepare( $sql, $params ) );
	$err              = $wpdb->last_error;
	$wpdb->suppress_errors( $prev );
	// phpcs:enable WordPress.DB.PreparedSQL
	if ( '' !== $err || ! is_array( $rows ) ) { return false; }
	return array_map( 'intval', $rows );
}

/* Blog categories holding jobs that belong to this job category. */
function tj360ss_twins( $term ) {
	$name  = sanitize_title( html_entity_decode( $term->name, ENT_QUOTES, 'UTF-8' ) );
	$slugs = array( $term->slug, $name );
	$alias = tj360ss_aliases();
	foreach ( array( $term->slug, $name ) as $k ) {
		if ( isset( $alias[ $k ] ) ) { $slugs = array_merge( $slugs, $alias[ $k ] ); }
	}
	$ids = array();
	foreach ( array_unique( $slugs ) as $s ) {
		$c = get_term_by( 'slug', $s, 'category' );
		if ( $c && ! is_wp_error( $c ) ) { $ids[] = (int) $c->term_id; }
	}
	return array_values( array_unique( $ids ) );
}

/* A job category filter also matches jobs filed under its blog twin. */
function tj360ss_bridge_categories( $q ) {
	if ( empty( $q['tax_query'] ) || ! is_array( $q['tax_query'] ) ) { return $q; }
	foreach ( $q['tax_query'] as $k => $clause ) {
		if ( ! is_array( $clause ) || ! isset( $clause['taxonomy'] ) || 'job_listing_category' !== $clause['taxonomy'] ) { continue; }
		$terms = isset( $clause['terms'] ) ? (array) $clause['terms'] : array();
		if ( count( $terms ) > 1 && isset( $clause['operator'] ) && 'AND' === $clause['operator'] ) { continue; } // "all of" stays exact
		$by_slug = isset( $clause['field'] ) && 'slug' === $clause['field'];
		$twins   = array();
		foreach ( $terms as $t ) {
			$term = $by_slug ? get_term_by( 'slug', $t, 'job_listing_category' ) : get_term( (int) $t, 'job_listing_category' );
			if ( $term && ! is_wp_error( $term ) ) { $twins = array_merge( $twins, tj360ss_twins( $term ) ); }
		}
		$twins = array_values( array_unique( $twins ) );
		if ( ! $twins ) { continue; }
		$q['tax_query'][ $k ] = array(
			'relation' => 'OR',
			$clause,
			array( 'taxonomy' => 'category', 'field' => 'term_id', 'terms' => $twins, 'include_children' => true ),
		);
	}
	return $q;
}

/* "Bengaluru" in the Location box also finds jobs listed as "Bangalore". */
function tj360ss_expand_locations( $mq ) {
	if ( ! is_array( $mq ) ) { return $mq; }
	foreach ( $mq as $k => $v ) {
		if ( ! is_array( $v ) ) { continue; }
		if ( isset( $v['key'], $v['value'], $v['compare'] ) ) { continue; } // a single clause: handled by its parent
		$mq[ $k ] = tj360ss_expand_locations( $v );
		$clauses  = array();
		foreach ( $mq[ $k ] as $c ) {
			if ( is_array( $c ) && isset( $c['key'], $c['value'], $c['compare'] ) && in_array( $c['key'], array( '_job_location', 'geolocation_formatted_address', 'geolocation_state_long' ), true ) && 'like' === strtolower( $c['compare'] ) ) {
				$clauses[] = $c;
			}
		}
		if ( ! $clauses || ! isset( $mq[ $k ]['relation'] ) || 'OR' !== strtoupper( $mq[ $k ]['relation'] ) ) { continue; }
		$value = strtolower( trim( (string) $clauses[0]['value'] ) );
		foreach ( tj360ss_city_synonyms() as $row ) {
			if ( ! in_array( $value, $row, true ) ) { continue; }
			foreach ( $row as $alt ) {
				if ( $alt === $value ) { continue; }
				foreach ( $clauses as $c ) {
					$c['value']   = $alt;
					$mq[ $k ][]   = $c;
				}
			}
		}
	}
	return $mq;
}

/* A filter value from the page's address. Page 2 of the homepage list is fetched
 * by WPJM's script, which carries category, job type and remote in data-
 * attributes but has no slot for anything else; for those this falls back to the
 * address of the page that made the request, which the browser sends with it. */
function tj360ss_param( $k ) {
	if ( isset( $_GET[ $k ] ) ) { // phpcs:ignore WordPress.Security.NonceVerification
		return sanitize_text_field( wp_unslash( $_GET[ $k ] ) ); // phpcs:ignore WordPress.Security.NonceVerification
	}
	if ( wp_doing_ajax() ) {
		$ref = wp_get_referer();
		if ( $ref && 0 === strpos( $ref, home_url() ) ) {
			parse_str( (string) wp_parse_url( $ref, PHP_URL_QUERY ), $q );
			if ( isset( $q[ $k ] ) && is_string( $q[ $k ] ) ) { return sanitize_text_field( $q[ $k ] ); }
		}
	}
	return '';
}

/* Location chip choices: India, a city, or Worldwide. Patterns are whole words in
 * the job's location, covering how the data spells each place ("Bengaluru",
 * "bangalore, in", "Bangalore, IND"). Whole words also keep "Indiana" and
 * "Indianapolis" out of India. Worldwide is everything that is not India. */
function tj360ss_places() {
	$india = 'india|ind|bangalore|bengaluru|hyderabad|secunderabad|pune|chennai|madras|mumbai|bombay|thane|delhi|ncr|gurgaon|gurugram|noida|faridabad|ghaziabad|kolkata|calcutta|ahmedabad|kochi|cochin|coimbatore|trivandrum|thiruvananthapuram|jaipur|indore|chandigarh|mysore|mysuru|nagpur|vadodara|bhubaneswar|visakhapatnam|karnataka|telangana|maharashtra|tamil nadu|kerala|haryana|uttar pradesh|gujarat|west bengal|andhra pradesh';
	return array(
		'india'     => array( 'All India', $india, false ),
		'bangalore' => array( 'Bangalore', 'bangalore|bengaluru', false ),
		'pune'      => array( 'Pune', 'pune', false ),
		'hyderabad' => array( 'Hyderabad', 'hyderabad|secunderabad', false ),
		'chennai'   => array( 'Chennai', 'chennai|madras', false ),
		'delhi-ncr' => array( 'Delhi NCR', 'delhi|ncr|gurgaon|gurugram|noida|faridabad|ghaziabad', false ),
		'mumbai'    => array( 'Mumbai', 'mumbai|bombay|thane', false ),
		'world'     => array( 'Worldwide', $india, true ),
	);
}

/* Experience chip choices, read from the job title (titles mark seniority
 * reliably; descriptions mention every level in passing). */
function tj360ss_levels() {
	return array(
		'entry'  => array( 'Entry level & interns', 'intern|interns|internship|internships|fresher|freshers|graduate|graduates|trainee|trainees|entry[[:space:]-]?level|junior|jr' ),
		'senior' => array( 'Senior & lead', 'senior|sr|lead|staff|principal|architect|head|director|manager|vp' ),
	);
}

/* IDs of open jobs whose location (or title) matches a chip's whole-word pattern,
 * or does not match it when $negate. False if the database step failed. */
function tj360ss_attr_ids( $field, $pattern, $negate ) {
	$d = tj360ss_dialect();
	if ( empty( $d['ok'] ) ) { return false; }
	$key = 'tj360ss_a_' . md5( $field . '|' . $pattern . '|' . (int) $negate . '|' . tj360ss_cache_ver() );
	$ids = get_transient( $key );
	if ( is_array( $ids ) ) { return $ids; }
	global $wpdb;
	$col = 'title' === $field ? 'p.post_title' : "COALESCE( ( SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id = p.ID AND meta_key = '_job_location' LIMIT 1 ), '' )";
	if ( $d['lower'] ) { $col = "LOWER($col)"; }
	$op               = $negate ? 'NOT REGEXP' : 'REGEXP';
	$prev             = $wpdb->suppress_errors( true );
	$wpdb->last_error = '';
	// phpcs:ignore WordPress.DB.PreparedSQL -- column expression and operator are ours; the pattern goes through prepare().
	$rows = $wpdb->get_col( $wpdb->prepare( "SELECT p.ID FROM {$wpdb->posts} p WHERE p.post_type = 'job_listing' AND p.post_status = 'publish' AND $col $op %s", $d['l'] . '(' . $pattern . ')' . $d['r'] ) );
	$err  = $wpdb->last_error;
	$wpdb->suppress_errors( $prev );
	if ( '' !== $err || ! is_array( $rows ) ) { return false; }
	$ids = array_map( 'intval', $rows );
	set_transient( $key, $ids, HOUR_IN_SECONDS );
	return $ids;
}

/* Narrow a listing query to the Location and Experience chips. */
function tj360ss_apply_attr_filters( $query_args ) {
	$sets   = array();
	$places = tj360ss_places();
	$where  = sanitize_key( tj360ss_param( 'where' ) );
	if ( isset( $places[ $where ] ) ) {
		$sets[] = tj360ss_attr_ids( 'location', $places[ $where ][1], $places[ $where ][2] );
	}
	$levels = tj360ss_levels();
	$level  = sanitize_key( tj360ss_param( 'level' ) );
	if ( isset( $levels[ $level ] ) ) {
		$sets[] = tj360ss_attr_ids( 'title', $levels[ $level ][1], false );
	}
	foreach ( $sets as $ids ) {
		if ( false === $ids ) { continue; } // could not filter: show more, never break
		if ( ! empty( $query_args['post__in'] ) ) {
			$ids = array_values( array_intersect( array_map( 'intval', (array) $query_args['post__in'] ), $ids ) );
		}
		$query_args['post__in'] = $ids ? $ids : array( 0 );
	}
	return $query_args;
}

/* Date posted: 1, 7 or 30 days, else 0 (any time). */
function tj360ss_posted_days() {
	$d = (int) tj360ss_param( 'posted' );
	return in_array( $d, array( 1, 7, 30 ), true ) ? $d : 0;
}

/* All listing queries, homepage and AJAX board alike, pass through here. */
function tj360ss_query_args( $query_args, $args ) {
	$query_args = tj360ss_bridge_categories( $query_args );
	if ( ! empty( $query_args['meta_query'] ) ) {
		$query_args['meta_query'] = tj360ss_expand_locations( $query_args['meta_query'] );
	}
	$days = tj360ss_posted_days();
	if ( $days ) {
		// Whole hours, so WPJM's cached result for the same filter is reused within the hour.
		$since = (int) ( floor( time() / HOUR_IN_SECONDS ) * HOUR_IN_SECONDS ) - $days * DAY_IN_SECONDS;
		$query_args['date_query'] = array( array( 'column' => 'post_date_gmt', 'after' => gmdate( 'Y-m-d H:i:s', $since ), 'inclusive' => true ) );
	}
	$query_args = tj360ss_apply_attr_filters( $query_args ); // before keywords, which keep their ranking within this set
	if ( empty( $query_args['s'] ) || empty( $args['search_keywords'] ) ) { return $query_args; }

	$ids = tj360ss_ranked_ids( $args['search_keywords'] );
	if ( false === $ids ) { return $query_args; } // keep WPJM's own search
	remove_filter( 'posts_search', 'get_job_listings_keyword_search', 10 );
	unset( $query_args['s'] );
	if ( 'all' === $ids ) { return $query_args; }
	if ( ! empty( $query_args['post__in'] ) ) {
		$ids = array_values( array_intersect( $ids, array_map( 'intval', (array) $query_args['post__in'] ) ) );
	}
	$query_args['post__in'] = $ids ? $ids : array( 0 );
	$query_args['orderby']  = 'post__in';
	unset( $query_args['order'] );
	return $query_args;
}
add_filter( 'get_job_listings_query_args', 'tj360ss_query_args', 20, 2 );

/* Filters chosen for the list being drawn now, read again when its chips and
 * data- attributes are written. Null outside a homepage-style list. */
function tj360ss_state( $set = false ) {
	static $s = null;
	if ( false !== $set ) { $s = $set; }
	return $s;
}

/* Homepage-style list (WPJM without its own filter bar): pass the chosen
 * category, job type and Remote through to the query. WPJM reads none of these
 * from the address in this mode. */
function tj360ss_output_args( $a ) {
	$state = array( 'categories' => array(), 'job_types' => array(), 'remote' => false );
	$raw   = array_filter( array_map( 'trim', explode( ',', tj360ss_param( 'search_category' ) ) ) );
	foreach ( $raw as $c ) {
		$t = is_numeric( $c ) ? get_term( (int) $c, 'job_listing_category' ) : get_term_by( 'slug', sanitize_title( $c ), 'job_listing_category' );
		if ( $t && ! is_wp_error( $t ) ) { $state['categories'][] = (int) $t->term_id; }
	}
	$type = sanitize_title( tj360ss_param( 'search_job_type' ) );
	if ( '' !== $type && term_exists( $type, 'job_listing_type' ) ) { $state['job_types'] = array( $type ); }
	$state['remote'] = '1' === tj360ss_param( 'remote' );

	if ( $state['categories'] ) { $a['search_categories'] = $state['categories']; }
	if ( $state['job_types'] ) { $a['job_types'] = $state['job_types']; }
	if ( $state['remote'] ) { $a['remote_position'] = true; }
	tj360ss_state( $state );
	return $a;
}
add_filter( 'job_manager_output_jobs_args', 'tj360ss_output_args' );

/* Page 2 is fetched by WPJM's script from these data- attributes; without this it
 * would quietly drop the category, job type and Remote choices. */
function tj360ss_data_attributes( $data ) {
	$s = tj360ss_state();
	if ( ! is_array( $s ) ) { return $data; }
	if ( $s['categories'] ) { $data['categories'] = implode( ',', $s['categories'] ); }
	if ( $s['job_types'] ) { $data['job_types'] = implode( ',', $s['job_types'] ); }
	if ( $s['remote'] ) { $data['remote_position'] = 'true'; }
	return $data;
}
add_filter( 'job_manager_jobs_shortcode_data_attributes', 'tj360ss_data_attributes' );

/* The chip row, as on LinkedIn: one plain form, so it works without JavaScript too.
 * Order follows what job seekers narrow by first: where, when, how senior, what kind. */
function tj360ss_chips_html() {
	$path   = strtok( isset( $_SERVER['REQUEST_URI'] ) ? wp_unslash( $_SERVER['REQUEST_URI'] ) : '/', '?' ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
	$days   = tj360ss_posted_days();
	$type   = sanitize_title( tj360ss_param( 'search_job_type' ) );
	$remote = '1' === tj360ss_param( 'remote' );
	$places = tj360ss_places();
	$where  = sanitize_key( tj360ss_param( 'where' ) );
	$where  = isset( $places[ $where ] ) ? $where : '';
	$levels = tj360ss_levels();
	$level  = sanitize_key( tj360ss_param( 'level' ) );
	$level  = isset( $levels[ $level ] ) ? $level : '';

	$hidden = '';
	foreach ( array( 'search_keywords', 'search_location', 'search_category' ) as $k ) {
		$v = tj360ss_param( $k );
		if ( '' !== $v ) { $hidden .= '<input type="hidden" name="' . esc_attr( $k ) . '" value="' . esc_attr( $v ) . '">'; }
	}

	$opts = function ( $first, $choices, $current ) {
		$o = '<option value="">' . esc_html( $first ) . '</option>';
		foreach ( $choices as $v => $label ) {
			$o .= '<option value="' . esc_attr( $v ) . '"' . selected( (string) $current, (string) $v, false ) . '>' . esc_html( $label ) . '</option>';
		}
		return $o;
	};
	$place_labels = array();
	foreach ( $places as $k => $p ) { $place_labels[ $k ] = $p[0]; }
	$level_labels = array();
	foreach ( $levels as $k => $l ) { $level_labels[ $k ] = $l[0]; }
	$type_labels = array();
	$types       = get_terms( array( 'taxonomy' => 'job_listing_type', 'hide_empty' => true, 'orderby' => 'count', 'order' => 'DESC' ) );
	if ( is_array( $types ) ) {
		foreach ( $types as $t ) { $type_labels[ $t->slug ] = html_entity_decode( $t->name, ENT_QUOTES, 'UTF-8' ); }
	}

	$active = (int) (bool) $where + (int) (bool) $days + (int) (bool) $level + (int) (bool) $type + (int) $remote;
	$go     = ' onchange="this.form.submit()"';
	$chip   = function ( $name, $label, $options, $on ) use ( $go ) {
		return '<label class="tj360ss-chip' . ( $on ? ' on' : '' ) . '"><span class="screen-reader-text">' . esc_html( $label ) . '</span>'
			. '<select name="' . esc_attr( $name ) . '"' . $go . '>' . $options . '</select></label>';
	};

	$chev  = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='%23475569' stroke-width='1.6'/%3E%3C/svg%3E\")";
	$chevg = str_replace( '%23475569', '%2314532d', $chev );
	$html  = '<style>'
		. '.tj360ss-chips{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 20px;padding:12px;border:1px solid #e2e8f0;border-radius:14px;background:#fff;box-shadow:0 1px 2px rgba(15,23,42,.04)}'
		. '.tj360ss-chips .tj360ss-lbl{font-size:13px;font-weight:600;color:#64748b;margin-right:2px}'
		. '.tj360ss-chip{position:relative;display:inline-flex;align-items:center;gap:6px;height:36px;margin:0;padding:0 14px;border:1px solid #cbd5e1;border-radius:999px;background:#fff;color:#0f172a;font-size:14px;font-weight:500;line-height:1;cursor:pointer;transition:border-color .15s,background .15s,box-shadow .15s;white-space:nowrap}'
		. '.tj360ss-chip:hover{border-color:#94a3b8;background:#f8fafc}'
		. '.tj360ss-chip:focus-within{box-shadow:0 0 0 3px rgba(21,128,61,.25);border-color:#15803d}'
		. '.tj360ss-chip select{-webkit-appearance:none;appearance:none;field-sizing:content;width:auto;max-width:13em;height:34px;margin:0;padding:0 18px 0 0;border:0;box-shadow:none;background:transparent ' . $chev . ' no-repeat right center;font:inherit;color:inherit;cursor:pointer;outline:0}'
		. '.tj360ss-chip input{width:16px;height:16px;margin:0;accent-color:#15803d;cursor:pointer}'
		. '.tj360ss-chip.on{border-color:#15803d;background:#ecfdf3;color:#14532d;font-weight:600}'
		. '.tj360ss-chip.on select{background-image:' . $chevg . '}'
		. '.tj360ss-chips a.tj360ss-clear{margin-left:auto;font-size:14px;font-weight:600;color:#15803d;text-decoration:none;white-space:nowrap}'
		. '.tj360ss-chips a.tj360ss-clear:hover{text-decoration:underline}'
		. '@media (max-width:640px){.tj360ss-chips{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:none;padding:10px}.tj360ss-chips::-webkit-scrollbar{display:none}.tj360ss-chips .tj360ss-lbl{display:none}}'
		. '</style>';
	$html .= '<form class="tj360ss-chips" method="get" action="' . esc_url( $path ) . '" role="search" aria-label="Filter jobs">' . $hidden;
	$html .= '<span class="tj360ss-lbl">Filter</span>';
	$html .= $chip( 'where', 'Location', $opts( 'Location', $place_labels, $where ), (bool) $where );
	$html .= $chip( 'posted', 'Date posted', $opts( 'Date posted', array( 1 => 'Past 24 hours', 7 => 'Past week', 30 => 'Past month' ), $days ? $days : '' ), (bool) $days );
	$html .= $chip( 'level', 'Experience', $opts( 'Experience', $level_labels, $level ), (bool) $level );
	if ( $type_labels ) {
		$html .= $chip( 'search_job_type', 'Job type', $opts( 'Job type', $type_labels, $type ), (bool) $type );
	}
	$html .= '<label class="tj360ss-chip' . ( $remote ? ' on' : '' ) . '"><input type="checkbox" name="remote" value="1"' . checked( $remote, true, false ) . $go . '> Remote</label>';
	$searching = '' !== tj360ss_param( 'search_keywords' ) || '' !== tj360ss_param( 'search_location' ) || '' !== tj360ss_param( 'search_category' );
	if ( $active || $searching ) {
		$html .= '<a class="tj360ss-clear" href="' . esc_url( $path ) . '">Clear' . ( $active ? ' filters (' . $active . ')' : ' search' ) . '</a>';
	}
	$html .= '<noscript><button type="submit">Apply</button></noscript></form>';
	return $html;
}

function tj360ss_listings_output( $html ) {
	if ( ! is_array( tj360ss_state() ) ) { return $html; }
	tj360ss_state( null ); // a second job list on the same page starts clean
	return tj360ss_chips_html() . $html;
}
add_filter( 'job_manager_job_listings_output', 'tj360ss_listings_output' );

/* Open jobs per job category: its own, its subcategories' and its blog twin's. */
function tj360ss_open_counts() {
	$key = 'tj360ss_open_' . tj360ss_cache_ver();
	$c   = get_transient( $key );
	if ( is_array( $c ) ) { return $c; }
	global $wpdb;
	$prev             = $wpdb->suppress_errors( true );
	$wpdb->last_error = '';
	$rows             = $wpdb->get_results(
		"SELECT tt.term_id, tt.taxonomy, tt.parent, COUNT( DISTINCT p.ID ) AS n
		FROM {$wpdb->term_taxonomy} tt
		LEFT JOIN {$wpdb->term_relationships} tr ON tr.term_taxonomy_id = tt.term_taxonomy_id
		LEFT JOIN {$wpdb->posts} p ON p.ID = tr.object_id AND p.post_type = 'job_listing' AND p.post_status = 'publish'
		WHERE tt.taxonomy IN ( 'job_listing_category', 'category' )
		GROUP BY tt.term_taxonomy_id"
	);
	$err = $wpdb->last_error;
	$wpdb->suppress_errors( $prev );
	if ( '' !== $err || ! is_array( $rows ) ) { return false; }

	$n = array( 'job_listing_category' => array(), 'category' => array() );
	$p = array( 'job_listing_category' => array(), 'category' => array() );
	foreach ( $rows as $r ) {
		$n[ $r->taxonomy ][ (int) $r->term_id ] = (int) $r->n;
		$p[ $r->taxonomy ][ (int) $r->term_id ] = (int) $r->parent;
	}
	$total = array();
	foreach ( $n as $tax => $own ) { // a subcategory's jobs count for its parents too
		$total[ $tax ] = $own;
		foreach ( $own as $id => $count ) {
			$up = $p[ $tax ][ $id ];
			for ( $guard = 0; $count && $up && isset( $total[ $tax ][ $up ] ) && $guard < 20; $guard++ ) {
				$total[ $tax ][ $up ] += $count;
				$up = $p[ $tax ][ $up ];
			}
		}
	}
	$open = $total['job_listing_category'];
	foreach ( array_keys( $open ) as $id ) {
		$term = get_term( $id, 'job_listing_category' );
		if ( ! $term || is_wp_error( $term ) ) { continue; }
		foreach ( tj360ss_twins( $term ) as $cid ) {
			$open[ $id ] += isset( $total['category'][ $cid ] ) ? $total['category'][ $cid ] : 0;
		}
	}
	set_transient( $key, $open, HOUR_IN_SECONDS );
	return $open;
}

/* Category dropdowns on the site list only categories that have open jobs. */
function tj360ss_prune_terms( $terms, $taxonomies, $args ) {
	if ( is_admin() || wp_doing_cron() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) { return $terms; }
	if ( array( 'job_listing_category' ) !== array_values( (array) $taxonomies ) || ! is_array( $terms ) || ! $terms ) { return $terms; }
	foreach ( array( 'slug', 'name', 'include', 'term_taxonomy_id', 'object_ids' ) as $lookup ) {
		if ( ! empty( $args[ $lookup ] ) ) { return $terms; } // a lookup of particular terms, not a list for visitors
	}
	foreach ( $terms as $t ) {
		if ( ! $t instanceof WP_Term ) { return $terms; }
	}
	$open = tj360ss_open_counts();
	if ( ! is_array( $open ) ) { return $terms; }
	$keep = array();
	foreach ( $terms as $t ) {
		if ( ! empty( $open[ $t->term_id ] ) ) { $keep[] = $t; }
	}
	return $keep ? $keep : $terms;
}
add_filter( 'get_terms', 'tj360ss_prune_terms', 20, 3 );

/* Is the visitor looking at the results of their own search? */
function tj360ss_searching() {
	foreach ( tj360ss_filter_keys() as $k ) {
		if ( ! empty( $_GET[ $k ] ) ) { return true; } // phpcs:ignore WordPress.Security.NonceVerification
	}
	return false;
}

function tj360ss_filter_keys() {
	return array( 'search_keywords', 'search_location', 'search_category', 'search_job_type', 'posted', 'remote', 'where', 'level' );
}

/* A search that found nothing must not say the whole site is empty. */
function tj360ss_no_results_text( $translation, $text, $domain ) {
	if ( 'wp-job-manager' === $domain && 'There are currently no vacancies.' === $text && tj360ss_searching() ) {
		return 'No jobs match your search.';
	}
	return $translation;
}
add_filter( 'gettext', 'tj360ss_no_results_text', 20, 3 );

function tj360ss_no_results_help() {
	if ( ! tj360ss_searching() ) { return; }
	$base    = remove_query_arg( array_merge( tj360ss_filter_keys(), array( 'paged' ) ) );
	$popular = array( 'Python', 'Java', 'React', 'Data', 'DevOps', 'Remote', 'Fresher' );
	$links   = array();
	foreach ( $popular as $w ) {
		$links[] = '<a href="' . esc_url( add_query_arg( 'search_keywords', rawurlencode( strtolower( $w ) ), $base ) ) . '">' . esc_html( $w ) . '</a>';
	}
	echo '<div class="tj360ss-empty" style="margin:1em 0;line-height:1.7">'
		. '<p>Try fewer or broader words, or check the spelling. '
		. '<a href="' . esc_url( $base ) . '"><strong>See all jobs</strong></a></p>'
		. '<p>Popular searches: ' . implode( ' &middot; ', $links ) . '</p>'
		. '</div>';
}
add_action( 'job_manager_output_jobs_no_results', 'tj360ss_no_results_help', 20 );
}
