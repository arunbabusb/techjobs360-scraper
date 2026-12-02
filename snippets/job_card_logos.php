/**
 * TJ360 - real logos on job cards (2 Dec 2026). Undo: switch this snippet off.
 *
 * A job listing's featured image is the 1200x675 Discover card (dark navy, the
 * company mark small in the middle). WP Job Manager's lists (home "Latest jobs",
 * job archives, "Load more") draw the company logo from that image, so the cards
 * showed a dark tile with a tiny mark. When a list asks for the logo, this gives
 * it the company's real square logo (tj360-logo-<company>, from real_logos.py and
 * the job engine); a company without one gets a plain light tile. The Discover
 * card stays the featured image for Google Discover and social shares.
 */
if ( ! function_exists( 'tj360jl_logo_for' ) ) {

function tj360jl_map() {
	if ( function_exists( 'tj360_logo_map' ) ) { return tj360_logo_map(); }
	static $map = null;
	if ( null !== $map ) { return $map; }
	$map = get_transient( 'tj360_logo_map' );
	if ( ! is_array( $map ) ) {
		global $wpdb;
		$map = array();
		foreach ( (array) $wpdb->get_results( "SELECT ID, post_name FROM {$wpdb->posts} WHERE post_type = 'attachment' AND post_name LIKE 'tj360-logo-%'" ) as $r ) {
			$map[ substr( $r->post_name, 11 ) ] = (int) $r->ID;
		}
		set_transient( 'tj360_logo_map', $map, HOUR_IN_SECONDS );
	}
	return $map;
}

function tj360jl_tile_id() {
	$id = get_transient( 'tj360jl_tile' );
	if ( false === $id ) {
		global $wpdb;
		$id = (int) $wpdb->get_var( "SELECT ID FROM {$wpdb->posts} WHERE post_type = 'attachment' AND post_name = 'tj360-tile-generic' LIMIT 1" );
		set_transient( 'tj360jl_tile', $id, DAY_IN_SECONDS );
	}
	return (int) $id;
}

/** Real logo (or light tile) attachment id for a job listing whose featured image is a generated card. */
function tj360jl_logo_for( $job, $thumb_id ) {
	$file = (string) get_post_meta( (int) $thumb_id, '_wp_attached_file', true );
	if ( preg_match( '#(^|/)(logo-(?!ph-)[a-z0-9-]+|tj360-logo-[a-z0-9]+)\.(jpe?g|png|webp)$#i', $file ) ) { return 0; }   // already a real logo
	$key = preg_replace( '/[^a-z0-9]+/', '', strtolower( html_entity_decode( (string) get_post_meta( $job->ID, '_company_name', true ), ENT_QUOTES, 'UTF-8' ) ) );
	$map = tj360jl_map();
	if ( '' !== $key && isset( $map[ $key ] ) ) { return $map[ $key ]; }
	if ( preg_match( '#discover-hero-([a-z0-9-]+?)(-\d+)?\.(jpe?g|png|webp)$#i', $file, $m ) ) {
		$k2 = str_replace( '-', '', strtolower( $m[1] ) );
		if ( isset( $map[ $k2 ] ) ) { return $map[ $k2 ]; }
		return tj360jl_tile_id();
	}
	return 0;
}

function tj360jl_in_company_logo() {
	foreach ( debug_backtrace( DEBUG_BACKTRACE_IGNORE_ARGS, 10 ) as $f ) {
		if ( isset( $f['function'] ) && in_array( $f['function'], array( 'get_the_company_logo', 'the_company_logo' ), true ) ) { return true; }
	}
	return false;
}

// WP Job Manager: the_company_logo() -> get_the_company_logo() -> wp_get_attachment_image_src( featured image ).
add_filter( 'wp_get_attachment_image_src', function ( $image, $id, $size ) {
	static $busy = false;
	if ( $busy || ! $image || ( is_admin() && ! wp_doing_ajax() ) ) { return $image; }
	$job = get_post();
	if ( ! $job || 'job_listing' !== $job->post_type || (int) get_post_thumbnail_id( $job ) !== (int) $id || ! tj360jl_in_company_logo() ) { return $image; }
	$logo = tj360jl_logo_for( $job, $id );
	if ( ! $logo ) { return $image; }
	$busy = true;
	$src  = wp_get_attachment_image_src( $logo, 'thumbnail' );
	$busy = false;
	return $src ? $src : $image;
}, 20, 3 );

// Themes that print the featured image itself in job lists.
add_filter( 'post_thumbnail_html', function ( $html, $post_id, $thumb_id ) {
	if ( is_admin() && ! wp_doing_ajax() ) { return $html; }
	$job = get_post( $post_id );
	if ( ! $job || 'job_listing' !== $job->post_type || is_singular( 'job_listing' ) ) { return $html; }
	$logo = tj360jl_logo_for( $job, $thumb_id );
	if ( ! $logo ) { return $html; }
	$name = (string) get_post_meta( $job->ID, '_company_name', true );
	return wp_get_attachment_image( $logo, 'thumbnail', false, array( 'class' => 'company_logo', 'alt' => $name, 'loading' => 'lazy' ) );
}, 20, 3 );

add_action( 'wp_head', function () {
	if ( is_admin() ) { return; }
	// Real logos are square marks on white: show them whole, on white, not cropped.
	echo '<style id="tj360jl-css">.job_listings .company_logo,.job_listings figure.company-logo img,ul.job_listings li img.company_logo{object-fit:contain!important;background:#fff!important;padding:4px;box-sizing:border-box}</style>';
}, 101 );
}
