<?php
/**
 * TJ360 Career News - India and World, like LinkedIn's Daily Rundown.
 *
 * Every 2 hours the site's own scheduler reads free public RSS feeds from
 * Indian and international publishers, keeps the stories about jobs, hiring,
 * layoffs, pay, skills, visas and the workplace, and stores the headlines.
 * Each card shows the publisher's logo and name, the headline, the short
 * excerpt the publisher puts in its own feed, how long ago it was published,
 * and links to the full story on the publisher's site. No article text or
 * photos are copied.
 *
 * [tj360_career_news]                       India and World tabs (the /career-news/ page)
 * [tj360_career_news region="india" limit="10"]
 * On the homepage, a compact strip with the 3 latest from each sits above the articles.
 *
 * Publisher logos are fetched once, stored in uploads/tj360-news/ and served
 * from this site, so visitors' browsers never call a third party.
 * Installed by deploy_career_news.py. Undo: deactivate the snippet.
 */
if ( ! defined( 'ABSPATH' ) ) { return; }
if ( ! defined( 'TJ360CN_VERSION' ) ) {
define( 'TJ360CN_VERSION', '1.0.0' );
define( 'TJ360CN_MAX_AGE_DAYS', 7 );
define( 'TJ360CN_PER_REGION', 40 );

/** mode 'all' = a careers/workplace feed (all items, minus junk); 'filter' = only clearly job-related headlines. */
function tj360cn_sources() {
	return array(
		'india' => array(
			array( 'name' => 'The Economic Times', 'site' => 'economictimes.indiatimes.com', 'url' => 'https://economictimes.indiatimes.com/jobs/rssfeeds/107115.cms', 'mode' => 'all' ),
			array( 'name' => 'ET Tech', 'site' => 'economictimes.indiatimes.com', 'url' => 'https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms', 'mode' => 'filter' ),
			array( 'name' => 'BusinessLine', 'site' => 'thehindubusinessline.com', 'url' => 'https://www.thehindubusinessline.com/info-tech/feeder/default.rss', 'mode' => 'filter' ),
			array( 'name' => 'Inc42', 'site' => 'inc42.com', 'url' => 'https://inc42.com/feed/', 'mode' => 'filter' ),
			array( 'name' => 'Mint', 'site' => 'livemint.com', 'url' => 'https://www.livemint.com/rss/companies', 'mode' => 'filter' ),
			array( 'name' => 'YourStory', 'site' => 'yourstory.com', 'url' => 'https://yourstory.com/feed', 'mode' => 'filter' ),
			array( 'name' => 'ETHRWorld', 'site' => 'hr.economictimes.indiatimes.com', 'url' => 'https://hr.economictimes.indiatimes.com/rss/topstories', 'mode' => 'filter' ),
			array( 'name' => 'Business Today', 'site' => 'businesstoday.in', 'url' => 'https://www.businesstoday.in/rssfeeds/?id=225346', 'mode' => 'filter' ),
			array( 'name' => 'The Hindu', 'site' => 'thehindu.com', 'url' => 'https://www.thehindu.com/business/feeder/default.rss', 'mode' => 'filter' ),
			array( 'name' => 'Hindustan Times', 'site' => 'hindustantimes.com', 'url' => 'https://www.hindustantimes.com/feeds/rss/education/employment-news/rssfeed.xml', 'mode' => 'filter' ),
		),
		'world' => array(
			array( 'name' => 'Fast Company', 'site' => 'fastcompany.com', 'url' => 'https://www.fastcompany.com/work-life/rss', 'mode' => 'filter' ),
			array( 'name' => 'HR Dive', 'site' => 'hrdive.com', 'url' => 'https://www.hrdive.com/feeds/news/', 'mode' => 'filter' ),
			array( 'name' => 'BBC News', 'site' => 'bbc.co.uk', 'url' => 'https://feeds.bbci.co.uk/news/business/rss.xml', 'mode' => 'filter' ),
			array( 'name' => 'TechCrunch', 'site' => 'techcrunch.com', 'url' => 'https://techcrunch.com/feed/', 'mode' => 'filter' ),
			array( 'name' => 'Rest of World', 'site' => 'restofworld.org', 'url' => 'https://restofworld.org/feed/latest/', 'mode' => 'filter' ),
		),
	);
}

function tj360cn_is_career( $title, $excerpt, $mode ) {
	$t   = strtolower( $title );
	$all = $t . ' ' . strtolower( $excerpt );
	if ( preg_match( '/\b(cricket|ipl|bollywood|horoscope|recipe|murder|rape|stocks? to buy|sensex|nifty|share price|target price|q[1-4] results?|quarterly results|webinar|sponsored)\b/', $all ) ) {
		return false;
	}
	if ( 'all' === $mode ) {
		return true;
	}
	$strong = '/\b(jobs?|hiring|hires?|recruit\w*|layoffs?|laid off|lay off|job cuts?|cuts? \d[\d,]* (jobs|roles|staff)|workforce|employees|workers|headcount|salar(y|ies)|wages?|pay (hike|cut|rise)|appraisals?|talent|skills?|upskill\w*|reskill\w*|careers?|freshers?|campus|placements?|internships?|graduates|remote work|work from home|return to office|four-day week|h-1b|work visa|gccs?|attrition|gig workers?|unemployment|labou?r market|workplace|office|managers?|pto|paid leave|burnout|linkedin|r[eé]sum[eé]s?|cvs?|interviews?|promotions?|quit|resign\w*|unpaid|overtime|hr)\b/';
	return (bool) preg_match( $strong, $t ) || preg_match_all( $strong, $all ) >= 2;
}

function tj360cn_clean( $s, $words = 0 ) {
	// Some feeds encode twice (&amp;#039;), so decode until nothing changes.
	$s = (string) $s;
	for ( $i = 0; $i < 3; $i++ ) {
		$d = html_entity_decode( $s, ENT_QUOTES | ENT_HTML5, 'UTF-8' );
		if ( $d === $s ) {
			break;
		}
		$s = $d;
	}
	$s = wp_strip_all_tags( $s );
	$s = trim( preg_replace( '/\s+/u', ' ', $s ) );
	$s = preg_replace( '/\s*(The post .* appeared first on .*|Continue reading.*|Read more.*)$/iu', '', $s );
	return $words ? wp_trim_words( $s, $words, '…' ) : $s;
}

/** Publisher logo, stored in this site's uploads. Returns a URL or ''. */
function tj360cn_icon( $site ) {
	$icons = get_option( 'tj360cn_icons', array() );
	if ( isset( $icons[ $site ] ) && ( $icons[ $site ] || ( $icons[ '_t_' . $site ] ?? 0 ) > time() - WEEK_IN_SECONDS ) ) {
		return (string) $icons[ $site ];
	}
	$up   = wp_upload_dir( null, false );
	$dir  = trailingslashit( $up['basedir'] ) . 'tj360-news';
	$url  = '';
	if ( wp_mkdir_p( $dir ) ) {
		$r    = wp_remote_get( 'https://www.google.com/s2/favicons?domain=' . rawurlencode( $site ) . '&sz=64', array( 'timeout' => 15 ) );
		$b    = is_wp_error( $r ) ? '' : (string) wp_remote_retrieve_body( $r );
		$info = ( 200 === (int) wp_remote_retrieve_response_code( $r ) && strlen( $b ) > 100 ) ? @getimagesizefromstring( $b ) : false;
		$ext  = $info ? array( IMAGETYPE_PNG => 'png', IMAGETYPE_JPEG => 'jpg', IMAGETYPE_GIF => 'gif' )[ $info[2] ] ?? '' : '';
		// Google answers unknown sites with a 16 px globe; only keep a real logo.
		if ( $ext && $info[0] >= 32 ) {
			$slug = sanitize_file_name( str_replace( '.', '-', $site ) ) . '.' . $ext;
			if ( @file_put_contents( "$dir/$slug", $b ) ) {
				$url = trailingslashit( $up['baseurl'] ) . 'tj360-news/' . $slug;
			}
		}
	}
	$icons[ $site ]         = $url;
	$icons[ '_t_' . $site ] = time();
	update_option( 'tj360cn_icons', $icons, false );
	return $url;
}

function tj360cn_title_key( $t ) {
	$w = preg_split( '/\W+/u', strtolower( $t ), -1, PREG_SPLIT_NO_EMPTY );
	return implode( ' ', array_slice( $w, 0, 8 ) );
}

/** Read every feed and store the career stories. Returns counts per region and source. */
function tj360cn_refresh() {
	if ( ! function_exists( 'fetch_feed' ) ) {
		require_once ABSPATH . WPINC . '/feed.php';
	}
	$life = function () { return 30 * MINUTE_IN_SECONDS; };
	add_filter( 'wp_feed_cache_transient_lifetime', $life );
	$cutoff = time() - TJ360CN_MAX_AGE_DAYS * DAY_IN_SECONDS;
	$old    = get_option( 'tj360cn_items', array() );
	$out    = array();
	$report = array();
	foreach ( tj360cn_sources() as $region => $sources ) {
		$items = array();
		$seen  = array();
		foreach ( $sources as $src ) {
			$feed = fetch_feed( $src['url'] );
			if ( is_wp_error( $feed ) ) {
				$report[ $src['name'] ] = 'error: ' . $feed->get_error_message();
				continue;
			}
			$icon = tj360cn_icon( $src['site'] );
			$kept = 0;
			foreach ( $feed->get_items( 0, 60 ) as $it ) {
				$title = tj360cn_clean( $it->get_title() );
				$link  = esc_url_raw( (string) $it->get_permalink() );
				$time  = (int) $it->get_date( 'U' );
				if ( '' === $title || ! $link || $time < $cutoff || $time > time() + HOUR_IN_SECONDS ) {
					continue;
				}
				$excerpt = tj360cn_clean( $it->get_description(), 32 );
				if ( tj360cn_clean( $excerpt ) === $title ) {
					$excerpt = '';
				}
				if ( ! tj360cn_is_career( $title, $excerpt, $src['mode'] ) ) {
					continue;
				}
				$key = tj360cn_title_key( $title );
				if ( isset( $seen[ $key ] ) ) {
					continue;
				}
				$seen[ $key ] = 1;
				$items[]      = array( 't' => $title, 'u' => $link, 'e' => $excerpt, 'd' => $time, 's' => $src['name'], 'i' => $icon );
				$kept++;
			}
			$report[ $src['name'] ] = $kept;
		}
		usort( $items, function ( $a, $b ) { return $b['d'] <=> $a['d']; } );
		// One publisher may not fill the page: at most 1 in 3 of the first 30 stories from the same source.
		$picked = array();
		$per    = array();
		$rest   = array();
		foreach ( $items as $x ) {
			$per[ $x['s'] ] = ( $per[ $x['s'] ] ?? 0 ) + 1;
			if ( count( $picked ) < 30 && $per[ $x['s'] ] > 10 ) {
				$rest[] = $x;
				continue;
			}
			$picked[] = $x;
		}
		$out[ $region ] = array_slice( array_merge( $picked, $rest ), 0, TJ360CN_PER_REGION );
		// A failed fetch should not empty a region that had stories.
		if ( count( $out[ $region ] ) < 3 && ! empty( $old[ $region ] ) ) {
			$out[ $region ] = array_values( array_filter( $old[ $region ], function ( $x ) use ( $cutoff ) { return $x['d'] >= $cutoff; } ) );
		}
		$report[ $region ] = count( $out[ $region ] );
	}
	remove_filter( 'wp_feed_cache_transient_lifetime', $life );
	update_option( 'tj360cn_items', $out, false );
	update_option( 'tj360cn_updated', time(), false );
	// Refresh the cached pages that show the news, not the whole site.
	foreach ( array( (int) get_option( 'page_on_front' ), tj360cn_page_id() ) as $pid ) {
		if ( $pid ) {
			do_action( 'litespeed_purge_post', $pid );
		}
	}
	return $report;
}

add_filter( 'cron_schedules', function ( $s ) {
	$s['tj360cn_2h'] = array( 'interval' => 2 * HOUR_IN_SECONDS, 'display' => 'Every 2 hours (career news)' );
	return $s;
} );
add_action( 'tj360cn_cron', 'tj360cn_refresh' );
add_action( 'init', function () {
	if ( ! wp_next_scheduled( 'tj360cn_cron' ) ) {
		wp_schedule_event( time() + 60, 'tj360cn_2h', 'tj360cn_cron' );
	}
} );

add_action( 'rest_api_init', function () {
	register_rest_route( 'tj360cn/v1', '/refresh', array(
		'methods'             => 'POST',
		'permission_callback' => function () { return current_user_can( 'manage_options' ); },
		'callback'            => function () {
			return array( 'version' => TJ360CN_VERSION, 'report' => tj360cn_refresh() );
		},
	) );
} );

function tj360cn_card( $x, $compact ) {
	$ago  = human_time_diff( (int) $x['d'], time() ) . ' ago';
	$logo = $x['i']
		? '<img class="tjcn-logo" src="' . esc_url( $x['i'] ) . '" alt="" width="20" height="20" loading="lazy" decoding="async">'
		: '<span class="tjcn-logo tjcn-letter" aria-hidden="true">' . esc_html( mb_substr( $x['s'], 0, 1 ) ) . '</span>';
	$h = '<article class="tjcn-card"><div class="tjcn-src">' . $logo . '<span class="tjcn-name">' . esc_html( $x['s'] ) . '</span>'
		. '<span class="tjcn-dot" aria-hidden="true">·</span><time datetime="' . esc_attr( gmdate( 'c', (int) $x['d'] ) ) . '">' . esc_html( $ago ) . '</time></div>'
		. '<h3 class="tjcn-title"><a href="' . esc_url( $x['u'] ) . '" target="_blank" rel="noopener">' . esc_html( $x['t'] ) . '</a></h3>';
	if ( ! $compact && '' !== $x['e'] ) {
		$h .= '<p class="tjcn-ex">' . esc_html( $x['e'] ) . '</p>';
	}
	return $h . '</article>';
}

function tj360cn_css() {
	static $done = false;
	if ( $done ) {
		return '';
	}
	$done = true;
	return '<style id="tjcn-css">'
		. '.tjcn{max-width:1100px;margin:0 auto}'
		. '.tjcn-tabs{display:flex;gap:8px;margin:0 0 18px;flex-wrap:wrap}'
		. '.tjcn-tab{display:inline-flex;align-items:center;gap:6px;padding:9px 18px;border-radius:999px;border:1px solid #cbd5e1;background:#fff;color:#0f172a!important;font-weight:600;font-size:15px;text-decoration:none!important;cursor:pointer}'
		. '.tjcn-tab[aria-selected=true]{background:#15803d;border-color:#15803d;color:#fff!important}'
		. '.tjcn-sec{margin:0 0 28px}.tjcn-sec>h2{font-size:20px;margin:0 0 12px;color:#0f172a}'
		. '.tjcn-js .tjcn-sec[hidden]{display:none}'
		. '.tjcn-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}'
		. '.tjcn-card{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:14px 16px;transition:box-shadow .2s,border-color .2s}'
		. '.tjcn-card:hover{border-color:#86efac;box-shadow:0 4px 14px rgba(15,23,42,.08)}'
		. '.tjcn-src{display:flex;align-items:center;gap:6px;font-size:12.5px;color:#475569;margin:0 0 6px}'
		. '.tjcn-logo{width:20px;height:20px;border-radius:5px;flex:none;object-fit:contain;background:#fff}'
		. '.tjcn-letter{display:inline-flex;align-items:center;justify-content:center;background:#15803d;color:#fff;font-weight:700;font-size:11px}'
		. '.tjcn-name{font-weight:600;color:#334155}'
		. '.tjcn-title{font-size:16px!important;line-height:1.4!important;margin:0!important;font-weight:650}'
		. '.tjcn-title a{color:#0f172a!important;text-decoration:none!important}.tjcn-title a:hover{color:#15803d!important;text-decoration:underline!important}'
		. '.tjcn-ex{font-size:14px;line-height:1.5;color:#475569;margin:6px 0 0}'
		. '.tjcn-note{font-size:13px;color:#64748b;margin:8px 0 0}'
		. '.tjcn-home{padding:28px 15px 8px}.tjcn-home-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:0 0 12px;flex-wrap:wrap}'
		. '.tjcn-home-head h2{font-size:22px;margin:0;color:#0f172a}.tjcn-home-head a{color:#166534;font-weight:600}'
		. '.tjcn-cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}.tjcn-cols h3.tjcn-col{font-size:15px;margin:0 0 8px;color:#334155}'
		. '.tjcn-cols .tjcn-card{margin:0 0 8px;padding:12px 14px}.tjcn-cols .tjcn-title{font-size:15px!important}'
		. '@media(max-width:700px){.tjcn-cols{grid-template-columns:1fr}.tjcn-grid{grid-template-columns:1fr}}'
		. '</style>';
}

function tj360cn_page_id() {
	$id = (int) get_option( 'tj360cn_page_id' );
	if ( ! $id ) {
		$p  = get_page_by_path( 'career-news' );
		$id = $p ? (int) $p->ID : 0;
		if ( $id ) {
			update_option( 'tj360cn_page_id', $id, false );
		}
	}
	return $id;
}

function tj360cn_items( $region ) {
	$all = get_option( 'tj360cn_items', array() );
	return isset( $all[ $region ] ) && is_array( $all[ $region ] ) ? $all[ $region ] : array();
}

add_shortcode( 'tj360_career_news', function ( $atts ) {
	$a      = shortcode_atts( array( 'region' => 'both', 'limit' => 30 ), $atts );
	$limit  = max( 1, min( 40, (int) $a['limit'] ) );
	$labels = array( 'india' => '🇮🇳 India', 'world' => '🌍 World' );
	$want   = in_array( $a['region'], array( 'india', 'world' ), true ) ? array( $a['region'] ) : array( 'india', 'world' );
	$h      = tj360cn_css() . '<div class="tjcn" id="tjcn">';
	if ( count( $want ) > 1 ) {
		$h .= '<div class="tjcn-tabs" role="tablist" aria-label="Region">';
		foreach ( $want as $i => $r ) {
			$h .= '<a class="tjcn-tab" role="tab" id="tjcn-tab-' . $r . '" href="#tjcn-' . $r . '" aria-controls="tjcn-' . $r . '" aria-selected="' . ( 0 === $i ? 'true' : 'false' ) . '">' . $labels[ $r ] . '</a>';
		}
		$h .= '</div>';
	}
	foreach ( $want as $r ) {
		$items = array_slice( tj360cn_items( $r ), 0, $limit );
		$h    .= '<section class="tjcn-sec" id="tjcn-' . $r . '" role="tabpanel" aria-labelledby="tjcn-tab-' . $r . '"><h2>' . esc_html( $labels[ $r ] ) . ' career news</h2>';
		if ( ! $items ) {
			$h .= '<p class="tjcn-note">The latest stories are being collected. Please check back shortly.</p>';
		} else {
			$h .= '<div class="tjcn-grid">';
			foreach ( $items as $x ) {
				$h .= tj360cn_card( $x, false );
			}
			$h .= '</div>';
		}
		$h .= '</section>';
	}
	$upd = (int) get_option( 'tj360cn_updated' );
	$h  .= '<p class="tjcn-note">Headlines and short excerpts come from each publisher&#8217;s public news feed and link to the full story on their site. '
		. ( $upd ? 'Updated ' . esc_html( human_time_diff( $upd, time() ) ) . ' ago; refreshed every 2 hours.' : '' ) . '</p></div>';
	if ( count( $want ) > 1 ) {
		// Tabs: without JavaScript both regions simply show one after the other.
		$h .= '<script>(function(){var w=document.getElementById("tjcn");if(!w)return;w.classList.add("tjcn-js");var t=w.querySelectorAll(".tjcn-tab");function s(id){t.forEach(function(a){var on=a.getAttribute("aria-controls")===id;a.setAttribute("aria-selected",on?"true":"false");var p=document.getElementById(a.getAttribute("aria-controls"));if(p)p.hidden=!on;});}t.forEach(function(a){a.addEventListener("click",function(e){e.preventDefault();var id=a.getAttribute("aria-controls");s(id);history.replaceState(null,"","#"+id);});});s(location.hash==="#tjcn-world"?"tjcn-world":"tjcn-india");})();</script>';
	}
	return $h;
} );

/** Compact strip for the homepage: 3 latest from India and from the World. */
function tj360cn_home_strip() {
	$in = array_slice( tj360cn_items( 'india' ), 0, 3 );
	$wo = array_slice( tj360cn_items( 'world' ), 0, 3 );
	if ( count( $in ) + count( $wo ) < 2 ) {
		return '';
	}
	$page = tj360cn_page_id();
	$more = $page ? get_permalink( $page ) : home_url( '/career-news/' );
	$col  = function ( $label, $items ) {
		$h = '<div><h3 class="tjcn-col">' . $label . '</h3>';
		foreach ( $items as $x ) {
			$h .= tj360cn_card( $x, true );
		}
		return $h . '</div>';
	};
	return tj360cn_css() . '<section class="tjcn-home" id="tj-career-news"><div class="container">'
		. '<div class="tjcn-home-head"><h2>Career news today</h2><a href="' . esc_url( $more ) . '">All career news &rarr;</a></div>'
		. '<div class="tjcn-cols">' . $col( '🇮🇳 India', $in ) . $col( '🌍 World', $wo ) . '</div></div></section>';
}

add_action( 'template_redirect', function () {
	if ( is_admin() || ! is_front_page() || wp_doing_ajax() ) {
		return;
	}
	ob_start( function ( $html ) {
		if ( false !== strpos( $html, 'id="tj-career-news"' ) ) {
			return $html;
		}
		$strip = tj360cn_home_strip();
		if ( '' === $strip ) {
			return $html;
		}
		foreach ( array( '<section id="blog-section"', '<section id="tj-from-avoltium"' ) as $anchor ) {
			$p = strpos( $html, $anchor );
			if ( false !== $p ) {
				return substr( $html, 0, $p ) . $strip . substr( $html, $p );
			}
		}
		return $html;
	} );
}, 2 );

}
