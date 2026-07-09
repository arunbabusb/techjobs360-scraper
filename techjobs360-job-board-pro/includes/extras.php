<?php
/**
 * Candidate-side extras that job seekers expect from a modern board but that
 * cost the server nothing: saved jobs, recently viewed, dark mode, back to
 * top. All state lives in localStorage — no accounts, no PII, cache-friendly.
 *
 * Shortcodes:
 *   [tj360_saved_jobs]      page showing everything the visitor bookmarked
 *   [tj360_recently_viewed] strip of the last jobs the visitor opened
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'init', function () {
	if ( ! tj360p_on( 'enable_extras' ) ) {
		return;
	}
	add_shortcode( 'tj360_saved_jobs', 'tj360p_sc_saved_jobs' );
	add_shortcode( 'tj360_recently_viewed', 'tj360p_sc_recently_viewed' );
	add_action( 'wp_footer', 'tj360p_dark_toggle_markup' );
} );

function tj360p_sc_saved_jobs() {
	// Rendered entirely by JS from localStorage; container only.
	return '<div class="tj360-saved-page" data-tj-saved-page>'
		. '<p class="tj360-saved-empty">' . esc_html__( 'No saved jobs yet. Tap the bookmark icon on any job to keep it here.', 'tj360p' ) . '</p>'
		. '</div>';
}

function tj360p_sc_recently_viewed() {
	return '<div class="tj360-recent" data-tj-recent hidden>'
		. '<h2 class="tj-section__title tj-section__title--sm">' . esc_html__( 'Recently viewed', 'tj360p' ) . '</h2>'
		. '<div class="tj360-recent__list"></div>'
		. '</div>';
}

function tj360p_dark_toggle_markup() {
	?>
	<button type="button" class="tj-dark-toggle" data-tj-dark-toggle aria-label="<?php esc_attr_e( 'Toggle dark mode', 'tj360p' ); ?>">
		<svg class="tj-dark-toggle__sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>
		<svg class="tj-dark-toggle__moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>
	</button>
	<?php
}

/**
 * Track views for "recently viewed": a tiny inline payload on single job
 * pages that the main JS picks up (works even when the page is edge-cached
 * because the data is baked into the job page itself).
 */
add_action( 'wp_footer', function () {
	if ( ! tj360p_on( 'enable_extras' ) || ! is_singular( 'job_listing' ) ) {
		return;
	}
	$post = get_post();
	$job  = tj360p_job_data( $post );
	printf(
		'<script type="application/json" id="tj360-view-payload">%s</script>',
		wp_json_encode( array(
			'id'      => $job['id'],
			'title'   => $job['title'],
			'url'     => $job['url'],
			'company' => $job['company'],
		) )
	);
} );

/**
 * Route the legacy taxonomy query-var URLs to the working /jobs/ filter
 * deep links. `/?job_listing_category=slug` (and _region/_type) resolve to
 * the static front page on this site — no taxonomy archive renders — yet
 * those URLs are all over Google's index, cached pages, and old posts.
 * A 301 here makes every one of them land on the jobs page with the right
 * filter preselected instead of silently showing the homepage.
 */
add_action( 'template_redirect', function () {
	if ( is_admin() || wp_doing_ajax() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
		return;
	}
	// Only rescue requests that landed on the front page / a non-archive
	// page; a real taxonomy archive (if rewrites ever return) keeps working.
	if ( is_tax() || is_post_type_archive( 'job_listing' ) ) {
		return;
	}
	$map = array(
		'job_listing_category' => TJ360P_TAX_CATEGORY,
		'job_listing_region'   => TJ360P_TAX_REGION,
		'job_listing_type'     => TJ360P_TAX_TYPE,
	);
	foreach ( $map as $param => $taxonomy ) {
		if ( empty( $_GET[ $param ] ) || ! is_string( $_GET[ $param ] ) ) {
			continue;
		}
		$slug = sanitize_title( wp_unslash( $_GET[ $param ] ) );
		if ( '' === $slug ) {
			continue;
		}
		wp_safe_redirect( tj360p_term_url( $slug, $taxonomy ), 301 );
		exit;
	}
}, 0 );
