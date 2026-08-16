<?php
/**
 * Settings screen: Job Listings → Job Board Pro.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'admin_menu', function () {
	add_submenu_page(
		'edit.php?post_type=job_listing',
		__( 'Job Board Pro', 'tj360p' ),
		__( 'Job Board Pro', 'tj360p' ),
		'manage_options',
		'tj360p',
		'tj360p_settings_page'
	);
} );

add_action( 'admin_init', function () {
	register_setting( 'tj360p', 'tj360p_options', array(
		'type'              => 'array',
		'sanitize_callback' => 'tj360p_sanitize_options',
	) );
} );

function tj360p_sanitize_options( $input ) {
	$defaults = tj360p_defaults();
	$out      = array();
	$toggles = array( 'enable_design', 'enable_home', 'enable_single', 'enable_extras', 'enable_alerts', 'enable_schema', 'enable_perf', 'enable_ads', 'ads_loader', 'takeover' );
	foreach ( $defaults as $key => $default ) {
		if ( is_int( $default ) && ! in_array( $key, $toggles, true ) ) {
			$out[ $key ] = isset( $input[ $key ] ) ? max( 0, (int) $input[ $key ] ) : $default;
		} elseif ( 'brand_color' === $key ) {
			$out[ $key ] = isset( $input[ $key ] ) ? ( sanitize_hex_color( $input[ $key ] ) ?: $default ) : $default;
		} elseif ( 'alerts_from' === $key ) {
			$out[ $key ] = isset( $input[ $key ] ) ? sanitize_email( $input[ $key ] ) : '';
		} elseif ( 'ads_client' === $key ) {
			// Accept a bare publisher number too, and normalise it. Anything
			// that still isn't a valid ca-pub-… ID is stored blank, which
			// switches every ad unit off rather than emitting broken markup.
			$raw = isset( $input[ $key ] ) ? trim( (string) $input[ $key ] ) : '';
			if ( preg_match( '/^[0-9]{10,20}$/', $raw ) ) {
				$raw = 'ca-pub-' . $raw;
			}
			$out[ $key ] = preg_match( '/^ca-pub-[0-9]{10,20}$/', $raw ) ? $raw : '';
		} elseif ( 0 === strpos( $key, 'ads_slot_' ) ) {
			$out[ $key ] = isset( $input[ $key ] ) ? preg_replace( '/[^0-9]/', '', (string) $input[ $key ] ) : '';
		} else {
			$out[ $key ] = empty( $input[ $key ] ) ? 0 : 1;
		}
	}
	tj360p_flush_caches();
	return $out;
}

function tj360p_settings_page() {
	$o = wp_parse_args( (array) get_option( 'tj360p_options', array() ), tj360p_defaults() );

	$toggle = function ( $key, $label, $hint = '' ) use ( $o ) {
		printf(
			'<tr><th scope="row">%s</th><td><label><input type="checkbox" name="tj360p_options[%s]" value="1" %s> %s</label>%s</td></tr>',
			esc_html( $label ),
			esc_attr( $key ),
			checked( ! empty( $o[ $key ] ), true, false ),
			esc_html__( 'Enabled', 'tj360p' ),
			$hint ? '<p class="description">' . esc_html( $hint ) . '</p>' : ''
		);
	};
	$number = function ( $key, $label, $hint = '' ) use ( $o ) {
		printf(
			'<tr><th scope="row">%s</th><td><input type="number" min="0" name="tj360p_options[%s]" value="%s" class="small-text">%s</td></tr>',
			esc_html( $label ),
			esc_attr( $key ),
			esc_attr( $o[ $key ] ),
			$hint ? '<p class="description">' . esc_html( $hint ) . '</p>' : ''
		);
	};
	?>
	<div class="wrap">
		<h1><?php esc_html_e( 'TechJobs360 Job Board Pro', 'tj360p' ); ?></h1>
		<p><?php esc_html_e( 'Homepage shortcodes: [tj360_home] for everything, or [tj360_hero] [tj360_categories] [tj360_featured_jobs] [tj360_latest_jobs] [tj360_companies] [tj360_cta]. Also: [tj360_job_alerts] [tj360_saved_jobs] [tj360_recently_viewed].', 'tj360p' ); ?></p>
		<form action="options.php" method="post">
			<?php settings_fields( 'tj360p' ); ?>
			<h2><?php esc_html_e( 'Modules', 'tj360p' ); ?></h2>
			<table class="form-table" role="presentation">
				<?php
				$toggle( 'enable_design', __( 'Design system', 'tj360p' ), __( 'Single stylesheet + inline critical CSS for all tj- components.', 'tj360p' ) );
				$toggle( 'takeover', __( 'Takeover mode', 'tj360p' ), __( 'Dequeue the legacy pro-v9 / UI-kit stylesheets so only one design system loads.', 'tj360p' ) );
				$toggle( 'enable_home', __( 'Homepage sections', 'tj360p' ) );
				$toggle( 'enable_single', __( 'Single job enhancements', 'tj360p' ) );
				$toggle( 'enable_extras', __( 'Saved jobs / recently viewed / dark mode', 'tj360p' ) );
				$toggle( 'enable_alerts', __( 'Email job alerts', 'tj360p' ) );
				$toggle( 'enable_schema', __( 'JobPosting schema', 'tj360p' ), __( 'Keep OFF while the SEO Enhancer snippet is active — duplicate JobPosting markup hurts.', 'tj360p' ) );
				$toggle( 'enable_perf', __( 'Performance tweaks', 'tj360p' ) );
				$toggle( 'enable_ads', __( 'AdSense placements', 'tj360p' ), __( 'Prints the AdSense loader in <head> and renders the ad units configured below.', 'tj360p' ) );
				?>
			</table>
			<h2><?php esc_html_e( 'Homepage', 'tj360p' ); ?></h2>
			<table class="form-table" role="presentation">
				<?php
				$number( 'categories_count', __( 'Category cards', 'tj360p' ) );
				$number( 'featured_count', __( 'Featured jobs', 'tj360p' ) );
				$number( 'latest_count', __( 'Latest jobs', 'tj360p' ) );
				$number( 'companies_count', __( 'Top companies', 'tj360p' ) );
				$number( 'related_count', __( 'Related jobs (single page)', 'tj360p' ) );
				?>
				<tr>
					<th scope="row"><?php esc_html_e( 'Brand color', 'tj360p' ); ?></th>
					<td><input type="text" name="tj360p_options[brand_color]" value="<?php echo esc_attr( $o['brand_color'] ); ?>" class="regular-text" placeholder="#654cf6"></td>
				</tr>
			</table>
			<h2><?php esc_html_e( 'AdSense', 'tj360p' ); ?></h2>
			<p class="description">
				<?php esc_html_e( 'Create each unit in AdSense → Ads → By ad unit → Display ad (responsive), then paste its numeric slot ID here. A placement with an empty slot renders nothing at all, so you can enable them one at a time.', 'tj360p' ); ?>
			</p>
			<table class="form-table" role="presentation">
				<?php
				$toggle(
					'ads_loader',
					__( 'Print the AdSense loader', 'tj360p' ),
					tj360p_ads_sitekit_active()
						? __( 'Site Kit is active — if its AdSense module is connected it already prints the loader. Turn this OFF so the script is not loaded twice. The ad units below keep working either way.', 'tj360p' )
						: __( 'Adds adsbygoogle.js to <head>. Turn OFF only if Site Kit or another plugin already does it — loading it twice is an AdSense setup error. The ad units below keep working either way.', 'tj360p' )
				);
				?>
				<tr>
					<th scope="row"><?php esc_html_e( 'Publisher ID', 'tj360p' ); ?></th>
					<td>
						<input type="text" name="tj360p_options[ads_client]" value="<?php echo esc_attr( $o['ads_client'] ); ?>" class="regular-text" placeholder="ca-pub-0000000000000000">
						<p class="description"><?php esc_html_e( 'Blank or malformed switches every ad unit off.', 'tj360p' ); ?></p>
					</td>
				</tr>
				<tr>
					<th scope="row"><?php esc_html_e( 'In-feed slot', 'tj360p' ); ?></th>
					<td>
						<input type="text" name="tj360p_options[ads_slot_infeed]" value="<?php echo esc_attr( $o['ads_slot_infeed'] ); ?>" class="regular-text" placeholder="1234567890">
						<p class="description"><?php esc_html_e( 'Rendered between job cards in the Latest Jobs list.', 'tj360p' ); ?></p>
					</td>
				</tr>
				<?php $number( 'ads_infeed_after', __( 'In-feed after card #', 'tj360p' ), __( 'Skipped when the list is not longer than this, so the ad is never the last item.', 'tj360p' ) ); ?>
				<tr>
					<th scope="row"><?php esc_html_e( 'In-content slot', 'tj360p' ); ?></th>
					<td>
						<input type="text" name="tj360p_options[ads_slot_incontent]" value="<?php echo esc_attr( $o['ads_slot_incontent'] ); ?>" class="regular-text" placeholder="1234567890">
						<p class="description"><?php esc_html_e( 'Single job pages, after the description and before Similar jobs.', 'tj360p' ); ?></p>
					</td>
				</tr>
				<tr>
					<th scope="row"><?php esc_html_e( 'Sidebar slot', 'tj360p' ); ?></th>
					<td>
						<input type="text" name="tj360p_options[ads_slot_sidebar]" value="<?php echo esc_attr( $o['ads_slot_sidebar'] ); ?>" class="regular-text" placeholder="1234567890">
						<p class="description"><?php esc_html_e( 'Place with the [tj360_ad placement="sidebar"] shortcode in a widget area.', 'tj360p' ); ?></p>
					</td>
				</tr>
			</table>
			<h2><?php esc_html_e( 'Caching & alerts', 'tj360p' ); ?></h2>
			<table class="form-table" role="presentation">
				<?php
				$number( 'cache_ttl', __( 'Job list cache (seconds)', 'tj360p' ) );
				$number( 'cache_ttl_terms', __( 'Counts/stats cache (seconds)', 'tj360p' ) );
				$number( 'digest_hour', __( 'Daily digest hour (0–23)', 'tj360p' ) );
				?>
				<tr>
					<th scope="row"><?php esc_html_e( 'Alerts “From” address', 'tj360p' ); ?></th>
					<td><input type="email" name="tj360p_options[alerts_from]" value="<?php echo esc_attr( $o['alerts_from'] ); ?>" class="regular-text" placeholder="jobs@techjobs360.com"></td>
				</tr>
			</table>
			<?php submit_button(); ?>
		</form>
	</div>
	<?php
}
