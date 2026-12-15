/**
 * TJ360 - article layout and apply box (2 Dec 2026). Undo: switch this snippet off.
 *
 * 1. Blog articles are read as articles, not jobs. Snippet 206 treats every post as a
 *    job: "Verified Opening", a "Hiring Alert" share text, a sticky "Apply Now" bar,
 *    job markup for Google (JobPosting) and an ad above the article. For posts that
 *    are not jobs (career guides and other articles) this swaps in an article layout:
 *    share row, long paragraphs broken into readable ones, ads only between sections
 *    (never above the headline or the opening), and links to jobs and tools at the end.
 *    Job pages and old job-copy posts keep 206's job layout untouched.
 * 2. Job pages: the "Apply on the employer's site" link inside the apply box lost its
 *    colours when WP Job Manager saved the job (its gradient style is stripped), so it
 *    showed as white text with dashed underlines and the real button sat below the box.
 *    The link is styled as the green button again, and the duplicate button below is
 *    hidden only when the box has a working link.
 * 3. Sharing: FS Poster's job template ("Hiring: ... Apply") is replaced, for articles
 *    only, with an article message before it is sent.
 */
if ( ! function_exists( 'tj360a_is_job' ) ) {

function tj360a_is_job( $p = null ) {
	$p = get_post( $p );
	if ( ! $p ) { return false; }
	if ( 'job_listing' === $p->post_type ) { return true; }
	if ( 'post' !== $p->post_type ) { return false; }
	foreach ( wp_get_post_categories( $p->ID ) as $c ) {             // Career Guide and its sub-categories
		if ( 245 === (int) $c || cat_is_ancestor_of( 245, (int) $c ) ) { return false; }
	}
	foreach ( array( '_company_name', 'fsp_employer', '_application', '_job_location' ) as $k ) {
		if ( '' !== (string) get_post_meta( $p->ID, $k, true ) ) { return true; }
	}
	if ( preg_match( '~class=["\'](?:tj-apply|tj-facts|tj360-spec-card|tj360-job)\b~', $p->post_content ) ) { return true; }
	return (bool) preg_match( '~\S\s+at\s+\S~', $p->post_title );        // old job-copy posts: "Role at Company"
}

function tj360a_ad( $extra ) {
	return '<div class="tj360-ad-slot tj360-ad-slot-incontent ' . esc_attr( $extra ) . '"><span class="tj360-ad-label">Advertisement</span>'
		. '<ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-8459363476525914" data-ad-slot="8878282853"'
		. ' data-ad-format="auto" data-full-width-responsive="true"></ins>'
		. '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>';
}

/** Break paragraphs longer than ~80 words into paragraphs of about three sentences. */
function tj360a_split_paras( $html ) {
	$out = preg_replace_callback( '~<p(\s[^>]*)?>(.*?)</p>~is', function ( $m ) {
		$inner = $m[2];
		if ( preg_match( '~<(?:div|ul|ol|table|h[1-6]|figure|blockquote|p|script|iframe|img)\b~i', $inner ) ) { return $m[0]; }
		if ( str_word_count( wp_strip_all_tags( $inner ) ) <= 80 ) { return $m[0]; }
		$parts = preg_split( '~(?<=[.!?])\s+(?=[A-Z0-9"\'(<])~u', $inner );
		if ( ! $parts || count( $parts ) < 4 ) { return $m[0]; }
		$chunks = array(); $buf = array();
		foreach ( $parts as $s ) {
			$buf[] = $s;
			if ( count( $buf ) >= 3 || ( count( $buf ) >= 2 && str_word_count( wp_strip_all_tags( implode( ' ', $buf ) ) ) >= 55 ) ) { $chunks[] = implode( ' ', $buf ); $buf = array(); }
		}
		if ( $buf ) {
			if ( $chunks && count( $buf ) === 1 ) { $chunks[ count( $chunks ) - 1 ] .= ' ' . $buf[0]; } else { $chunks[] = implode( ' ', $buf ); }
		}
		foreach ( $chunks as $c ) {   // never cut through an inline tag
			foreach ( array( 'a', 'strong', 'em', 'b', 'i', 'span', 'sub', 'sup', 'code' ) as $t ) {
				if ( preg_match_all( '~<' . $t . '\b~i', $c ) !== preg_match_all( '~</' . $t . '>~i', $c ) ) { return $m[0]; }
			}
		}
		$attr = isset( $m[1] ) ? $m[1] : '';
		return '<p' . $attr . '>' . implode( '</p><p' . $attr . '>', $chunks ) . '</p>';
	}, $html );
	return null === $out ? $html : $out;
}

/** Ads between sections only: before the 2nd and 5th h2 (or after the 4th and 10th paragraph). */
function tj360a_place_ads( $html ) {
	$spots = array();
	if ( preg_match_all( '~<h2\b~i', $html, $h, PREG_OFFSET_CAPTURE ) && count( $h[0] ) >= 3 ) {
		$spots[] = $h[0][1][1];
		if ( count( $h[0] ) >= 6 ) { $spots[] = $h[0][4][1]; }
	} elseif ( preg_match_all( '~</p>~i', $html, $p, PREG_OFFSET_CAPTURE ) && count( $p[0] ) >= 7 ) {
		$spots[] = $p[0][3][1] + 4;
		if ( count( $p[0] ) >= 14 ) { $spots[] = $p[0][9][1] + 4; }
	}
	rsort( $spots );
	foreach ( $spots as $i => $at ) {
		$html = substr( $html, 0, $at ) . tj360a_ad( 'tj360a-ad-' . ( count( $spots ) - $i ) ) . substr( $html, $at );
	}
	return $html;
}

function tj360a_article( $content ) {
	if ( is_admin() || ! is_singular( 'post' ) || ! is_main_query() ) { return $content; }
	$post = get_post();
	if ( ! $post || tj360a_is_job( $post ) ) { return $content; }
	$content = preg_replace( '~<script type=[\'"]application/ld\+json[\'"][^>]*>.*?</script>~si', '', $content );
	$content = tj360a_split_paras( $content );
	$content = tj360a_place_ads( $content );
	$url = get_permalink( $post ); $title = wp_strip_all_tags( get_the_title( $post ) );
	$share = '<div class="tj360-share-bar tj360a-share google-anno-skip" data-google-anno-skip="true">'
		. '<span class="tj360a-share-label">Share this article:</span>'
		. '<a href="https://www.linkedin.com/sharing/share-offsite/?url=' . rawurlencode( $url ) . '" target="_blank" rel="noopener" class="tj360a-btn-li">LinkedIn</a>'
		. '<a href="https://api.whatsapp.com/send?text=' . rawurlencode( $title . ' ' . $url ) . '" target="_blank" rel="noopener" class="tj-btn-share-wa">WhatsApp</a>'
		. '<a href="https://t.me/share/url?url=' . rawurlencode( $url ) . '&text=' . rawurlencode( $title ) . '" target="_blank" rel="noopener" class="tj-btn-share-tg">Telegram</a>'
		. '</div>';
	$more = '<div class="tj360a-more google-anno-skip" data-google-anno-skip="true"><p class="tj360a-more-title">Keep going</p><div class="tj360a-chips">'
		. '<a href="' . esc_url( home_url( '/jobs/' ) ) . '">Browse open tech jobs</a>'
		. '<a href="' . esc_url( home_url( '/category/career-guide/' ) ) . '">More career guides</a>'
		. '<a href="' . esc_url( home_url( '/cv-builder/' ) ) . '">Free ATS resume maker</a>'
		. '<a href="' . esc_url( home_url( '/in-hand-salary-calculator/' ) ) . '">In-hand salary calculator</a>'
		. '<a href="https://t.me/techjobs360" target="_blank" rel="noopener">Daily jobs on Telegram</a>'
		. '</div></div>';
	return $share . $content . tj360a_ad( 'tj360a-ad-end' ) . $more;
}

/** 206's head block, minus its JobPosting and job breadcrumb markup, on articles. */
function tj360a_head_without_job_schema() {
	ob_start();
	tj360_human_design_and_schemas_head();
	$o = (string) ob_get_clean();
	$cut = strpos( $o, '<!-- TechJobs360 Google Rich Results & Schema -->' );
	echo false === $cut ? $o : substr( $o, 0, $cut );
}

add_action( 'wp', function () {
	if ( is_admin() || ! is_singular( 'post' ) || tj360a_is_job( get_queried_object_id() ) ) { return; }
	if ( false !== has_filter( 'the_content', 'tj360_human_formatter_and_monetizer' ) ) {
		remove_filter( 'the_content', 'tj360_human_formatter_and_monetizer', 25 );
	}
	add_filter( 'the_content', 'tj360a_article', 25 );
	if ( function_exists( 'tj360_human_design_and_schemas_head' ) && false !== has_action( 'wp_head', 'tj360_human_design_and_schemas_head' ) ) {
		remove_action( 'wp_head', 'tj360_human_design_and_schemas_head', 1 );
		add_action( 'wp_head', 'tj360a_head_without_job_schema', 1 );
	}
}, 20 );

add_action( 'wp_head', function () {
	if ( is_admin() ) { return; }
	$css = '';
	if ( is_singular( 'job_listing' ) || ( is_singular( 'post' ) && tj360a_is_job( get_queried_object_id() ) ) ) {
		// The apply box: a real green button inside the box, and no second button under it.
		// Specific selectors so the theme's own link rules (which drop the button's background) lose.
		$b = 'html body .job_description .tj-apply';
		$css .= $b . '{text-align:center}'
			. $b . ' a[href]{display:inline-block!important;background:var(--tj360-btn,#15803d)!important;background-image:none!important;color:#fff!important;-webkit-text-fill-color:#fff!important;text-decoration:none!important;'
			. 'padding:14px 34px!important;border-radius:10px!important;font-weight:800!important;font-size:17px!important;line-height:1.3!important;border:0!important;box-shadow:none!important;margin:6px 0 2px!important;opacity:1!important}'
			. $b . ' a[href]:hover,' . $b . ' a[href]:focus{background:var(--tj360-btn-hover,#166534)!important;color:#fff!important}'
			. 'html body .job_description:has(.tj-apply a[href^="http"])~.job_application{display:none!important}'
			. '@media(max-width:600px){' . $b . '{padding:22px 16px!important}' . $b . ' a[href]{display:block!important;width:100%!important;box-sizing:border-box!important}}';
	} elseif ( is_singular( 'post' ) ) {
		$css .= '.tj360a-share{display:flex!important;flex-wrap:wrap;gap:8px!important;align-items:center;margin:18px 0 22px!important;padding:0!important;background:none!important;border:0!important}'
			. '.tj360a-share-label{color:#475569;font-weight:600;font-size:13.5px;margin-right:4px;flex:0 0 auto}'
			. '.tj360a-share a{display:inline-block!important;flex:0 0 auto!important;width:auto!important;padding:6px 14px!important;border-radius:18px!important;font-size:13.5px!important;font-weight:600!important;line-height:1.4!important;text-decoration:none!important;color:#fff!important;min-height:0!important}'
			. '.single-post .tj-toc ol{list-style:none!important;margin:0!important;padding:0!important}.single-post .tj-toc li{margin:6px 0}'
			. '.tj360a-btn-li{background:#0a66c2}'
			. '.tj360a-more{margin:34px 0 10px;padding-top:20px;border-top:1px solid #e2e8f0}'
			. '.tj360a-more-title{margin:0 0 10px!important;font-size:14px!important;font-weight:700;color:#475569;text-transform:uppercase;letter-spacing:.04em}'
			. '.tj360a-chips{display:flex;flex-wrap:wrap;gap:8px}'
			. '.tj360a-chips a{display:inline-block;padding:9px 15px;border:1px solid #cbd5e1;border-radius:20px;font-size:14px;font-weight:600;color:#0f172a!important;text-decoration:none!important;background:#fff}'
			. '.tj360a-chips a:hover{border-color:#16a34a;color:#15803d!important}'
			. '.single-post .entry-content p,.single-post .entry-content li{font-size:17px;line-height:1.75}'
			. '.single-post .entry-content p{margin:0 0 1.15em}'
			. '.single-post .entry-content h2{margin:1.8em 0 .6em;line-height:1.3}'
			. '.single-post .entry-content h3{margin:1.4em 0 .5em;line-height:1.35}'
			. '.single-post .entry-content .tj360-ad-slot{margin:28px 0!important}';
	}
	if ( $css ) { echo '<style id="tj360a-css">' . $css . '</style>'; }
}, 100 );

/**
 * The apply box, fixed in the page itself so it does not depend on stylesheets loading
 * (on phones the combined CSS can arrive late, and a theme rule with !important drops the
 * link's background). Inline !important beats any stylesheet rule.
 */
function tj360a_apply_box_html( $html ) {
	$i = strpos( $html, 'class="tj-apply google-anno-skip' );
	if ( false === $i ) { return $html; }
	if ( ! preg_match( '~<a\s[^>]*>~', $html, $m, PREG_OFFSET_CAPTURE, $i ) || $m[0][1] - $i > 4000 ) { return $html; }
	$tag = $m[0][0];
	$new = preg_replace( '~\sstyle=("|\')[^"\']*\1~', '', $tag );
	$new = preg_replace( '~^<a\s~', '<a class="tj360a-applybtn" style="display:inline-block !important;background:var(--tj360-btn,#15803d) !important;background-image:none !important;'
		. 'color:#ffffff !important;-webkit-text-fill-color:#ffffff !important;text-decoration:none !important;padding:14px 30px !important;border-radius:10px !important;'
		. 'font-weight:800 !important;font-size:17px !important;line-height:1.3 !important;border:0 !important;box-shadow:none !important;max-width:100%;box-sizing:border-box;margin:4px 0" ', $new );
	$html = substr_replace( $html, $new, $m[0][1], strlen( $tag ) );
	if ( preg_match( '~href=["\']https?://~', $tag ) ) {   // one working button is enough: hide the second one under the box
		$html = preg_replace( '~<div class="job_application application">~', '<div class="job_application application" style="display:none">', $html, 1 );
	}
	return $html;
}
add_action( 'template_redirect', function () {
	if ( is_admin() || is_feed() ) { return; }
	if ( is_singular( 'job_listing' ) || ( is_singular( 'post' ) && tj360a_is_job( get_queried_object_id() ) ) ) { ob_start( 'tj360a_apply_box_html' ); }
}, 2 );

/** Green-hydrogen news posts taken off TechJobs360 (tag moved-to-avoltium) send visitors to Avoltium. */
add_action( 'template_redirect', function () {
	if ( ! is_404() ) { return; }
	$slug = trim( (string) wp_parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	if ( '' === $slug || false !== strpos( $slug, '/' ) ) { return; }
	$q = get_posts( array( 'name' => sanitize_title( $slug ), 'post_type' => 'post', 'post_status' => 'draft', 'tag' => 'moved-to-avoltium', 'numberposts' => 1, 'fields' => 'ids' ) );
	if ( $q ) { wp_redirect( 'https://www.avoltium.in/', 301 ); exit; }
}, 1 );

/** Article message for FS Poster, written into the post's not-yet-sent shares. */
function tj360a_share_text( $post_id, $channel_id ) {
	$p = get_post( $post_id );
	$title = html_entity_decode( wp_strip_all_tags( get_the_title( $p ) ), ENT_QUOTES, 'UTF-8' );
	$points = array();
	if ( preg_match( '~class="tj-key".*?<ul>(.*?)</ul>~is', $p->post_content, $k ) && preg_match_all( '~<li[^>]*>(.*?)</li>~is', $k[1], $li ) ) {
		foreach ( array_slice( $li[1], 0, 3 ) as $x ) { $points[] = '✅ ' . trim( html_entity_decode( wp_strip_all_tags( $x ), ENT_QUOTES, 'UTF-8' ) ); }
	}
	if ( ! $points ) {
		$ex = trim( html_entity_decode( wp_strip_all_tags( get_the_excerpt( $p ) ), ENT_QUOTES, 'UTF-8' ) );
		if ( $ex ) { $points[] = wp_trim_words( $ex, 40, '…' ); }
	}
	$body = str_replace( array( '{', '}' ), array( '(', ')' ), implode( "\n", $points ) );
	$title = str_replace( array( '{', '}' ), array( '(', ')' ), $title );
	$link = in_array( (int) $channel_id, array( 13, 14 ), true ) ? '🔗 Link in bio → techjobs360.com' : '👉 Read the full guide: {post_url}';
	return "📘 New on TechJobs360: {$title}\n\n{$body}\n\n{$link}\n\n🔔 Daily tech jobs and career guides → t.me/techjobs360\n#TechJobs360 #TechCareers #CareerAdvice #JobSearch";
}

function tj360a_fix_shares( $post_id ) {
	global $wpdb;
	if ( tj360a_is_job( $post_id ) || 'post' !== get_post_type( $post_id ) ) { return; }
	$t = $wpdb->prefix . 'fsp_schedules';
	// fsp_schedules holds over a million rows: stay on the primary key, newest few thousand only.
	$max = (int) $wpdb->get_var( "SELECT MAX(id) FROM {$t}" );
	$rows = $wpdb->get_results( $wpdb->prepare( "SELECT id, channel_id, customization_data FROM {$t} WHERE id > %d AND wp_post_id = %d AND status = 'not_sent'", $max - 5000, $post_id ) );
	foreach ( (array) $rows as $r ) {
		$cd = json_decode( (string) $r->customization_data, true );
		if ( ! is_array( $cd ) || empty( $cd['post_content'] ) || false !== strpos( $cd['post_content'], 'New on TechJobs360' ) ) { continue; }
		$cd['post_content'] = tj360a_share_text( $post_id, $r->channel_id );
		if ( isset( $cd['read_more_button_text'] ) ) { $cd['read_more_button_text'] = '📖 Read on TechJobs360'; }
		$wpdb->update( $t, array( 'customization_data' => wp_json_encode( $cd, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES ) ), array( 'id' => (int) $r->id ) );
	}
}
// Shares FS Poster queued in another request: look at the newest queue rows every 3 minutes.
add_action( 'init', function () {
	if ( is_admin() || wp_doing_ajax() || get_transient( 'tj360a_fsp_sweep' ) ) { return; }
	set_transient( 'tj360a_fsp_sweep', 1, 180 );
	global $wpdb;
	$t = $wpdb->prefix . 'fsp_schedules';
	$max = (int) $wpdb->get_var( "SELECT MAX(id) FROM {$t}" );
	if ( ! $max ) { return; }
	$ids = $wpdb->get_col( $wpdb->prepare( "SELECT DISTINCT s.wp_post_id FROM {$t} s JOIN {$wpdb->posts} p ON p.ID = s.wp_post_id"
		. " WHERE s.id > %d AND s.status = 'not_sent' AND p.post_type = 'post'", $max - 2000 ) );
	foreach ( array_slice( (array) $ids, 0, 10 ) as $id ) {
		if ( ! tj360a_is_job( (int) $id ) ) { tj360a_fix_shares( (int) $id ); }
	}
}, 99 );
add_action( 'transition_post_status', function ( $new, $old, $post ) {
	if ( 'publish' === $new && 'post' === $post->post_type ) {
		$id = $post->ID;
		add_action( 'shutdown', function () use ( $id ) { tj360a_fix_shares( $id ); }, 1 );
	}
}, 10, 3 );
}
