<?php
/**
 * TJ360 - page speed and accessibility (deploy_page_speed.py). Added 12 Dec 2026.
 *
 * Lighthouse on 12 Dec 2026, homepage: phone 76 performance / 85 accessibility,
 * desktop 92 / 89. This snippet removes the causes it can fix from WordPress,
 * without touching the theme or the design:
 *
 * 1. jQuery no longer blocks the first paint on the homepage, /jobs/ and job
 *    pages. LiteSpeed already defers every other script there, so jQuery is
 *    taken off its "do not defer" list for those URLs only. (Tested in a
 *    browser: no script errors there. /post-a-job/ needs jQuery early, so it
 *    and every other URL keep the old behaviour.)
 * 2. Images: company logos are 256 px PNGs (~20 KB each) shown in a 46 px
 *    tile; they are served as 128 px WebP (~3 KB). Other uploaded JPG/PNG
 *    images get a WebP copy of the same size. Copies are made once, next to
 *    the original, at most TJ360PS_MAX_NEW per page view; the originals stay.
 * 3. Accessibility: the phone menu buttons and the category dropdown get
 *    names, the job-type tag on cards sits in a list, and five text colours
 *    are darkened just enough to reach the 4.5:1 contrast minimum.
 * 4. An old inline script that searched every element on the homepage three
 *    times for hero text that no longer exists ("fixHero") is not printed.
 * 5. The CV builder at /cv-builder/ never started: its script has raw line
 *    breaks inside quoted strings, a syntax error. They are escaped in that
 *    one script, so the builder runs.
 *
 * 6. Page titles that claim a fixed job count ("Browse 20,000+ Tech Jobs")
 *    show the real number of live jobs, rounded down to the nearest 500.
 *
 * Undo: deactivate this snippet (deploy_page_speed.py --off), then purge.
 */
if ( ! defined( 'TJ360PS_VERSION' ) ) {
	define( 'TJ360PS_VERSION', '1.0.3' );
}
if ( ! defined( 'TJ360PS_MAX_NEW' ) ) {
	define( 'TJ360PS_MAX_NEW', 12 );
}

/* 1. jQuery deferred where it is safe. ------------------------------------ */

function tj360ps_defer_jquery_here() {
	if ( is_admin() || empty( $_SERVER['REQUEST_URI'] ) ) {
		return false;
	}
	$path = (string) wp_parse_url( wp_unslash( $_SERVER['REQUEST_URI'] ), PHP_URL_PATH );
	return '/' === $path || '/jobs/' === $path || 0 === strpos( $path, '/job/' );
}

add_filter( 'litespeed_optm_js_defer_exc', function ( $list ) {
	if ( ! is_array( $list ) || ! tj360ps_defer_jquery_here() ) {
		return $list;
	}
	return array_values( array_filter( $list, function ( $item ) {
		return ! preg_match( '#^jquery(\.min)?\.js#i', trim( (string) $item ) );
	} ) );
}, 99 );

/* 2. Images. ------------------------------------------------------------- */

function tj360ps_webp_ok() {
	static $ok = null;
	if ( null === $ok ) {
		$ok = function_exists( 'wp_image_editor_supports' ) && wp_image_editor_supports( array( 'mime_type' => 'image/webp' ) );
	}
	return $ok;
}

/**
 * Smaller/WebP copy of an uploaded image URL, or '' to keep the original.
 * Logos (tj360-logo-*) become 128 px squares; others keep their size.
 */
function tj360ps_light_url( $url ) {
	static $made = 0, $seen = array(), $up = null;
	if ( isset( $seen[ $url ] ) ) {
		return $seen[ $url ];
	}
	$seen[ $url ] = '';
	if ( ! tj360ps_webp_ok() ) {
		return '';
	}
	if ( null === $up ) {
		$u  = wp_upload_dir( null, false );
		$up = array( 'url' => preg_replace( '#^https?:#', '', $u['baseurl'] ), 'dir' => $u['basedir'] );
	}
	$bare = preg_replace( '#^https?:#', '', $url );
	if ( 0 !== strpos( $bare, $up['url'] . '/' ) ) {
		return '';
	}
	$rel = substr( $bare, strlen( $up['url'] ) );
	if ( false !== strpos( $rel, '..' ) || ! preg_match( '#\.(png|jpe?g)$#i', $rel ) ) {
		return '';
	}
	$logo = (bool) preg_match( '#/tj360-logo-[a-z0-9-]+\.png$#i', $rel );
	$suffix = $logo ? '-tj128.webp' : '.tj.webp';
	$src_file = $up['dir'] . $rel;
	$out_rel  = preg_replace( '#\.(png|jpe?g)$#i', '', $rel ) . ( $logo ? $suffix : '.' . pathinfo( $rel, PATHINFO_EXTENSION ) . $suffix );
	$out_file = $up['dir'] . $out_rel;
	$out_url  = substr( $url, 0, strlen( $url ) - strlen( $rel ) ) . $out_rel;

	if ( file_exists( $out_file ) ) {
		return $seen[ $url ] = ( filesize( $out_file ) > 0 ? $out_url : '' );
	}
	if ( $made >= TJ360PS_MAX_NEW || ! is_readable( $src_file ) ) {
		return '';
	}
	$size = @getimagesize( $src_file );
	if ( ! $size || $size[0] > 2600 || $size[1] > 2600 || filesize( $src_file ) < 6000 ) {
		return '';
	}
	$made++;
	$ed = wp_get_image_editor( $src_file );
	if ( is_wp_error( $ed ) ) {
		@file_put_contents( $out_file, '' ); // remember the failure: empty file = keep original
		return '';
	}
	if ( $logo && ( $size[0] > 128 || $size[1] > 128 ) ) {
		$ed->resize( 128, 128, false );
	}
	$ed->set_quality( $logo ? 90 : 80 );
	$res = $ed->save( $out_file, 'image/webp' );
	if ( is_wp_error( $res ) || ! file_exists( $out_file ) ) {
		@file_put_contents( $out_file, '' );
		return '';
	}
	// A WebP copy that is not smaller is not worth serving.
	if ( ! $logo && filesize( $out_file ) >= filesize( $src_file ) ) {
		@file_put_contents( $out_file, '' );
		return '';
	}
	return $seen[ $url ] = $out_url;
}

function tj360ps_rewrite_img( $tag ) {
	if ( false !== stripos( $tag, 'data-tj360ps' ) ) {
		return $tag;
	}
	$tag = preg_replace_callback( '#\b(src|data-src)=(["\'])([^"\']+)\2#i', function ( $m ) {
		$new = tj360ps_light_url( html_entity_decode( $m[3] ) );
		return $new ? $m[1] . '=' . $m[2] . esc_url( $new ) . $m[2] : $m[0];
	}, $tag );
	$tag = preg_replace_callback( '#\b(srcset|data-srcset)=(["\'])([^"\']+)\2#i', function ( $m ) {
		$parts = array_map( 'trim', explode( ',', $m[3] ) );
		foreach ( $parts as &$p ) {
			$bits = preg_split( '#\s+#', $p, 2 );
			$new  = tj360ps_light_url( html_entity_decode( $bits[0] ) );
			if ( $new ) {
				$p = esc_url( $new ) . ( isset( $bits[1] ) ? ' ' . $bits[1] : '' );
			}
		}
		return $m[1] . '=' . $m[2] . implode( ', ', $parts ) . $m[2];
	}, $tag );
	return $tag;
}

/* 3 + 4. Markup fixes, applied to the finished page. --------------------- */

/** Escape raw line breaks inside '...' and "..." strings of a script (comments, `...` left alone). */
function tj360ps_js_string_newlines( $js ) {
	$out = '';
	$n   = strlen( $js );
	$q   = '';
	for ( $i = 0; $i < $n; $i++ ) {
		$c = $js[ $i ];
		if ( '' === $q ) {
			if ( '/' === $c && $i + 1 < $n && '/' === $js[ $i + 1 ] ) {
				$e = strpos( $js, "\n", $i );
				$e = false === $e ? $n : $e;
				$out .= substr( $js, $i, $e - $i );
				$i = $e - 1;
				continue;
			}
			if ( '/' === $c && $i + 1 < $n && '*' === $js[ $i + 1 ] ) {
				$e = strpos( $js, '*/', $i + 2 );
				$e = false === $e ? $n : $e + 2;
				$out .= substr( $js, $i, $e - $i );
				$i = $e - 1;
				continue;
			}
			if ( '"' === $c || "'" === $c || '`' === $c ) {
				$q = $c;
			}
			$out .= $c;
			continue;
		}
		if ( '\\' === $c && $i + 1 < $n ) {
			$out .= $c . $js[ ++$i ];
			continue;
		}
		if ( $c === $q ) {
			$q = '';
		} elseif ( '`' !== $q && ( "\n" === $c || "\r" === $c ) ) {
			if ( "\r" === $c && $i + 1 < $n && "\n" === $js[ $i + 1 ] ) {
				$i++;
			}
			$c = '\\n';
		}
		$out .= $c;
	}
	return $out;
}

function tj360ps_filter_html( $html ) {
	if ( stripos( $html, '<html' ) === false ) {
		return $html;
	}
	// Phone menu buttons have an icon but no text.
	$html = preg_replace( '#<button class="toggle-btn"(?![^>]*aria-label)#', '<button class="toggle-btn" aria-label="Open menu"', $html );
	$html = preg_replace( '#<button class="close close-main-nav-toggle"(?![^>]*aria-label)#', '<button class="close close-main-nav-toggle" aria-label="Close menu"', $html );
	// The category dropdown in the search box has no label.
	$html = preg_replace( '#<select id="search_category"(?![^>]*aria-label)#', '<select id="search_category" aria-label="Job category"', $html );
	foreach ( array( 'posted' => 'Date posted', 'search_job_type' => 'Job type', 'where' => 'Location', 'level' => 'Experience level' ) as $n => $label ) {
		$html = preg_replace( '#<select name="' . $n . '"(?![^>]*aria-label)#', '<select name="' . $n . '" aria-label="' . $label . '"', $html );
	}
	// Job cards print the job type as a bare <li>; give it a list to live in.
	$html = preg_replace( '#(</div>\s*)(<li class="job-type [^"]*">[^<]*</li>)(?=\s*</div>)#', '$1<ul class="tj360ps-jt">$2</ul>', $html );
	// CV builder: its script has raw line breaks inside "..." strings, so the
	// browser rejects the whole script and the builder never starts.
	if ( false !== strpos( $html, 'tjCVData' ) ) {
		$html = preg_replace_callback( '#(<script\b[^>]*>)(.*?)(</script>)#s', function ( $m ) {
			return false === strpos( $m[2], 'tjCVData' ) ? $m[0] : $m[1] . tj360ps_js_string_newlines( $m[2] ) . $m[3];
		}, $html );
	}
	// The old hero-text script (it finds nothing and costs ~0.5 s on phones).
	$html = preg_replace( '#<script\b[^>]*>\s*\(function\s*\(\)\s*\{\s*function fixHero\s*\(.*?</script>#s', '', $html );
	// Lighter images.
	if ( ! is_admin() ) {
		$html = preg_replace_callback( '#<img\b[^>]*>#i', function ( $m ) {
			return tj360ps_rewrite_img( $m[0] );
		}, $html );
	}
	return $html;
}

add_action( 'template_redirect', function () {
	if ( is_admin() || wp_doing_ajax() || is_feed() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
		return;
	}
	ob_start( 'tj360ps_filter_html' );
}, 1 );

// Listings loaded by the job board's "load more" / filters come back as JSON.
add_filter( 'job_manager_get_listings_result', function ( $result ) {
	if ( is_array( $result ) && ! empty( $result['html'] ) && is_string( $result['html'] ) ) {
		$result['html'] = preg_replace( '#(</div>\s*)(<li class="job-type [^"]*">[^<]*</li>)(?=\s*</div>)#', '$1<ul class="tj360ps-jt">$2</ul>', $result['html'] );
		$result['html'] = preg_replace_callback( '#<img\b[^>]*>#i', function ( $m ) {
			return tj360ps_rewrite_img( $m[0] );
		}, $result['html'] );
	}
	return $result;
} );

add_action( 'wp_head', function () {
	if ( is_admin() ) {
		return;
	}
	echo '<style id="tj360ps-css">'
		. 'ul.tj360ps-jt{display:contents;list-style:none;margin:0;padding:0}'
		// Search button: white on a slightly deeper green (5.0:1).
		. '.jobscout_job_filters .search_submit input[type=submit],.search_jobs .search_submit input[type=submit]{background-color:#15803d!important;color:#fff!important}'
		. '.jobscout_job_filters .search_submit input[type=submit]:hover{background-color:#166534!important}'
		. '.tj-home-more a{background-color:#15803d!important;color:#fff!important}'
		. '.tj-home-more a:hover{background-color:#166534!important}'
		. 'html body .tj360-ad-slot span.tj360-ad-label,html body span.tj360-ad-label{color:#64748b!important}'
		// Header "Post Jobs" button: white on the deeper green.
		. 'html body .menu-wrap .btn-wrap a.btn{background-color:#15803d!important;border-color:#15803d!important;color:#fff!important}'
		. 'html body .menu-wrap .btn-wrap a.btn:hover{background-color:#166534!important}'
		. 'a.tj-art-all,#tj-from-avoltium a{color:#166534!important}'
		. 'notification_time.notification_time{color:#595959!important}'
		// Footer logo widget: the "Rounded" image style cut the wide logo into a big white oval.
		. '.widget_media_image figure.is-style-rounded img{border-radius:12px!important;width:180px!important;max-width:60%!important;height:auto!important}'
		. '</style>' . "\n";
}, 99 );

/* 6. Honest job count in the /jobs/ page title ("Browse 20,000+" was set by
 *    hand when the board had ~3,300 jobs). Rounded down to the nearest 500. */
function tj360ps_job_count_label() {
	$n = get_transient( 'tj360ps_jobcount' );
	if ( false === $n ) {
		$c = wp_count_posts( 'job_listing' );
		$n = isset( $c->publish ) ? (int) $c->publish : 0;
		set_transient( 'tj360ps_jobcount', $n, 6 * HOUR_IN_SECONDS );
	}
	$n = (int) $n;
	return $n >= 1000 ? number_format( (int) ( floor( $n / 500 ) * 500 ) ) . '+' : ( $n > 0 ? (string) $n : '' );
}
function tj360ps_fix_count( $text ) {
	$label = tj360ps_job_count_label();
	if ( ! is_string( $text ) || '' === $label ) {
		return $text;
	}
	return preg_replace( '/\b\d{1,3}(?:,\d{3})+\+?(?=\s+(?:Tech\s+)?Jobs\b)/i', $label, $text );
}
foreach ( array( 'rank_math/frontend/title', 'rank_math/opengraph/facebook/og_title', 'rank_math/opengraph/twitter/title', 'pre_get_document_title' ) as $tj360ps_hook ) {
	add_filter( $tj360ps_hook, 'tj360ps_fix_count', 1000 );
}

// Purge the page cache once when this snippet's version changes.
add_action( 'init', function () {
	if ( get_option( 'tj360ps_version' ) === TJ360PS_VERSION ) {
		return;
	}
	update_option( 'tj360ps_version', TJ360PS_VERSION, false );
	do_action( 'litespeed_purge_all' );
}, 20 );
