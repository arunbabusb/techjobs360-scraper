<?php
/**
 * Data access + rendering helpers shared by every module.
 *
 * Everything that hits the database is wrapped in a transient so a cached
 * page and an uncached page cost roughly the same. Caches are purged when a
 * job is published/edited/deleted.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/* ─── Cache plumbing ────────────────────────────────────────────────────── */

function tj360p_cache_get( $key, $ttl, $cb ) {
	// Version in the key: cached values (which include generated URLs) are
	// invalidated automatically on every plugin update instead of serving
	// stale links until the TTL runs out.
	$tkey  = 'tj360p_' . md5( TJ360P_VERSION . ':' . $key );
	$value = get_transient( $tkey );
	if ( false !== $value ) {
		return $value;
	}
	$value = call_user_func( $cb );
	set_transient( $tkey, $value, (int) $ttl );
	// Track keys so we can purge them all without a LIKE query on shutdown paths.
	$index = get_option( 'tj360p_cache_index', array() );
	if ( ! in_array( $tkey, $index, true ) ) {
		$index[] = $tkey;
		update_option( 'tj360p_cache_index', $index, false );
	}
	return $value;
}

function tj360p_flush_caches() {
	$index = get_option( 'tj360p_cache_index', array() );
	foreach ( $index as $tkey ) {
		delete_transient( $tkey );
	}
	update_option( 'tj360p_cache_index', array(), false );
}

add_action( 'save_post_job_listing', 'tj360p_flush_caches' );
add_action( 'deleted_post', function ( $post_id ) {
	if ( 'job_listing' === get_post_type( $post_id ) ) {
		tj360p_flush_caches();
	}
} );

/* ─── Category icon + colour mapping ─────────────────────────────────────
   Icons are inline SVG (lucide-style outlines) chosen by keyword so NEW
   categories added by the scraper automatically get a sensible icon instead
   of everything falling back to one wrench. */

function tj360p_category_visual( $name, $i = 0 ) {
	$palette = array( '#654cf6', '#0ea5e9', '#0f9f6e', '#f59e0b', '#ef4444', '#a346f7', '#14b8a6', '#e11d48', '#2563eb', '#d97706' );
	$icons   = array(
		'code'     => '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
		'server'   => '<rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/>',
		'cloud'    => '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
		'chart'    => '<line x1="12" x2="12" y1="20" y2="10"/><line x1="18" x2="18" y1="20" y2="4"/><line x1="6" x2="6" y1="20" y2="16"/>',
		'brain'    => '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"/>',
		'mobile'   => '<rect width="14" height="20" x="5" y="2" rx="2" ry="2"/><path d="M12 18h.01"/>',
		'design'   => '<circle cx="13.5" cy="6.5" r=".5" fill="currentColor"/><circle cx="17.5" cy="10.5" r=".5" fill="currentColor"/><circle cx="8.5" cy="7.5" r=".5" fill="currentColor"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/>',
		'shield'   => '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1 1 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
		'test'     => '<path d="M14.5 2v17.5c0 1.4-1.1 2.5-2.5 2.5s-2.5-1.1-2.5-2.5V2"/><path d="M8.5 2h7"/><path d="M14.5 16h-5"/>',
		'gear'     => '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
		'zap'      => '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
		'globe'    => '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
		'building' => '<rect width="16" height="20" x="4" y="2" rx="2" ry="2"/><path d="M9 22v-4h6v4"/><path d="M8 6h.01"/><path d="M16 6h.01"/><path d="M12 6h.01"/><path d="M12 10h.01"/><path d="M12 14h.01"/><path d="M16 10h.01"/><path d="M16 14h.01"/><path d="M8 10h.01"/><path d="M8 14h.01"/>',
		'grad'     => '<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"/><path d="M22 10v6"/><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
		'wallet'   => '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
		'health'   => '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
		'wrench'   => '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
	);
	$map = array(
		'software|full stack|fullstack|backend|frontend|web dev' => 'code',
		'devops|sre|platform|infra'                              => 'server',
		'cloud'                                                  => 'cloud',
		'data engineer|analytics|data &|bi '                     => 'chart',
		'ai|machine learning|genai|llm|data science'             => 'brain',
		'mobile|android|ios'                                     => 'mobile',
		'design|ui/ux|ux'                                        => 'design',
		'security|cyber'                                         => 'shield',
		'qa|test'                                                => 'test',
		'embedded|hardware|electrical|electronics'               => 'zap',
		'network'                                                => 'globe',
		'mechanical|civil|manufacturing|r&d'                     => 'gear',
		'remote|anywhere'                                        => 'globe',
		'intern|fresher|entry|campus|graduate'                   => 'grad',
		'fintech|finance'                                        => 'wallet',
		'health'                                                 => 'health',
		'project|product|management'                             => 'building',
	);
	$icon = 'wrench';
	$hay  = strtolower( $name );
	foreach ( $map as $pattern => $slug ) {
		foreach ( explode( '|', $pattern ) as $needle ) {
			if ( false !== strpos( $hay, trim( $needle ) ) ) {
				$icon = $slug;
				break 2;
			}
		}
	}
	return array(
		'color' => $palette[ $i % count( $palette ) ],
		'svg'   => '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' . $icons[ $icon ] . '</svg>',
	);
}

/* ─── Data access ────────────────────────────────────────────────────────── */

/**
 * Term "archive" URL = the /jobs/ page with the matching filter preselected.
 *
 * The site has NO working taxonomy archives: the taxonomies have no pretty
 * rewrites, and `/?job_listing_category=slug` resolves to the static front
 * page (verified live 2026-07-09 — every homepage category button just
 * reloaded the homepage). The only routing that reliably works is the [jobs]
 * page itself, so link there with BOTH filter params:
 *   - search_category: understood natively by WP Job Manager's filter form
 *   - tjf_cat / tjf_region / tjf_type: understood by TechJobs360 Smart
 *     Filters' faceted UI (read off $_REQUEST, so deep links preselect)
 * Whichever filter UI is active picks its param up; the other is inert.
 */
function tj360p_term_url( $term, $taxonomy ) {
	$slug = rawurlencode( is_object( $term ) ? $term->slug : (string) $term );
	$jobs = tj360p_jobs_page_url();
	if ( TJ360P_TAX_CATEGORY === $taxonomy ) {
		return add_query_arg( array( 'search_category' => $slug, 'tjf_cat' => $slug ), $jobs );
	}
	if ( TJ360P_TAX_REGION === $taxonomy ) {
		return add_query_arg( array( 'tjf_region' => $slug ), $jobs );
	}
	if ( TJ360P_TAX_TYPE === $taxonomy ) {
		return add_query_arg( array( 'tjf_type' => $slug ), $jobs );
	}
	$link = get_term_link( $term, $taxonomy );
	return is_wp_error( $link ) ? $jobs : $link;
}

/**
 * The real, populated job categories ordered by live job count. This is what
 * fixes the invisible/irrelevant homepage categories: no hardcoded list, no
 * empty "Explore" cards — every card shown is a category that has jobs NOW.
 */
function tj360p_get_categories( $limit = 12 ) {
	return tj360p_cache_get( 'cats_' . $limit, tj360p_opt( 'cache_ttl_terms' ), function () use ( $limit ) {
		$terms = get_terms( array(
			'taxonomy'   => TJ360P_TAX_CATEGORY,
			'hide_empty' => true,
			'orderby'    => 'count',
			'order'      => 'DESC',
			'number'     => (int) $limit,
		) );
		if ( is_wp_error( $terms ) ) {
			return array();
		}
		$out = array();
		foreach ( $terms as $t ) {
			$out[] = array(
				'name'  => $t->name,
				'slug'  => $t->slug,
				'count' => (int) $t->count,
				'url'   => tj360p_term_url( $t, TJ360P_TAX_CATEGORY ),
			);
		}
		return $out;
	} );
}

function tj360p_query_jobs( $args ) {
	$defaults = array(
		'post_type'              => 'job_listing',
		'post_status'            => 'publish',
		'no_found_rows'          => true,
		'update_post_term_cache' => true,
		'ignore_sticky_posts'    => true,
	);
	return get_posts( wp_parse_args( $args, $defaults ) );
}

/** Card-ready data for one job post. */
function tj360p_job_data( $post ) {
	$id      = $post->ID;
	$company = get_post_meta( $id, TJ360P_META_COMPANY, true );
	$types   = wp_get_post_terms( $id, TJ360P_TAX_TYPE, array( 'fields' => 'names' ) );
	$logo    = get_the_post_thumbnail_url( $id, 'thumbnail' );

	$sal_min = (float) get_post_meta( $id, TJ360P_META_SALARY_MIN, true );
	$sal_max = (float) get_post_meta( $id, TJ360P_META_SALARY_MAX, true );
	$sal_cur = get_post_meta( $id, TJ360P_META_SALARY_CUR, true );

	return array(
		'id'        => $id,
		'title'     => get_the_title( $post ),
		'url'       => get_permalink( $post ),
		'company'   => $company ? $company : '',
		'location'  => get_post_meta( $id, TJ360P_META_LOCATION, true ),
		'types'     => is_wp_error( $types ) ? array() : $types,
		'mode'      => get_post_meta( $id, TJ360P_META_MODE, true ),
		'seniority' => get_post_meta( $id, TJ360P_META_SENIORITY, true ),
		'salary'    => tj360p_format_salary( $sal_min, $sal_max, $sal_cur ),
		'featured'  => '1' === get_post_meta( $id, TJ360P_META_FEATURED, true ),
		'filled'    => '1' === get_post_meta( $id, TJ360P_META_FILLED, true ),
		'logo'      => $logo ? $logo : '',
		'time'      => tj360p_time_ago( $post->post_date_gmt ),
		'datetime'  => mysql2date( 'c', $post->post_date_gmt, false ),
	);
}

function tj360p_format_salary( $min, $max, $cur ) {
	if ( $min <= 0 && $max <= 0 ) {
		return '';
	}
	$cur = $cur ? strtoupper( $cur ) : '';
	$symbols = array( 'USD' => '$', 'INR' => '₹', 'EUR' => '€', 'GBP' => '£', 'CAD' => 'C$', 'AUD' => 'A$' );
	$sym = isset( $symbols[ $cur ] ) ? $symbols[ $cur ] : ( $cur ? $cur . ' ' : '' );

	$fmt = function ( $n ) use ( $cur ) {
		if ( 'INR' === $cur && $n >= 100000 ) {
			return round( $n / 100000, 1 ) . 'L'; // lakhs read naturally for Indian salaries
		}
		if ( $n >= 1000 ) {
			return round( $n / 1000 ) . 'k';
		}
		return number_format_i18n( $n );
	};

	if ( $min > 0 && $max > 0 && $max > $min ) {
		return $sym . $fmt( $min ) . '–' . $fmt( $max ) . '/yr';
	}
	return $sym . $fmt( max( $min, $max ) ) . '/yr';
}

function tj360p_time_ago( $gmt ) {
	$ts = mysql2date( 'U', $gmt, false );
	if ( ! $ts ) {
		return '';
	}
	$diff = time() - (int) $ts;
	if ( $diff < HOUR_IN_SECONDS ) {
		return __( 'Just posted', 'tj360p' );
	}
	if ( $diff < DAY_IN_SECONDS ) {
		return sprintf( _n( '%s hour ago', '%s hours ago', (int) floor( $diff / HOUR_IN_SECONDS ), 'tj360p' ), (int) floor( $diff / HOUR_IN_SECONDS ) );
	}
	if ( $diff < 30 * DAY_IN_SECONDS ) {
		return sprintf( _n( '%s day ago', '%s days ago', (int) floor( $diff / DAY_IN_SECONDS ), 'tj360p' ), (int) floor( $diff / DAY_IN_SECONDS ) );
	}
	return date_i18n( get_option( 'date_format' ), $ts );
}

/** Deterministic pastel for a company-initials logo placeholder. */
function tj360p_initials_logo( $company, $size = 48 ) {
	$initials = '';
	foreach ( preg_split( '/\s+/', trim( (string) $company ) ) as $w ) {
		if ( '' !== $w && ctype_alnum( $w[0] ) ) {
			$initials .= strtoupper( $w[0] );
		}
		if ( strlen( $initials ) >= 2 ) {
			break;
		}
	}
	if ( '' === $initials ) {
		$initials = 'TJ';
	}
	$hue = crc32( (string) $company ) % 360;
	return '<span class="tj-logo tj-logo--initials" style="--tj-logo-h:' . (int) abs( $hue ) . '" aria-hidden="true">' . esc_html( $initials ) . '</span>';
}

/* ─── Job card renderer (single source of truth for card markup) ─────────── */

/**
 * @param array  $job     from tj360p_job_data()
 * @param string $variant 'row' (list) or 'tile' (featured grid)
 */
function tj360p_render_job_card( $job, $variant = 'row' ) {
	$badges = array();
	foreach ( array_slice( $job['types'], 0, 2 ) as $type ) {
		$badges[] = '<span class="tj-badge tj-badge--type">' . esc_html( $type ) . '</span>';
	}
	if ( $job['mode'] ) {
		$mode_class = 'remote' === $job['mode'] ? ' tj-badge--remote' : '';
		$badges[]   = '<span class="tj-badge' . $mode_class . '">' . esc_html( ucfirst( $job['mode'] ) ) . '</span>';
	}
	if ( $job['seniority'] ) {
		$badges[] = '<span class="tj-badge tj-badge--level">' . esc_html( ucfirst( $job['seniority'] ) ) . '</span>';
	}
	if ( $job['salary'] ) {
		$badges[] = '<span class="tj-badge tj-badge--salary">' . esc_html( $job['salary'] ) . '</span>';
	}
	if ( $job['featured'] ) {
		$badges[] = '<span class="tj-badge tj-badge--featured">★ ' . esc_html__( 'Featured', 'tj360p' ) . '</span>';
	}

	$logo = $job['logo']
		? '<span class="tj-logo"><img src="' . esc_url( $job['logo'] ) . '" alt="" loading="lazy" decoding="async" width="48" height="48" onerror="this.parentNode.replaceChild(document.createRange().createContextualFragment(this.parentNode.dataset.fallback),this)"></span>'
		: tj360p_initials_logo( $job['company'] );
	if ( $job['logo'] ) {
		$logo = str_replace( '<span class="tj-logo">', '<span class="tj-logo" data-fallback="' . esc_attr( tj360p_initials_logo( $job['company'] ) ) . '">', $logo );
	}

	$meta = array();
	if ( $job['company'] ) {
		$meta[] = '<span class="tj-jcard__company">' . esc_html( $job['company'] ) . '</span>';
	}
	if ( $job['location'] ) {
		$meta[] = '<span class="tj-jcard__location">' . esc_html( $job['location'] ) . '</span>';
	}

	ob_start();
	?>
	<article class="tj-jcard tj-jcard--<?php echo esc_attr( $variant ); ?><?php echo $job['featured'] ? ' is-featured' : ''; ?>" data-job="<?php echo (int) $job['id']; ?>">
		<?php echo $logo; // phpcs:ignore WordPress.Security.EscapeOutput ?>
		<div class="tj-jcard__body">
			<h3 class="tj-jcard__title"><a href="<?php echo esc_url( $job['url'] ); ?>"><?php echo esc_html( $job['title'] ); ?></a></h3>
			<?php if ( $meta ) : ?>
				<p class="tj-jcard__meta"><?php echo implode( '<span class="tj-dot" aria-hidden="true">·</span>', $meta ); // phpcs:ignore WordPress.Security.EscapeOutput ?></p>
			<?php endif; ?>
			<?php if ( $badges ) : ?>
				<div class="tj-jcard__badges"><?php echo implode( '', $badges ); // phpcs:ignore WordPress.Security.EscapeOutput ?></div>
			<?php endif; ?>
		</div>
		<div class="tj-jcard__side">
			<time class="tj-jcard__time" datetime="<?php echo esc_attr( $job['datetime'] ); ?>"><?php echo esc_html( $job['time'] ); ?></time>
			<button type="button" class="tj-save" data-tj-save="<?php echo (int) $job['id']; ?>" data-title="<?php echo esc_attr( $job['title'] ); ?>" data-url="<?php echo esc_url( $job['url'] ); ?>" data-company="<?php echo esc_attr( $job['company'] ); ?>" aria-label="<?php esc_attr_e( 'Save job', 'tj360p' ); ?>" aria-pressed="false">
				<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg>
			</button>
			<a class="tj-jcard__apply" href="<?php echo esc_url( $job['url'] ); ?>"><?php esc_html_e( 'View & Apply', 'tj360p' ); ?></a>
		</div>
	</article>
	<?php
	return ob_get_clean();
}
