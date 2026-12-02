/**
 * TJ360 - job quality gate (2 Dec 2026). Undo: switch this snippet off.
 *
 * Jobs reach the site from several sources (the server job engine, the GitHub
 * pipeline, Apify, remote AI platforms), each with its own title filter, so an
 * HR or sales role could still slip in ("Manager HR, Manufacturing & Operations").
 * Every job published here, whatever its source, is checked once against one
 * rulebook (job_rules.json in the techjobs360-scraper repo):
 *  - off-topic roles (HR, recruiting, sales, marketing, finance, legal, admin,
 *    customer service...) without an engineering role in the title go to Drafts;
 *  - core engineering roles filed under a software or general category move to
 *    their discipline (Civil, Electrical, Process & Manufacturing, Energy,
 *    Mechanical, Core Engineering).
 * Checked jobs carry _tj360_gate, so a person's later edit is never undone.
 */
if ( ! function_exists( 'tj360g_verdict' ) ) {

function tj360g_rules() {
	static $r = null;
	if ( null === $r ) {
		$r = json_decode( <<<'JSON'
__TJ360G_RULES__
JSON
, true );
		if ( ! is_array( $r ) ) { $r = array(); }
	}
	return $r;
}
function tj360g_norm( $s ) {
	$t = strtolower( html_entity_decode( (string) $s, ENT_QUOTES, 'UTF-8' ) );
	return ' ' . trim( preg_replace( '/[^a-z0-9+#]+/', ' ', $t ) ) . ' ';
}
function tj360g_has( $t, $words ) {
	foreach ( (array) $words as $w ) { if ( false !== strpos( $t, ' ' . $w . ' ' ) ) { return $w; } }
	return '';
}
/** array( 'keep'|'off', reason, core category id or 0 ) */
function tj360g_verdict( $title, $company ) {
	$r = tj360g_rules();
	if ( ! $r ) { return array( 'keep', '', 0 ); }
	$t = tj360g_norm( $title );
	$c = tj360g_norm( $company );
	if ( '' !== trim( $c ) && substr( $t, -strlen( ' at' . $c ) ) === ' at' . $c ) { $t = substr( $t, 0, -strlen( ' at' . $c ) ) . ' '; }   // judge the role, not the company name
	if ( in_array( trim( $c ), $r['platform_companies'], true ) ) { return array( 'keep', 'ai platform', 0 ); }
	$bad = tj360g_has( $t, $r['off_topic'] );
	if ( $bad && ! tj360g_has( $t, $r['role_nouns'] ) ) { return array( 'off', $bad, 0 ); }
	if ( tj360g_has( $t, $r['software'] ) ) { return array( 'keep', '', 0 ); }
	foreach ( $r['core'] as $c ) { if ( tj360g_has( $t, $c[1] ) ) { return array( 'keep', '', (int) $c[0] ); } }
	return array( 'keep', '', 0 );
}

function tj360g_check( $post_id ) {
	$p = get_post( $post_id );
	if ( ! $p || 'job_listing' !== $p->post_type || 'publish' !== $p->post_status ) { return; }
	if ( get_post_meta( $post_id, '_tj360_gate', true ) ) { return; }
	$v = tj360g_verdict( $p->post_title, get_post_meta( $post_id, '_company_name', true ) );
	if ( 'off' === $v[0] ) {
		update_post_meta( $post_id, '_tj360_gate', 'off:' . $v[1] );
		wp_update_post( array( 'ID' => $post_id, 'post_status' => 'draft' ) );
		return;
	}
	if ( $v[2] && term_exists( (int) $v[2], 'job_listing_category' ) ) {
		$cur  = wp_get_object_terms( $post_id, 'job_listing_category', array( 'fields' => 'slugs' ) );
		$soft = (array) tj360g_rules()['software_categories'];
		$target = get_term( (int) $v[2], 'job_listing_category' );
		if ( is_array( $cur ) && $target && ! is_wp_error( $target ) && ! in_array( $target->slug, $cur, true ) && ! in_array( 'worldwide-remote-jobs', $cur, true ) && ! array_diff( $cur, $soft ) ) {
			wp_set_object_terms( $post_id, array( (int) $v[2] ), 'job_listing_category' );
			update_post_meta( $post_id, '_tj360_gate', 'moved:' . (int) $v[2] );
			return;
		}
	}
	update_post_meta( $post_id, '_tj360_gate', 'ok' );
}

// Sources set the company and category after the job is inserted, so check at the end of the request.
add_action( 'transition_post_status', function ( $new, $old, $post ) {
	if ( 'publish' !== $new || 'publish' === $old || 'job_listing' !== $post->post_type ) { return; }
	$GLOBALS['tj360g_queue'][] = (int) $post->ID;
	if ( empty( $GLOBALS['tj360g_hooked'] ) ) {
		$GLOBALS['tj360g_hooked'] = true;
		add_action( 'shutdown', function () {
			foreach ( array_unique( (array) $GLOBALS['tj360g_queue'] ) as $id ) { tj360g_check( $id ); }
		}, 5 );
	}
}, 10, 3 );
}
