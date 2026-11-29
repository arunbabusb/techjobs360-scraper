<?php
/**
 * TJ360 Career Article Engine - runs inside WordPress on TechJobs360's own server.
 *
 * One career guide a day, written by the free AI services whose keys Arun saved
 * under Tools > AI Keys (Gemini first, then OpenRouter, then Groq). The AI
 * services do the writing, so no Claude or GitHub minutes are used.
 * Mode (option tj360ca_mode): 'draft' (default, saves as a draft for review),
 * 'publish' (goes live), 'off'. Checks length, sections, a table, and no invented
 * percentages; a draft that fails is not saved. Topics rotate and never repeat.
 * Installed by deploy_career_engine.py. Topic list placeholder: __TJ360CA_TOPICS__
 */
if ( ! defined( 'ABSPATH' ) ) { return; }
if ( ! defined( 'TJ360CA_VERSION' ) ) {
define( 'TJ360CA_VERSION', '1.0.0' );
define( 'TJ360CA_CAREER_CAT', 245 );

function tj360ca_topics() { return json_decode( '__TJ360CA_TOPICS__', true ); }

function tj360ca_log( $m ) {
	$l = get_option( 'tj360ca_log', array() ); if ( ! is_array( $l ) ) { $l = array(); }
	array_unshift( $l, gmdate( 'Y-m-d H:i' ) . ' UTC  ' . $m );
	update_option( 'tj360ca_log', array_slice( $l, 0, 30 ), false );
}

function tj360ca_prompt( $title, $phrase ) {
	return "You are a senior tech recruiter and career coach writing for TechJobs360.com, a job site for software and engineering job seekers worldwide. Write one article for a global audience: where practice differs by country (pay, notice periods, visas, taxes), say so briefly and give examples from several regions (for example the US, UK and Europe, India and Asia) instead of assuming one country.\n\nTITLE: $title\nSEARCH PHRASE: $phrase\n\nWRITING STYLE: PLAIN ENGLISH, PRACTICAL, IN DEPTH\n- Write for a working engineer or a final-year student. Sentences of 12-20 words. Paragraphs of 2-4 sentences. Use \"you\". Explain jargon the first time.\n- Concrete and practical: steps, scripts the reader can say, checklists, worked examples.\n- No filler (\"in today's fast-paced world\", \"delve\", \"unlock\", \"game-changer\").\n- 1,500-2,000 words.\n\nHONESTY RULES (strict)\n- Do NOT invent statistics, survey results, percentages, salary numbers or quotes.\n- For pay, say what drives it and how to check current ranges (Glassdoor, LinkedIn Salary, Levels.fyi, regional sites such as AmbitionBox, the offer itself), not made-up figures.\n- Laws and taxes: describe in general terms and tell the reader to check the current rules in their own country. No specific rates.\n- Do not name or rank specific companies as good or bad employers.\n\nSTRUCTURE (HTML only, no markdown, no <html>/<body>, no inline styles, no scripts)\n1. <p> opening paragraph (3-4 sentences) stating who this is for and what they get.\n2. <div class=\"tj-key\"><strong>Key points</strong><ul>4-5 <li></ul></div>\n3. 5-7 <h2> sections with <h3> where useful, lists, and at least one <table> (a checklist, comparison or plan) with <thead>.\n4. <h2>Common mistakes</h2> with a <ul>.\n5. <h2>FAQ</h2> with 4 <h3> questions, each answered in a <p>.\n6. A final <p> pointing the reader to browse current openings on TechJobs360 at <a href=\"/jobs/\">/jobs/</a>.\n\nReturn only the article body HTML.";
}


/* Ask the provider which models this key can use now (names change often). Up to 4, best first. */
function tj360ca_models( $provider, $key ) {
	$url = 'openrouter' === $provider ? 'https://openrouter.ai/api/v1/models' : 'https://api.groq.com/openai/v1/models';
	$r = wp_remote_get( $url, array( 'timeout' => 30, 'headers' => array( 'Authorization' => 'Bearer ' . $key ) ) );
	if ( is_wp_error( $r ) ) { return array(); }
	$d = json_decode( wp_remote_retrieve_body( $r ), true ); $rows = $d['data'] ?? array(); $out = array();
	if ( 'openrouter' === $provider ) {
		$free = array_filter( $rows, function ( $x ) { return isset( $x['pricing'] ) && 0 == (float) ( $x['pricing']['prompt'] ?? 1 ) && 0 == (float) ( $x['pricing']['completion'] ?? 1 )
			&& ( $x['context_length'] ?? 0 ) >= 32000 && false === stripos( $x['id'], 'image' ); } );
		usort( $free, function ( $a, $b ) { return ( preg_match( '/llama|gpt-oss|gemma|qwen|deepseek|mistral/i', $b['id'] ) ?: 0 ) <=> ( preg_match( '/llama|gpt-oss|gemma|qwen|deepseek|mistral/i', $a['id'] ) ?: 0 ); } );
		foreach ( $free as $x ) { $out[] = $x['id']; }
	} else {
		$ids = array();
		foreach ( $rows as $x ) { $id = $x['id'] ?? ''; if ( $id && ! preg_match( '/whisper|guard|tts|playai|orpheus|embed/i', $id ) ) { $ids[] = $id; } }
		usort( $ids, function ( $a, $b ) { $f = function ( $i ) { return preg_match( '/70b|120b|gpt-oss|versatile/i', $i ) ? 1 : 0; }; return $f( $b ) <=> $f( $a ); } );
		$out = $ids;
	}
	return array_slice( $out, 0, 4 );
}

function tj360ca_call( $provider, $key, $prompt ) {
	$h = array( 'Content-Type' => 'application/json' );
	if ( 'gemini' === $provider ) {
		foreach ( array( 'gemini-flash-latest', 'gemini-pro-latest', 'gemini-flash-lite-latest' ) as $m ) {
			$r = wp_remote_post( "https://generativelanguage.googleapis.com/v1beta/models/$m:generateContent", array( 'timeout' => 150,
				'headers' => $h + array( 'x-goog-api-key' => $key ),
				'body' => wp_json_encode( array( 'contents' => array( array( 'parts' => array( array( 'text' => $prompt ) ) ) ),
					'generationConfig' => array( 'temperature' => 0.6, 'maxOutputTokens' => 8192 ) ) ) ) );
			if ( is_wp_error( $r ) ) { $GLOBALS['tj360ca_err'][] = "$m: " . $r->get_error_message(); continue; }
			$d = json_decode( wp_remote_retrieve_body( $r ), true );
			$t = $d['candidates'][0]['content']['parts'][0]['text'] ?? '';
			if ( $t ) { return array( $t, "gemini:$m" ); }
			$GLOBALS['tj360ca_err'][] = "$m: HTTP " . wp_remote_retrieve_response_code( $r ) . ' ' . substr( preg_replace( '/\s+/', ' ', (string) ( $d['error']['message'] ?? '' ) ), 0, 120 );
		}
		return array( '', '' );
	}
	$url = 'openrouter' === $provider ? 'https://openrouter.ai/api/v1/chat/completions' : 'https://api.groq.com/openai/v1/chat/completions';
	foreach ( tj360ca_models( $provider, $key ) as $m ) {
		$r = wp_remote_post( $url, array( 'timeout' => 150, 'headers' => $h + array( 'Authorization' => 'Bearer ' . $key ),
			'body' => wp_json_encode( array( 'model' => $m, 'temperature' => 0.6, 'max_tokens' => 7000,
				'messages' => array( array( 'role' => 'user', 'content' => $prompt ) ) ) ) ) );
		if ( is_wp_error( $r ) ) { $GLOBALS['tj360ca_err'][] = "$m: " . $r->get_error_message(); continue; }
		$raw = wp_remote_retrieve_body( $r ); $d = json_decode( $raw, true );
		$t = $d['choices'][0]['message']['content'] ?? '';
		if ( $t ) { return array( $t, "$provider:$m" ); }
		$GLOBALS['tj360ca_err'][] = "$m: HTTP " . wp_remote_retrieve_response_code( $r ) . ' ' . substr( preg_replace( '/\s+/', ' ', (string) ( $d['error']['message'] ?? $raw ) ), 0, 120 );
	}
	return array( '', '' );
}

function tj360ca_clean( $t ) {
	$t = preg_replace( '/^```(?:html)?\s*|\s*```$/', '', trim( $t ) );
	$t = preg_replace( '#<(script|style|iframe)\b.*?</\1>#is', '', $t );
	$t = preg_replace( '/\sstyle="[^"]*"/', '', $t );
	$t = preg_replace( '#</?(html|body|head)[^>]*>#i', '', $t );
	return trim( $t );
}

function tj360ca_check( $b ) {
	$txt = wp_strip_all_tags( $b ); $words = str_word_count( $txt ); $p = array();
	if ( $words < 1200 ) { $p[] = "only $words words"; }
	if ( substr_count( $b, '<h2' ) < 5 ) { $p[] = 'fewer than 5 sections'; }
	if ( false === strpos( $b, '<table' ) ) { $p[] = 'no table'; }
	if ( preg_match_all( '/\b\d{1,3}(?:\.\d+)?\s?%/', $txt ) > 3 ) { $p[] = 'many percentages (possible invented statistics)'; }
	if ( preg_match( '/as an ai|language model/i', $b ) ) { $p[] = 'mentions being an AI'; }
	return array( $words, $p );
}


/* ---- Pictures: free Pexels / Pixabay photos, saved to the media library, credited ---- */
function tj360ca_photos( $keys, $q, $n ) {
	$out = array();
	if ( ! empty( $keys['pexels'] ) ) {
		$r = wp_remote_get( 'https://api.pexels.com/v1/search?orientation=landscape&per_page=' . (int) $n . '&query=' . rawurlencode( $q ), array( 'timeout' => 30, 'headers' => array( 'Authorization' => $keys['pexels'] ) ) );
		if ( ! is_wp_error( $r ) ) { foreach ( (array) ( json_decode( wp_remote_retrieve_body( $r ), true )['photos'] ?? array() ) as $ph ) {
			$out[] = array( 'id' => 'px' . $ph['id'], 'url' => $ph['src']['large'] ?? '', 'credit' => 'Photo by ' . ( $ph['photographer'] ?? 'Pexels' ) . ' on Pexels', 'alt' => $ph['alt'] ?? $q ); } }
	}
	if ( count( $out ) < $n && ! empty( $keys['pixabay'] ) ) {
		$r = wp_remote_get( 'https://pixabay.com/api/?image_type=photo&orientation=horizontal&safesearch=true&min_width=1000&per_page=' . max( 3, (int) $n ) . '&key=' . rawurlencode( $keys['pixabay'] ) . '&q=' . rawurlencode( $q ), array( 'timeout' => 30 ) );
		if ( ! is_wp_error( $r ) ) { foreach ( (array) ( json_decode( wp_remote_retrieve_body( $r ), true )['hits'] ?? array() ) as $h ) {
			$out[] = array( 'id' => 'pb' . $h['id'], 'url' => $h['largeImageURL'] ?? $h['webformatURL'], 'credit' => 'Image by ' . ( $h['user'] ?? 'Pixabay' ) . ' from Pixabay', 'alt' => $q ); } }
	}
	return $out;
}

function tj360ca_attach( $post_id, $ph, $alt ) {
	if ( empty( $ph['url'] ) ) { return 0; }
	require_once ABSPATH . 'wp-admin/includes/file.php'; require_once ABSPATH . 'wp-admin/includes/media.php'; require_once ABSPATH . 'wp-admin/includes/image.php';
	$tmp = download_url( $ph['url'], 40 ); if ( is_wp_error( $tmp ) ) { return 0; }
	$aid = media_handle_sideload( array( 'name' => sanitize_file_name( sanitize_title( $alt ) . '-' . $ph['id'] . '.jpg' ), 'tmp_name' => $tmp ), $post_id, $alt );
	if ( is_wp_error( $aid ) ) { @unlink( $tmp ); return 0; }
	update_post_meta( $aid, '_wp_attachment_image_alt', $alt );
	return (int) $aid;
}

/* Cover plus up to 5 related pictures after the first sections. Safe to run on a post that has none. */
function tj360ca_add_images( $post_id, $photoq, $title ) {
	$keys = get_option( 'ai_engine_keys', array() ); if ( empty( $keys['pexels'] ) && empty( $keys['pixabay'] ) ) { return 'no photo key saved'; }
	$content = get_post_field( 'post_content', $post_id ); if ( false !== strpos( $content, 'tj-fig' ) ) { return 'already has pictures'; }
	$pool = tj360ca_photos( $keys, $photoq, 8 );
	$seen = array(); foreach ( $pool as $p ) { $seen[ $p['id'] ] = $p; } $pool = array_values( $seen );
	if ( count( $pool ) < 3 ) { foreach ( tj360ca_photos( $keys, wp_trim_words( $title, 3, '' ), 6 ) as $p ) { $seen[ $p['id'] ] = $p; } $pool = array_values( $seen ); }
	if ( ! $pool ) { return 'no photos found'; }
	$figs = array(); $cover = 0;
	foreach ( array_slice( $pool, 0, 6 ) as $i => $ph ) {
		$aid = tj360ca_attach( $post_id, $ph, $title . ' - illustration ' . ( $i + 1 ) ); if ( ! $aid ) { continue; }
		if ( ! $cover ) { $cover = $aid; set_post_thumbnail( $post_id, $aid ); continue; }
		$figs[] = '<figure class="tj-fig"><img src="' . esc_url( wp_get_attachment_image_url( $aid, 'large' ) ) . '" alt="' . esc_attr( $title . ' - illustration ' . ( $i + 1 ) ) . '" loading="lazy"><figcaption>' . esc_html( $ph['credit'] ) . '</figcaption></figure>';
	}
	if ( $figs ) {
		preg_match_all( '/<h2\b/i', $content, $m, PREG_OFFSET_CAPTURE ); $offs = array_slice( array_column( $m[0], 1 ), 0, count( $figs ) + 0 );
		$ins = array();
		foreach ( $offs as $k => $o ) { $e = stripos( $content, '</p>', $o ); if ( false !== $e && isset( $figs[ $k ] ) ) { $ins[ $e + 4 ] = $figs[ $k ]; } }
		krsort( $ins ); foreach ( $ins as $pos => $f ) { $content = substr( $content, 0, $pos ) . $f . substr( $content, $pos ); }
		kses_remove_filters(); wp_update_post( array( 'ID' => $post_id, 'post_content' => $content ) ); kses_init_filters();
	}
	return 'cover ' . ( $cover ? 'yes' : 'no' ) . ', ' . count( $figs ) . ' pictures in text';
}

function tj360ca_next_topic() {
	global $wpdb; $topics = tj360ca_topics(); if ( ! $topics ) { return null; }
	$done = array_map( 'strtolower', $wpdb->get_col( "SELECT post_title FROM {$wpdb->posts} WHERE post_type='post' AND post_status IN ('publish','draft','pending','future','private')" ) );
	$max = 0; foreach ( $topics as $c ) { $max = max( $max, count( $c['items'] ) ); }
	for ( $i = 0; $i < $max; $i++ ) { foreach ( $topics as $c ) {
		if ( isset( $c['items'][ $i ] ) && ! in_array( strtolower( $c['items'][ $i ][0] ), $done, true ) ) { return array( $c, $c['items'][ $i ] ); }
	} }
	return null;
}

function tj360ca_cat( $name, $slug ) {
	$t = get_term_by( 'slug', $slug, 'category' ); if ( $t ) { return (int) $t->term_id; }
	$n = wp_insert_term( $name, 'category', array( 'slug' => $slug, 'parent' => TJ360CA_CAREER_CAT ) );
	return is_wp_error( $n ) ? 0 : (int) $n['term_id'];
}

/* $dry: generate and check only, save nothing. Returns a status array. */
function tj360ca_run( $dry = false, $force = false ) {
	@set_time_limit( 300 );
	$mode = get_option( 'tj360ca_mode', 'draft' );
	if ( 'off' === $mode && ! $dry ) { return array( 'ok' => false, 'msg' => 'engine is off' ); }
	if ( ! $dry && ! $force && get_transient( 'tj360ca_today' ) ) { return array( 'ok' => false, 'msg' => 'already ran today' ); }
	if ( get_transient( 'tj360ca_lock' ) ) { return array( 'ok' => false, 'msg' => 'another run in progress' ); }
	set_transient( 'tj360ca_lock', 1, 600 );
	$keys = get_option( 'ai_engine_keys', array() ); if ( ! is_array( $keys ) ) { $keys = array(); }
	$nt = tj360ca_next_topic();
	if ( ! $nt ) { delete_transient( 'tj360ca_lock' ); return array( 'ok' => false, 'msg' => 'no topics left' ); }
	list( $c, $tp ) = $nt; $title = $tp[0];
	$body = ''; $used = ''; $words = 0; $problems = array( 'no AI key saved' ); $tried = array( 'keys saved for: ' . ( implode( ', ', array_keys( array_filter( $keys ) ) ) ?: 'none' ) );
	foreach ( array( 'gemini', 'openrouter', 'groq' ) as $p ) {
		if ( empty( $keys[ $p ] ) ) { continue; }
		for ( $a = 0; $a < 2; $a++ ) {
			$GLOBALS['tj360ca_err'] = array();
			list( $t, $m ) = tj360ca_call( $p, $keys[ $p ], tj360ca_prompt( $title, $tp[1] ) );
			if ( ! $t ) { $tried[] = "$p: no answer - " . implode( ' ; ', (array) $GLOBALS['tj360ca_err'] ); break; }
			$body = tj360ca_clean( $t ); list( $words, $problems ) = tj360ca_check( $body ); $used = $m;
			$tried[] = "$m: $words words " . ( $problems ? implode( ', ', $problems ) : 'ok' );
			if ( ! $problems ) { break 2; }
		}
	}
	delete_transient( 'tj360ca_lock' );
	$res = array( 'ok' => false, 'title' => $title, 'model' => $used, 'words' => $words, 'problems' => $problems, 'tried' => $tried );
	if ( $problems ) { tj360ca_log( "NOT SAVED '$title': " . implode( ' | ', $tried ) ); return $res; }
	if ( $dry ) { $res['ok'] = true; $res['msg'] = 'dry run ok, nothing saved'; return $res; }
	$style = '';
	$unused = '<style>.tj-key{background:#f5f3ff;border-left:4px solid #7c3aed;padding:14px 18px;border-radius:0 8px 8px 0;margin:20px 0}.tj-key ul{margin:8px 0 0}.entry-content table{width:100%;border-collapse:collapse;margin:18px 0}.entry-content th,.entry-content td{border:1px solid #e2e8f0;padding:10px;text-align:left}.entry-content thead th{background:#f1f5f9}</style>';
	$note = '<div class="tj-note" style="margin-top:24px;padding:14px 16px;border:1px solid #e2e8f0;border-radius:10px;background:#f8fafc;font-size:15px"><p style="margin:0"><strong>How this guide was made:</strong> drafted with the help of AI tools from an outline set by TechJobs360, then checked automatically for length, structure and figures before publishing. It is general career information, not legal, tax or financial advice. Spotted a mistake? Email <a href="mailto:hello@techjobs360.com">hello@techjobs360.com</a>. See our <a href="/editorial-standards/">editorial standards</a>.</p></div>';
	kses_remove_filters();
	$id = wp_insert_post( array( 'post_title' => $title, 'post_content' => $style . $body . $note, 'post_status' => ( 'publish' === $mode && ( ! empty( $keys['pexels'] ) || ! empty( $keys['pixabay'] ) ) ? 'publish' : 'draft' ),
		'post_type' => 'post', 'post_category' => array_filter( array( TJ360CA_CAREER_CAT, tj360ca_cat( $c['name'], $c['slug'] ) ) ),
		'post_excerpt' => wp_trim_words( wp_strip_all_tags( explode( '</p>', $body )[0] ), 45 ) ), true );
	kses_init_filters();
	if ( is_wp_error( $id ) ) { tj360ca_log( 'SAVE FAILED: ' . $id->get_error_message() ); return $res + array( 'msg' => 'save failed' ); }
	set_transient( 'tj360ca_today', 1, 20 * HOUR_IN_SECONDS );
	$mode = get_post_status( $id );
	$pics = tj360ca_add_images( $id, $tp[2] ?? $title, $title );
	tj360ca_log( "SAVED $mode #$id '$title' by $used ($words words); pictures: $pics" );
	return array( 'ok' => true, 'id' => $id, 'mode' => $mode, 'title' => $title, 'model' => $used, 'words' => $words, 'pictures' => $pics );
}

add_action( 'tj360ca_daily', function () { tj360ca_run( false, false ); } );
add_action( 'init', function () {
	if ( ! wp_next_scheduled( 'tj360ca_daily' ) ) { wp_schedule_event( time() + 600, 'daily', 'tj360ca_daily' ); }
} );
add_action( 'rest_api_init', function () {
	register_rest_route( 'tj360/v1', '/career', array( 'methods' => 'POST', 'permission_callback' => function () { return current_user_can( 'manage_options' ); },
		'callback' => function ( $req ) {
			$a = $req->get_param( 'action' );
			if ( 'mode' === $a ) { $m = $req->get_param( 'mode' ); if ( in_array( $m, array( 'draft', 'publish', 'off' ), true ) ) { update_option( 'tj360ca_mode', $m ); } return array( 'mode' => get_option( 'tj360ca_mode', 'draft' ) ); }
			if ( 'log' === $a ) { return array( 'mode' => get_option( 'tj360ca_mode', 'draft' ), 'log' => get_option( 'tj360ca_log', array() ) ); }
			if ( 'upgrade' === $a ) {
				$id = (int) $req->get_param( 'id' ); $post = get_post( $id ); if ( ! $post ) { return array( 'ok' => false, 'msg' => 'no such post' ); }
				$c = preg_replace( '#<style>.*?</style>#is', '', $post->post_content ); $c = preg_replace( '/\.tj-key\{.*?thead th\{[^}]*\}/s', '', $c );
				kses_remove_filters(); wp_update_post( array( 'ID' => $id, 'post_content' => trim( $c ) ) ); kses_init_filters();
				$q = $req->get_param( 'photoq' ) ?: $post->post_title;
				$pics = tj360ca_add_images( $id, $q, $post->post_title );
				if ( $req->get_param( 'publish' ) ) { wp_update_post( array( 'ID' => $id, 'post_status' => 'publish' ) ); }
				return array( 'ok' => true, 'id' => $id, 'pictures' => $pics, 'status' => get_post_status( $id ), 'link' => get_permalink( $id ) );
			}
			return tj360ca_run( 'dry' === $a, 'now' === $a );
		} ) );
} );
}
