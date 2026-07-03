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
	foreach ( $defaults as $key => $default ) {
		if ( is_int( $default ) && ! in_array( $key, array( 'enable_design', 'enable_home', 'enable_single', 'enable_extras', 'enable_alerts', 'enable_schema', 'enable_perf', 'takeover' ), true ) ) {
			$out[ $key ] = isset( $input[ $key ] ) ? max( 0, (int) $input[ $key ] ) : $default;
		} elseif ( 'brand_color' === $key ) {
			$out[ $key ] = isset( $input[ $key ] ) ? ( sanitize_hex_color( $input[ $key ] ) ?: $default ) : $default;
		} elseif ( 'alerts_from' === $key ) {
			$out[ $key ] = isset( $input[ $key ] ) ? sanitize_email( $input[ $key ] ) : '';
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
