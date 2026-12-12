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
 * Each headline opens a story page on this site (/career-news/?story=<headline>-<id>):
 * "What happened" and "What it means for job seekers" in our own words
 * (written by the free AI services saved under Tools > AI Keys, from the
 * publisher's headline and excerpt only), a button to the full story on the
 * publisher's site, open jobs at the company in the news (or related jobs),
 * more career news and ad slots. Story pages are noindex: short rewritten
 * news is not something Google should rank.
 * News cards name the company when it has open jobs here ("12 Nvidia jobs"),
 * and the news list has a "Hiring now" row after every 6 stories.
 *
 * Every morning (08:45 India time) a "Career Rundown" post is written from the
 * day's best summarised stories: 5 from India, 3 from the world, each with a
 * "Why it matters" line, the source credited and linked, and open jobs.
 * Saved as a draft for review unless tj360cn_rundown_mode is 'publish'.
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
define( 'TJ360CN_VERSION', '1.2.0' );
define( 'TJ360CN_AD_CLIENT', 'ca-pub-8459363476525914' );
define( 'TJ360CN_AD_SLOT', '8878282853' );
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
	if ( preg_match( '/\b(cricket|ipl|bollywood|actor|actress|acting|films?|movies?|celebrit\w*|box office|horoscope|recipe|murder|rape|stocks? to buy|sensex|nifty|share price|target price|q[1-4] results?|quarterly results|webinar|sponsored)\b/', $all ) ) {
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
	tj360cn_archive( $out );
	$report['summaries'] = tj360cn_summarize( 20, 70 );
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

/* ---- Stories kept on this site ------------------------------------------ */

function tj360cn_id( $x ) {
	return substr( md5( (string) $x['u'] ), 0, 8 );
}

function tj360cn_story_url( $x ) {
	$slug = sanitize_title( wp_trim_words( $x['t'], 9, '' ) );
	$page = tj360cn_page_id() ? get_permalink( tj360cn_page_id() ) : home_url( '/career-news/' );
	return add_query_arg( 'story', ( $slug ? $slug . '-' : '' ) . tj360cn_id( $x ), $page );
}

/** All stories seen in the last weeks, by id (what/why summaries included). */
function tj360cn_stories( $reload = false ) {
	static $all = null;
	if ( null === $all || $reload ) {
		$all = get_option( 'tj360cn_stories', array() );
		$all = is_array( $all ) ? $all : array();
	}
	return $all;
}

function tj360cn_story( $id ) {
	$all = tj360cn_stories();
	return isset( $all[ $id ] ) ? $all[ $id ] : null;
}

function tj360cn_archive( $out ) {
	$all = tj360cn_stories( true );
	foreach ( $out as $region => $items ) {
		foreach ( $items as $x ) {
			$id = tj360cn_id( $x );
			$all[ $id ] = array_merge( $x, isset( $all[ $id ] ) ? array_intersect_key( $all[ $id ], array_flip( array( 'what', 'why', 'tries', 'by' ) ) ) : array(), array( 'r' => $region ) );
		}
	}
	uasort( $all, function ( $a, $b ) { return $b['d'] <=> $a['d']; } );
	update_option( 'tj360cn_stories', array_slice( $all, 0, 600, true ), false );
	tj360cn_stories( true );
}

/* ---- Summaries in our own words (free AI keys from Tools > AI Keys) ------ */

function tj360cn_ai( $prompt ) {
	$keys = get_option( 'ai_engine_keys', array() );
	$keys = is_array( $keys ) ? $keys : array();
	foreach ( array( 'gemini', 'groq', 'openrouter' ) as $p ) {
		if ( empty( $keys[ $p ] ) ) {
			continue;
		}
		if ( function_exists( 'tj360ca_call' ) ) {
			$GLOBALS['tj360ca_err'] = array();
			list( $t, $m ) = tj360ca_call( $p, $keys[ $p ], $prompt );
			if ( $t ) {
				return array( $t, $m );
			}
			continue;
		}
		if ( 'gemini' === $p ) {
			foreach ( array( 'gemini-flash-latest', 'gemini-flash-lite-latest' ) as $m ) {
				$r = wp_remote_post( "https://generativelanguage.googleapis.com/v1beta/models/$m:generateContent", array( 'timeout' => 60,
					'headers' => array( 'Content-Type' => 'application/json', 'x-goog-api-key' => $keys[ $p ] ),
					'body'    => wp_json_encode( array( 'contents' => array( array( 'parts' => array( array( 'text' => $prompt ) ) ) ),
						'generationConfig' => array( 'temperature' => 0.3, 'maxOutputTokens' => 4096 ) ) ) ) );
				$t = is_wp_error( $r ) ? '' : ( json_decode( wp_remote_retrieve_body( $r ), true )['candidates'][0]['content']['parts'][0]['text'] ?? '' );
				if ( $t ) {
					return array( $t, "gemini:$m" );
				}
			}
		} elseif ( 'groq' === $p ) {
			$r = wp_remote_post( 'https://api.groq.com/openai/v1/chat/completions', array( 'timeout' => 60,
				'headers' => array( 'Content-Type' => 'application/json', 'Authorization' => 'Bearer ' . $keys[ $p ] ),
				'body'    => wp_json_encode( array( 'model' => 'llama-3.3-70b-versatile', 'temperature' => 0.3, 'max_tokens' => 3000,
					'messages' => array( array( 'role' => 'user', 'content' => $prompt ) ) ) ) ) );
			$t = is_wp_error( $r ) ? '' : ( json_decode( wp_remote_retrieve_body( $r ), true )['choices'][0]['message']['content'] ?? '' );
			if ( $t ) {
				return array( $t, 'groq:llama-3.3-70b' );
			}
		}
	}
	return array( '', '' );
}

/** Numbers in the summary must all appear in the publisher's headline or excerpt. */
function tj360cn_summary_ok( $x, $what, $why ) {
	$src = $x['t'] . ' ' . $x['e'];
	foreach ( array( $what, $why ) as $s ) {
		if ( preg_match( '/as an ai|language model|i cannot|\bsorry\b/i', $s ) ) {
			return false;
		}
	}
	$w1 = str_word_count( $what );
	$w2 = str_word_count( $why );
	if ( $w1 < 12 || $w1 > 70 || $w2 < 8 || $w2 > 55 ) {
		return false;
	}
	preg_match_all( '/\d+(?:[.,]\d+)*/', $what . ' ' . $why, $m );
	foreach ( $m[0] as $num ) {
		if ( false === strpos( $src, $num ) && false === strpos( str_replace( ',', '', $src ), str_replace( ',', '', $num ) ) ) {
			return false;
		}
	}
	return true;
}

function tj360cn_summarize( $max, $budget ) {
	$start = time();
	$all   = tj360cn_stories( true );
	$todo  = array();
	foreach ( $all as $id => $x ) {
		if ( empty( $x['what'] ) && (int) ( $x['tries'] ?? 0 ) < 2 && $x['d'] > time() - 3 * DAY_IN_SECONDS ) {
			$todo[ $id ] = $x;
		}
		if ( count( $todo ) >= $max ) {
			break;
		}
	}
	$done = 0;
	foreach ( array_chunk( $todo, 8, true ) as $batch ) {
		if ( time() - $start > $budget ) {
			break;
		}
		$list = array();
		foreach ( $batch as $id => $x ) {
			$list[] = array( 'id' => $id, 'publisher' => $x['s'], 'region' => 'india' === $x['r'] ? 'India' : 'World', 'headline' => $x['t'], 'excerpt' => $x['e'] );
		}
		$prompt = "You write short news briefs for TechJobs360.com, a job site for tech and engineering job seekers in India and worldwide.\n"
			. "For each story below, write in plain, neutral English:\n"
			. "- \"what\": 2 sentences (25-50 words) saying what happened, in your own words. Do not copy the headline or excerpt word for word.\n"
			. "- \"why\": 1-2 sentences (15-40 words) on what it means for job seekers or employees: hiring, skills, pay, job security or where to look for roles.\n"
			. "STRICT RULES: use ONLY facts in the headline and excerpt. No new numbers, names, dates, quotes or claims. If the excerpt is thin, stay general rather than guess. No hype, no advice to buy or sell shares.\n"
			. "Return ONLY a JSON array: [{\"id\":\"...\",\"what\":\"...\",\"why\":\"...\"}], one object per story, same ids.\n\nSTORIES:\n"
			. wp_json_encode( $list, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES );
		list( $text, $model ) = tj360cn_ai( $prompt );
		$rows = array();
		if ( $text && preg_match( '/\[.*\]/s', $text, $m ) ) {
			$rows = json_decode( $m[0], true );
		}
		$by = array();
		foreach ( (array) $rows as $r ) {
			if ( is_array( $r ) && isset( $r['id'], $r['what'], $r['why'] ) ) {
				$by[ (string) $r['id'] ] = $r;
			}
		}
		foreach ( $batch as $id => $x ) {
			$all[ $id ]['tries'] = (int) ( $x['tries'] ?? 0 ) + 1;
			if ( ! isset( $by[ $id ] ) ) {
				continue;
			}
			$what = tj360cn_clean( $by[ $id ]['what'] );
			$why  = tj360cn_clean( $by[ $id ]['why'] );
			if ( tj360cn_summary_ok( $x, $what, $why ) ) {
				$all[ $id ]['what'] = $what;
				$all[ $id ]['why']  = $why;
				$all[ $id ]['by']   = $model;
				$done++;
				do_action( 'litespeed_purge_url', tj360cn_story_url( $x ) );
			}
		}
		update_option( 'tj360cn_stories', $all, false );
	}
	tj360cn_stories( true );
	return $done . ' new' . ( $todo ? '' : ' (none needed)' );
}

/* ---- Daily Career Rundown: one article a day from the best stories ------ */
// Built from stories whose AI summaries already passed the checks above (no new
// AI call). Saved as a draft unless option tj360cn_rundown_mode is 'publish'.
// The site's existing post ad units (snippet 206) and Auto ads fill the ad slots.

function tj360cn_rundown_pick() {
	$cut  = time() - 30 * HOUR_IN_SECONDS;
	$pick = array( 'india' => array(), 'world' => array() );
	$seen = array();
	foreach ( tj360cn_stories( true ) as $id => $x ) {
		$r = $x['r'] ?? '';
		if ( empty( $x['what'] ) || empty( $x['why'] ) || $x['d'] < $cut || ! isset( $pick[ $r ] ) ) {
			continue;
		}
		$max = 'india' === $r ? 5 : 3;
		$k   = tj360cn_title_key( $x['t'] );
		if ( count( $pick[ $r ] ) >= $max || isset( $seen[ $k ] ) ) {
			continue;
		}
		$seen[ $k ]       = 1;
		$x['id']          = $id;
		$pick[ $r ][]     = $x;
	}
	return $pick;
}

function tj360cn_rundown_html( $pick ) {
	$ni   = count( $pick['india'] );
	$nw   = count( $pick['world'] );
	$list = tj360cn_page_id() ? get_permalink( tj360cn_page_id() ) : home_url( '/career-news/' );
	$h    = '<p>Today&#8217;s top career stories for tech and engineering job seekers: ' . $ni . ' from India and ' . $nw . ' from around the world, each with what it means for your job search.</p>';
	$h   .= '<div class="tj-key"><strong>In today&#8217;s rundown</strong><ul>';
	foreach ( array_merge( $pick['india'], $pick['world'] ) as $x ) {
		$h .= '<li><a href="#s-' . esc_attr( $x['id'] ) . '">' . esc_html( $x['t'] ) . '</a></li>';
	}
	$h .= '</ul></div>';
	$labels = array( 'india' => '🇮🇳 India', 'world' => '🌍 Around the world' );
	foreach ( $labels as $r => $label ) {
		if ( ! $pick[ $r ] ) {
			continue;
		}
		$h .= '<h2>' . esc_html( $label ) . '</h2>';
		foreach ( $pick[ $r ] as $x ) {
			$co = tj360cn_company_in( $x['t'] );
			$h .= '<h3 id="s-' . esc_attr( $x['id'] ) . '">' . esc_html( $x['t'] ) . '</h3>'
				. '<p>' . esc_html( $x['what'] ) . '</p>'
				. '<p><strong>Why it matters:</strong> ' . esc_html( $x['why'] ) . '</p>'
				. '<p class="tj-src">Source: <a href="' . esc_url( $x['u'] ) . '" target="_blank" rel="noopener nofollow">' . esc_html( $x['s'] ) . '</a>'
				. ( $co ? ' · <a href="' . esc_url( tj360cn_company_url( $co['name'] ) ) . '">' . esc_html( $co['n'] . ' open ' . $co['name'] . ( 1 === $co['n'] ? ' job' : ' jobs' ) ) . ' on TechJobs360</a>' : '' )
				. '</p>';
		}
		$jobs = tj360cn_jobs( '', $r, 5 );
		if ( $jobs ) {
			$h .= '<p><strong>' . ( 'india' === $r ? 'Hiring now in India:' : 'Hiring now:' ) . '</strong></p><ul>';
			foreach ( $jobs as $p ) {
				$co = (string) get_post_meta( $p->ID, '_company_name', true );
				$h .= '<li><a href="' . esc_url( get_permalink( $p ) ) . '">' . esc_html( get_the_title( $p ) ) . '</a>' . ( $co ? ' at ' . esc_html( $co ) : '' ) . '</li>';
			}
			$h .= '</ul>';
		}
	}
	$h .= '<p>More stories, updated every 2 hours: <a href="' . esc_url( $list ) . '">Career News</a>. Browse current openings at <a href="/jobs/">/jobs/</a>.</p>';
	$h .= '<div class="tj-note"><p><strong>How this rundown is made:</strong> stories are chosen from public news feeds of the publishers named under each item. The short summaries are written with AI help from each publisher&#8217;s headline and summary only, and checked so they add no facts or figures that are not in the source. Read the full stories on the publishers&#8217; sites. See our <a href="/editorial-standards/">editorial standards</a>.</p></div>';
	return $h;
}

function tj360cn_rundown_cat() {
	$t = get_term_by( 'slug', 'career-news-rundown', 'category' );
	if ( $t ) {
		return (int) $t->term_id;
	}
	$parent = get_term( 245, 'category' );
	$n      = wp_insert_term( 'Career News', 'category', array( 'slug' => 'career-news-rundown', 'parent' => ( $parent && ! is_wp_error( $parent ) ) ? 245 : 0 ) );
	return is_wp_error( $n ) ? 0 : (int) $n['term_id'];
}

/** Write today's rundown. $dry: build only. $force: even if one was made today. */
function tj360cn_rundown( $dry = false, $force = false ) {
	$today = wp_date( 'Y-m-d' );
	if ( ! $dry && ! $force && get_option( 'tj360cn_rundown_last' ) === $today ) {
		return array( 'ok' => false, 'msg' => 'already made today', 'id' => (int) get_option( 'tj360cn_rundown_id' ) );
	}
	$pick = tj360cn_rundown_pick();
	$n    = count( $pick['india'] ) + count( $pick['world'] );
	if ( $n < 4 ) {
		return array( 'ok' => false, 'msg' => "only $n summarised stories in the last 30 hours; need 4" );
	}
	$lead  = $pick['india'] ? $pick['india'][0] : $pick['world'][0];
	$title = 'Career Rundown, ' . wp_date( 'j M Y' ) . ': ' . wp_trim_words( $lead['t'], 10, '…' );
	$body  = tj360cn_rundown_html( $pick );
	$out   = array( 'ok' => true, 'title' => $title, 'stories' => $n, 'india' => count( $pick['india'] ), 'world' => count( $pick['world'] ), 'words' => str_word_count( wp_strip_all_tags( $body ) ) );
	if ( $dry ) {
		$out['msg']  = 'dry run, nothing saved';
		$out['html'] = $body;
		return $out;
	}
	$mode = get_option( 'tj360cn_rundown_mode', 'draft' );
	kses_remove_filters();
	$id = wp_insert_post( array( 'post_title' => $title, 'post_content' => $body, 'post_status' => 'publish' === $mode ? 'publish' : 'draft',
		'post_type' => 'post', 'post_category' => array_filter( array( 245, tj360cn_rundown_cat() ) ),
		'post_excerpt' => wp_trim_words( $lead['what'], 40, '…' ) ), true );
	kses_init_filters();
	if ( is_wp_error( $id ) ) {
		return array( 'ok' => false, 'msg' => $id->get_error_message() );
	}
	update_option( 'tj360cn_rundown_last', $today, false );
	update_option( 'tj360cn_rundown_id', $id, false );
	if ( function_exists( 'tj360ca_add_images' ) ) {
		$out['images'] = tj360ca_add_images( $id, 'business news office career', $title );
	}
	$out['id']     = $id;
	$out['status'] = get_post_status( $id );
	return $out;
}

add_action( 'tj360cn_rundown_cron', function () {
	if ( 'off' !== get_option( 'tj360cn_rundown_mode', 'draft' ) ) {
		tj360cn_rundown();
	}
} );
add_action( 'init', function () {
	if ( ! wp_next_scheduled( 'tj360cn_rundown_cron' ) ) {
		// 03:15 UTC = 08:45 India time, after the early-morning news refreshes.
		$t = strtotime( 'today 03:15 UTC' );
		wp_schedule_event( $t > time() ? $t : $t + DAY_IN_SECONDS, 'daily', 'tj360cn_rundown_cron' );
	}
} );

add_action( 'rest_api_init', function () {
	register_rest_route( 'tj360cn/v1', '/rundown', array(
		'methods'             => 'POST',
		'permission_callback' => function () { return current_user_can( 'manage_options' ); },
		'callback'            => function ( $req ) {
			$mode = (string) $req->get_param( 'mode' );
			if ( in_array( $mode, array( 'draft', 'publish', 'off' ), true ) ) {
				update_option( 'tj360cn_rundown_mode', $mode, false );
			}
			$r         = tj360cn_rundown( (bool) $req->get_param( 'dry' ), (bool) $req->get_param( 'force' ) );
			$r['mode'] = get_option( 'tj360cn_rundown_mode', 'draft' );
			return $r;
		},
	) );
} );

/* ---- Companies in the news that are hiring here ------------------------- */

/** Open jobs per company: normalised name => [name, count]. Cached 6 hours. */
function tj360cn_companies() {
	$c = get_transient( 'tj360cn_cos' );
	if ( is_array( $c ) ) {
		return $c;
	}
	global $wpdb;
	$rows = $wpdb->get_results( "SELECT pm.meta_value AS name, COUNT(*) AS n FROM {$wpdb->postmeta} pm
		JOIN {$wpdb->posts} p ON p.ID = pm.post_id AND p.post_type = 'job_listing' AND p.post_status = 'publish'
		LEFT JOIN {$wpdb->postmeta} f ON f.post_id = p.ID AND f.meta_key = '_filled'
		WHERE pm.meta_key = '_company_name' AND pm.meta_value <> '' AND ( f.meta_value IS NULL OR f.meta_value <> '1' )
		GROUP BY pm.meta_value" );
	$stop = array_flip( array( 'remote', 'confidential', 'stealth', 'various', 'multiple', 'hiring', 'startup', 'company', 'group', 'india', 'global',
		'digital', 'cloud', 'data', 'software', 'tech', 'solutions', 'services', 'consulting', 'labs', 'next', 'open', 'one', 'first', 'bright', 'smart',
		'true', 'prime', 'core', 'impact', 'insight', 'elevate', 'talent', 'people', 'work', 'jobs', 'career', 'careers', 'recruit', 'staffing', 'the', 'new',
		'world', 'apex', 'pulse', 'spark', 'nova', 'zeta', 'alpha', 'beta', 'delta', 'square', 'circle', 'block', 'scale', 'base', 'mint', 'hindu', 'economic times' ) );
	$c = array();
	foreach ( (array) $rows as $r ) {
		$k = strtolower( trim( preg_replace( '/[,.]?\s+(inc|ltd|limited|llc|llp|plc|pvt|private|corp|corporation|co|gmbh|technologies|technology|group|india|global)\.?$/i', '', trim( $r->name ) ) ) );
		$k = trim( preg_replace( '/[,.]?\s+(inc|ltd|limited|llc|pvt|private|technologies|india)\.?$/i', '', $k ) );
		if ( strlen( $k ) < 3 || isset( $stop[ $k ] ) || ( strlen( $k ) < 4 && strtoupper( trim( $r->name ) ) !== trim( $r->name ) ) ) {
			continue;
		}
		if ( ! isset( $c[ $k ] ) || $c[ $k ][1] < (int) $r->n ) {
			$c[ $k ] = array( trim( $r->name ), (int) $r->n + ( isset( $c[ $k ] ) ? $c[ $k ][1] : 0 ) );
		} else {
			$c[ $k ][1] += (int) $r->n;
		}
	}
	set_transient( 'tj360cn_cos', $c, 6 * HOUR_IN_SECONDS );
	return $c;
}

/** The hiring company a headline names (the one with most open jobs), or null. */
function tj360cn_company_in( $title ) {
	static $memo = array();
	if ( isset( $memo[ $title ] ) ) {
		return $memo[ $title ];
	}
	$best = null;
	$low  = strtolower( $title );
	foreach ( tj360cn_companies() as $k => $v ) {
		if ( false === strpos( $low, $k ) || ! preg_match( '/(?<![\w-])' . preg_quote( $k, '/' ) . '(?![\w-])/u', $low ) ) {
			continue;
		}
		if ( ! $best || $v[1] > $best['n'] ) {
			$best = array( 'name' => $v[0], 'key' => $k, 'n' => $v[1] );
		}
	}
	return $memo[ $title ] = $best;
}

function tj360cn_company_url( $name ) {
	return add_query_arg( 'search_keywords', rawurlencode( $name ), home_url( '/' ) );
}

/** Open jobs: at the company if given, else the newest in the region. */
function tj360cn_jobs( $company, $region, $n, $offset = 0 ) {
	$meta = array( 'relation' => 'AND', array( 'relation' => 'OR', array( 'key' => '_filled', 'compare' => 'NOT EXISTS' ), array( 'key' => '_filled', 'value' => '1', 'compare' => '!=' ) ) );
	if ( $company ) {
		$meta[] = array( 'key' => '_company_name', 'value' => $company );
	} elseif ( 'india' === $region ) {
		$meta[] = array( 'key' => '_job_location', 'value' => 'India', 'compare' => 'LIKE' );
	}
	$q = new WP_Query( array( 'post_type' => 'job_listing', 'post_status' => 'publish', 'posts_per_page' => $n, 'offset' => $offset,
		'orderby' => 'date', 'order' => 'DESC', 'meta_query' => $meta, 'no_found_rows' => true, 'ignore_sticky_posts' => true ) );
	return $q->posts;
}

function tj360cn_job_card( $p ) {
	$logo = function_exists( 'get_the_company_logo' ) ? get_the_company_logo( $p, 'thumbnail' ) : '';
	$co   = (string) get_post_meta( $p->ID, '_company_name', true );
	$loc  = (string) get_post_meta( $p->ID, '_job_location', true );
	return '<a class="tjcn-job" href="' . esc_url( get_permalink( $p ) ) . '">'
		. ( $logo ? '<img src="' . esc_url( $logo ) . '" alt="" width="40" height="40" loading="lazy" decoding="async">' : '<span class="tjcn-job-ph" aria-hidden="true">' . esc_html( mb_substr( $co ?: 'J', 0, 1 ) ) . '</span>' )
		. '<span class="tjcn-job-t"><strong>' . esc_html( get_the_title( $p ) ) . '</strong><span>' . esc_html( trim( $co . ( $loc ? ' · ' . $loc : '' ) ) ) . '</span></span></a>';
}

function tj360cn_hire_row( $region, $offset ) {
	$jobs = tj360cn_jobs( '', $region, 3, $offset );
	if ( ! $jobs ) {
		return '';
	}
	$h = '<div class="tjcn-hire"><div class="tjcn-hire-head"><strong>🔥 Hiring now' . ( 'india' === $region ? ' in India' : '' ) . '</strong><a href="' . esc_url( home_url( '/jobs/' ) ) . '">See all jobs &rarr;</a></div><div class="tjcn-jobs">';
	foreach ( $jobs as $p ) {
		$h .= tj360cn_job_card( $p );
	}
	return $h . '</div></div>';
}

function tj360cn_ad( $extra = '' ) {
	return '<div class="tj360-ad-slot tjcn-ad ' . esc_attr( $extra ) . '"><span class="tj360-ad-label">Advertisement</span>'
		. '<ins class="adsbygoogle" style="display:block" data-ad-client="' . TJ360CN_AD_CLIENT . '" data-ad-slot="' . TJ360CN_AD_SLOT . '" data-ad-format="auto" data-full-width-responsive="true"></ins>'
		. '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>';
}

/* ---- Story pages: /career-news/?story=<headline>-<id> ------------------- */
// Served by the existing /career-news/ page, so no new URL rules are needed.

/** The story asked for in ?story=, false when none was asked, null when unknown. */
function tj360cn_requested_story() {
	if ( empty( $_GET['story'] ) ) {
		return false;
	}
	$raw = sanitize_title( wp_unslash( (string) $_GET['story'] ) );
	return preg_match( '/([a-f0-9]{8})$/', $raw, $m ) ? tj360cn_story( $m[1] ) : null;
}

add_action( 'wp', function () {
	$pid = tj360cn_page_id();
	if ( ! $pid || is_admin() || ! is_page( $pid ) ) {
		return;
	}
	$x = tj360cn_requested_story();
	if ( false === $x ) {
		return;
	}
	if ( null === $x ) {
		wp_safe_redirect( get_permalink( $pid ), 301 );
		exit;
	}
	$canon = tj360cn_story_url( $x );
	$title = $x['t'] . ' | Career News | TechJobs360';
	$desc  = wp_trim_words( ! empty( $x['what'] ) ? $x['what'] : $x['e'], 28, '…' );
	add_filter( 'pre_get_document_title', function () use ( $title ) { return $title; }, 999 );
	add_filter( 'rank_math/frontend/title', function () use ( $title ) { return $title; }, 999 );
	add_filter( 'rank_math/frontend/description', function () use ( $desc ) { return $desc; }, 999 );
	add_filter( 'rank_math/frontend/canonical', function () use ( $canon ) { return $canon; }, 999 );
	add_filter( 'rank_math/frontend/robots', function () { return array( 'index' => 'noindex', 'follow' => 'follow' ); }, 999 );
	add_filter( 'rank_math/opengraph/facebook/og_title', function () use ( $x ) { return $x['t']; }, 999 );
	add_filter( 'rank_math/opengraph/url', function () use ( $canon ) { return $canon; }, 999 );
	add_filter( 'wp_robots', function ( $r ) { unset( $r['index'], $r['max-image-preview'] ); $r['noindex'] = true; $r['follow'] = true; return $r; }, 999 );
	add_filter( 'body_class', function ( $c ) { $c[] = 'tjcn-story-page'; return $c; } );
	// The page's own title becomes the headline (one H1), and its body is just the story.
	add_filter( 'the_title', function ( $t, $id = 0 ) use ( $pid, $x ) { return ( (int) $id === $pid && ! is_admin() ) ? $x['t'] : $t; }, 999, 2 );
	add_filter( 'the_content', function ( $c ) use ( $pid ) { return ( get_the_ID() === $pid ) ? '[tj360_career_news]' : $c; }, 0 );
} );

function tj360cn_story_html( $x ) {
	$co    = tj360cn_company_in( $x['t'] );
	$label = 'india' === ( $x['r'] ?? '' ) ? '🇮🇳 India' : '🌍 World';
	$list  = tj360cn_page_id() ? get_permalink( tj360cn_page_id() ) : home_url( '/career-news/' );
	$logo  = $x['i'] ? '<img class="tjcn-logo" src="' . esc_url( $x['i'] ) . '" alt="" width="20" height="20">' : '<span class="tjcn-logo tjcn-letter" aria-hidden="true">' . esc_html( mb_substr( $x['s'], 0, 1 ) ) . '</span>';
	$h     = tj360cn_css() . '<div class="tjcn-story">'
		. '<nav class="tjcn-crumb" aria-label="Breadcrumb"><a href="' . esc_url( home_url( '/' ) ) . '">Home</a> › <a href="' . esc_url( $list ) . '">Career News</a> › ' . esc_html( $label ) . '</nav>'
		. '<article class="tjcn-art"><div class="tjcn-src">' . $logo . '<span class="tjcn-name">' . esc_html( $x['s'] ) . '</span><span class="tjcn-dot" aria-hidden="true">·</span>'
		. '<time datetime="' . esc_attr( gmdate( 'c', (int) $x['d'] ) ) . '">' . esc_html( human_time_diff( (int) $x['d'], time() ) ) . ' ago</time></div>'
		;
	if ( ! empty( $x['what'] ) ) {
		$h .= '<div class="tjcn-box"><h2>What happened</h2><p>' . esc_html( $x['what'] ) . '</p>'
			. '<h2>What it means for job seekers</h2><p>' . esc_html( $x['why'] ) . '</p>'
			. '<p class="tjcn-by">Summary by TechJobs360, written with AI help from ' . esc_html( $x['s'] ) . '&#8217;s headline and summary. Read the full story for details.</p></div>';
	} elseif ( '' !== $x['e'] ) {
		$h .= '<div class="tjcn-box"><h2>In brief</h2><blockquote><p>' . esc_html( $x['e'] ) . '</p><cite>— ' . esc_html( $x['s'] ) . '</cite></blockquote></div>';
	}
	$h .= '<p class="tjcn-read"><a class="tjcn-btn" href="' . esc_url( $x['u'] ) . '" target="_blank" rel="noopener">Read the full story on ' . esc_html( $x['s'] ) . ' &#8599;</a></p>';
	if ( $co ) {
		$h .= '<p><a class="tjcn-chip tjcn-chip-lg" href="' . esc_url( tj360cn_company_url( $co['name'] ) ) . '">💼 ' . esc_html( $co['name'] ) . ' is hiring: see ' . esc_html( $co['n'] ) . ' open ' . ( 1 === $co['n'] ? 'job' : 'jobs' ) . ' &rarr;</a></p>';
	}
	$h .= '</article>' . tj360cn_ad( 'tjcn-ad-story' );
	$jobs = $co ? tj360cn_jobs( $co['name'], '', 6 ) : array();
	$head = $co ? 'Open jobs at ' . $co['name'] : ( 'india' === ( $x['r'] ?? '' ) ? 'Latest tech jobs in India' : 'Latest tech jobs' );
	if ( count( $jobs ) < 3 ) {
		$jobs = array_merge( $jobs, tj360cn_jobs( '', $x['r'] ?? '', 6 - count( $jobs ) ) );
		if ( $co ) {
			$head = 'Open jobs at ' . $co['name'] . ' and more';
		}
	}
	if ( $jobs ) {
		$h .= '<section class="tjcn-sec"><h2>' . esc_html( $head ) . '</h2><div class="tjcn-jobs">';
		foreach ( $jobs as $p ) {
			$h .= tj360cn_job_card( $p );
		}
		$h .= '</div><p><a class="tjcn-more" href="' . esc_url( home_url( '/jobs/' ) ) . '">Browse all jobs &rarr;</a></p></section>';
	}
	$more = array();
	foreach ( tj360cn_items( $x['r'] ?? 'india' ) as $y ) {
		if ( tj360cn_id( $y ) !== tj360cn_id( $x ) ) {
			$more[] = $y;
		}
		if ( count( $more ) >= 6 ) {
			break;
		}
	}
	if ( $more ) {
		$h .= '<section class="tjcn-sec"><h2>More ' . esc_html( $label ) . ' career news</h2><div class="tjcn-grid">';
		foreach ( $more as $y ) {
			$h .= tj360cn_card( $y, true );
		}
		$h .= '</div><p><a class="tjcn-more" href="' . esc_url( $list ) . '">All career news &rarr;</a></p></section>';
	}
	return $h . tj360cn_ad( 'tjcn-ad-story-end' ) . '</div>';
}

function tj360cn_card( $x, $compact ) {
	$ago  = human_time_diff( (int) $x['d'], time() ) . ' ago';
	$logo = $x['i']
		? '<img class="tjcn-logo" src="' . esc_url( $x['i'] ) . '" alt="" width="20" height="20" loading="lazy" decoding="async">'
		: '<span class="tjcn-logo tjcn-letter" aria-hidden="true">' . esc_html( mb_substr( $x['s'], 0, 1 ) ) . '</span>';
	$h = '<article class="tjcn-card"><div class="tjcn-src">' . $logo . '<span class="tjcn-name">' . esc_html( $x['s'] ) . '</span>'
		. '<span class="tjcn-dot" aria-hidden="true">·</span><time datetime="' . esc_attr( gmdate( 'c', (int) $x['d'] ) ) . '">' . esc_html( $ago ) . '</time></div>'
		. '<h3 class="tjcn-title"><a href="' . esc_url( tj360cn_story_url( $x ) ) . '">' . esc_html( $x['t'] ) . '</a></h3>';
	$st = tj360cn_story( tj360cn_id( $x ) );
	$ex = ( $st && ! empty( $st['what'] ) ) ? $st['what'] : $x['e'];
	if ( ! $compact && '' !== $ex ) {
		$h .= '<p class="tjcn-ex">' . esc_html( $ex ) . '</p>';
	}
	$co = tj360cn_company_in( $x['t'] );
	if ( $co ) {
		$h .= '<a class="tjcn-chip" href="' . esc_url( tj360cn_company_url( $co['name'] ) ) . '">💼 ' . esc_html( $co['n'] . ' ' . $co['name'] . ( 1 === $co['n'] ? ' job' : ' jobs' ) ) . '</a>';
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
		. '.tjcn-title,html body .tjcn-card h3.tjcn-title{font-size:16.5px!important;line-height:1.4!important;margin:0!important;padding:0!important;font-weight:650!important;letter-spacing:0!important}'
		. '.tjcn-title a{color:#0f172a!important;text-decoration:none!important}.tjcn-title a:hover{color:#15803d!important;text-decoration:underline!important}'
		. '.tjcn-ex{font-size:14px;line-height:1.5;color:#475569;margin:6px 0 0}'
		. '.tjcn-note{font-size:13px;color:#64748b;margin:8px 0 0}'
		. '.tjcn-home{padding:28px 15px 8px}.tjcn-home-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:0 0 12px;flex-wrap:wrap}'
		. '.tjcn-home-head h2{font-size:22px;margin:0;color:#0f172a}.tjcn-home-head a{color:#166534;font-weight:600}'
		. '.tjcn-cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}.tjcn-cols h3.tjcn-col{font-size:15px;margin:0 0 8px;color:#334155}'
		. '.tjcn-cols .tjcn-card{margin:0 0 8px;padding:12px 14px}.tjcn-cols .tjcn-title{font-size:15px!important}'
		. '.tjcn-chip{display:inline-flex;align-items:center;gap:4px;margin:10px 0 0;padding:5px 11px;border-radius:999px;background:#f0fdf4;border:1px solid #bbf7d0;color:#166534!important;font-size:13px;font-weight:600;text-decoration:none!important}'
		. '.tjcn-chip:hover{background:#dcfce7}.tjcn-chip-lg{font-size:15px;padding:9px 16px}'
		. '.tjcn-grid>.tjcn-hire,.tjcn-grid>.tjcn-ad{grid-column:1/-1}'
		. '.tjcn-hire{background:#fff;border:1px solid #bbf7d0;border-radius:12px;padding:14px 16px}'
		. '.tjcn-hire-head{display:flex;justify-content:space-between;gap:12px;margin:0 0 10px;font-size:15px;color:#0f172a}.tjcn-hire-head a{color:#166534;font-weight:600;font-size:14px}'
		. '.tjcn-jobs{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px}'
		. '.tjcn-job{display:flex;gap:10px;align-items:center;padding:10px 12px;border:1px solid #e2e8f0;border-radius:10px;background:#fff;text-decoration:none!important;color:#0f172a!important}'
		. '.tjcn-job:hover{border-color:#86efac;box-shadow:0 3px 10px rgba(15,23,42,.07)}'
		. '.tjcn-job img,.tjcn-job-ph{width:40px;height:40px;border-radius:8px;object-fit:contain;background:#fff;border:1px solid #f1f5f9;flex:none}'
		. '.tjcn-job-ph{display:inline-flex;align-items:center;justify-content:center;background:#15803d;color:#fff;font-weight:700}'
		. '.tjcn-job-t{display:flex;flex-direction:column;min-width:0}.tjcn-job-t strong{font-size:14.5px;line-height:1.35;overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}'
		. '.tjcn-job-t span{font-size:13px;color:#64748b;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
		. '.tjcn-story{max-width:860px;margin:0 auto;padding:24px 0 40px}.tjcn-crumb{font-size:13.5px;color:#64748b;margin:0 0 14px}.tjcn-crumb a{color:#166534}'
		. '.tjcn-art{background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:22px 24px;margin:0 0 18px}'
		. '.tjcn-h1{font-size:28px!important;line-height:1.3!important;margin:6px 0 16px!important;color:#0f172a}'
		. '.tjcn-box h2{font-size:17px!important;margin:16px 0 6px!important;color:#166534}.tjcn-box p{font-size:16.5px;line-height:1.65;color:#1e293b;margin:0}'
		. '.tjcn-box blockquote{margin:6px 0;padding:0 0 0 14px;border-left:3px solid #86efac}.tjcn-box cite{font-size:13px;color:#64748b}'
		. '.tjcn-by{font-size:12.5px!important;color:#64748b!important;margin-top:14px!important}'
		. '.tjcn-read{margin:18px 0 4px}.tjcn-btn{display:inline-block;padding:11px 18px;border-radius:10px;border:1px solid #cbd5e1;color:#0f172a!important;font-weight:600;text-decoration:none!important;background:#f8fafc}.tjcn-btn:hover{background:#f1f5f9}'
		. '.tjcn-more{color:#166534;font-weight:600}.tjcn-ad{margin:4px 0 18px}'
		. '@media(max-width:700px){.tjcn-cols{grid-template-columns:1fr}.tjcn-grid{grid-template-columns:1fr}.tjcn-h1{font-size:23px!important}.tjcn-art{padding:18px 16px}.tjcn-story{padding:14px 0 30px}}'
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
	$story = tj360cn_requested_story();
	if ( $story ) {
		return tj360cn_story_html( $story );
	}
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
			foreach ( $items as $i => $x ) {
				$h .= tj360cn_card( $x, false );
				$k = $i + 1;
				if ( $k < count( $items ) && 0 === $k % 6 ) {
					// Every 6 stories: an ad after the 12th, 24th..., fresh jobs otherwise.
					$h .= ( 0 === $k % 12 ) ? tj360cn_ad( 'tjcn-ad-list' ) : tj360cn_hire_row( $r, (int) ( $k / 12 ) * 3 );
				}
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
