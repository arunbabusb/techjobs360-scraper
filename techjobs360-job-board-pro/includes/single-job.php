<?php
/**
 * Single job page upgrades. Hooks into WP Job Manager's template actions so
 * no template files need to be overridden.
 *
 * Fixes observed on the live single-job page:
 *  - "By admin / <date>" author meta noise            -> hidden (CSS + filter)
 *  - empty grey company box when the logo is missing  -> initials fallback
 *  - no quick-facts summary                           -> chips bar (type, mode,
 *    seniority, salary, location, posted date, expiry)
 *  - dead end after the description                   -> related jobs, share,
 *    save, and a sticky mobile apply bar
 *  - expired jobs look identical to live ones         -> clear notice + link
 *    to similar live jobs
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'init', function () {
	if ( ! tj360p_on( 'enable_single' ) ) {
		return;
	}
	add_action( 'single_job_listing_start', 'tj360p_single_quick_facts', 5 );
	add_action( 'single_job_listing_start', 'tj360p_single_expired_notice', 4 );
	add_action( 'single_job_listing_end', 'tj360p_single_footer_blocks', 20 );
	add_action( 'wp_footer', 'tj360p_single_mobile_apply_bar' );
	add_filter( 'body_class', function ( $classes ) {
		if ( is_singular( 'job_listing' ) ) {
			$classes[] = 'tj360p-single-job';
		}
		return $classes;
	} );
} );

function tj360p_single_quick_facts() {
	$post = get_post();
	if ( ! $post ) {
		return;
	}
	$job   = tj360p_job_data( $post );
	$facts = array();

	foreach ( $job['types'] as $type ) {
		$facts[] = array( '💼', $type );
	}
	if ( $job['mode'] ) {
		$facts[] = array( 'remote' === $job['mode'] ? '🌍' : '🏢', ucfirst( $job['mode'] ) );
	}
	if ( $job['seniority'] ) {
		$facts[] = array( '📈', ucfirst( $job['seniority'] ) );
	}
	if ( $job['salary'] ) {
		$facts[] = array( '💰', $job['salary'] );
	}
	if ( $job['location'] ) {
		$facts[] = array( '📍', $job['location'] );
	}
	$facts[] = array(
		'🕒',
		__( 'Just posted', 'tj360p' ) === $job['time']
			? $job['time']
			: sprintf( __( 'Posted %s', 'tj360p' ), $job['time'] ),
	);

	$expires = get_post_meta( $post->ID, TJ360P_META_EXPIRES, true );
	if ( $expires ) {
		$expires_ts = strtotime( $expires );
		if ( $expires_ts && $expires_ts > time() ) {
			$days = (int) ceil( ( $expires_ts - time() ) / DAY_IN_SECONDS );
			if ( $days <= 7 ) {
				$facts[] = array( '⏳', sprintf( _n( 'Closes in %s day', 'Closes in %s days', $days, 'tj360p' ), $days ) );
			}
		}
	}

	echo '<div class="tj360-quick-facts" role="list">';
	foreach ( $facts as $f ) {
		echo '<span class="tj360-fact" role="listitem"><span aria-hidden="true">' . $f[0] . '</span> ' . esc_html( $f[1] ) . '</span>'; // phpcs:ignore WordPress.Security.EscapeOutput
	}
	echo '</div>';
}

function tj360p_single_expired_notice() {
	$post = get_post();
	if ( ! $post ) {
		return;
	}
	$expires    = get_post_meta( $post->ID, TJ360P_META_EXPIRES, true );
	$expired    = $expires && strtotime( $expires ) && strtotime( $expires ) < strtotime( 'today' );
	$filled     = '1' === get_post_meta( $post->ID, TJ360P_META_FILLED, true );
	if ( ! $expired && ! $filled ) {
		return;
	}
	$cats = wp_get_post_terms( $post->ID, TJ360P_TAX_CATEGORY );
	$link = ( ! is_wp_error( $cats ) && $cats ) ? tj360p_term_url( $cats[0], TJ360P_TAX_CATEGORY ) : tj360p_jobs_page_url();
	echo '<div class="tj360-expired-notice" role="status">'
		. '<strong>' . esc_html__( 'This position is no longer accepting applications.', 'tj360p' ) . '</strong> '
		. '<a href="' . esc_url( $link ) . '">' . esc_html__( 'Browse similar live jobs →', 'tj360p' ) . '</a>'
		. '</div>';
}

function tj360p_single_footer_blocks() {
	$post = get_post();
	if ( ! $post ) {
		return;
	}
	$job = tj360p_job_data( $post );

	// Share + save row.
	$url   = rawurlencode( $job['url'] );
	$title = rawurlencode( $job['title'] . ( $job['company'] ? ' at ' . $job['company'] : '' ) );
	echo '<div class="tj360-share-row">';
	echo '<button type="button" class="tj-save tj-save--labelled" data-tj-save="' . (int) $job['id'] . '" data-title="' . esc_attr( $job['title'] ) . '" data-url="' . esc_url( $job['url'] ) . '" data-company="' . esc_attr( $job['company'] ) . '" aria-pressed="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg> <span>' . esc_html__( 'Save job', 'tj360p' ) . '</span></button>';
	echo '<a class="tj-share-btn" rel="noopener nofollow" target="_blank" href="https://www.linkedin.com/sharing/share-offsite/?url=' . $url . '">LinkedIn</a>'; // phpcs:ignore WordPress.Security.EscapeOutput
	echo '<a class="tj-share-btn" rel="noopener nofollow" target="_blank" href="https://api.whatsapp.com/send?text=' . $title . '%20' . $url . '">WhatsApp</a>'; // phpcs:ignore WordPress.Security.EscapeOutput
	echo '<a class="tj-share-btn" rel="noopener nofollow" target="_blank" href="https://x.com/intent/post?text=' . $title . '&url=' . $url . '">X</a>'; // phpcs:ignore WordPress.Security.EscapeOutput
	echo '<button type="button" class="tj-share-btn" data-tj-copy="' . esc_url( $job['url'] ) . '">' . esc_html__( 'Copy link', 'tj360p' ) . '</button>';
	echo '</div>';

	// Related jobs: same primary category, newest first.
	$cats = wp_get_post_terms( $post->ID, TJ360P_TAX_CATEGORY, array( 'fields' => 'ids' ) );
	if ( is_wp_error( $cats ) || ! $cats ) {
		return;
	}
	$related = tj360p_cache_get( 'related_' . $post->ID, tj360p_opt( 'cache_ttl' ), function () use ( $post, $cats ) {
		$posts = tj360p_query_jobs( array(
			'posts_per_page' => (int) tj360p_opt( 'related_count' ),
			'post__not_in'   => array( $post->ID ),
			'tax_query'      => array(
				array(
					'taxonomy' => TJ360P_TAX_CATEGORY,
					'terms'    => array_slice( $cats, 0, 1 ),
				),
			),
		) );
		$out = '';
		foreach ( $posts as $p ) {
			$out .= tj360p_render_job_card( tj360p_job_data( $p ), 'row' );
		}
		return $out;
	} );
	if ( $related ) {
		echo '<div class="tj360-related"><h2 class="tj-section__title tj-section__title--sm">' . esc_html__( 'Similar jobs', 'tj360p' ) . '</h2><div class="tj-jobs-list">' . $related . '</div></div>'; // phpcs:ignore WordPress.Security.EscapeOutput
	}
}

/**
 * Sticky mobile apply bar. The apply target is the same one WP Job Manager's
 * own button uses, so the candidate never has to scroll back up on a phone.
 */
function tj360p_single_mobile_apply_bar() {
	if ( ! is_singular( 'job_listing' ) ) {
		return;
	}
	$post   = get_post();
	$method = function_exists( 'get_the_job_application_method' ) ? get_the_job_application_method( $post ) : null;
	$target = '';
	if ( $method && isset( $method->type ) ) {
		$target = 'email' === $method->type ? 'mailto:' . $method->email : $method->url;
	}
	if ( ! $target ) {
		$target = '#job-apply'; // scroll to WPJM's apply box as a fallback
	}
	?>
	<div class="tj-mobile-apply-bar" role="complementary" aria-label="<?php esc_attr_e( 'Apply for this job', 'tj360p' ); ?>">
		<div class="tj-mobile-apply-bar__text">
			<span class="tj-mobile-apply-bar__label"><?php echo esc_html( get_post_meta( $post->ID, TJ360P_META_COMPANY, true ) ); ?></span>
			<span class="tj-mobile-apply-bar__title"><?php echo esc_html( get_the_title( $post ) ); ?></span>
		</div>
		<a class="tj-mobile-apply-bar__button" href="<?php echo esc_url( $target ); ?>" <?php echo 0 === strpos( $target, 'http' ) ? 'target="_blank" rel="noopener nofollow"' : ''; ?>><?php esc_html_e( 'Apply Now', 'tj360p' ); ?></a>
	</div>
	<?php
}
