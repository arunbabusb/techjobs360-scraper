<?php
/**
 * Plugin Name: TechJobs360 Job Dates
 * Description: Shows "Posted X days ago" on every job card (homepage, /jobs/ and AJAX-filtered results) and adds mobile-safe spacing.
 * Version: 1.0.0
 * Author: TechJobs360
 *
 * JobScout's card template prints company, location and job type but no date.
 * Rather than depend on a theme hook that may not fire, this post-processes the
 * HTML that WP Job Manager returns, so it works for the [jobs] shortcode and
 * for the AJAX results alike.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Insert a <time> element into each job card's .entry-meta.
 *
 * @param string $html Job listing markup.
 * @return string
 */
function tj360_add_dates_to_cards( $html ) {
	if ( ! is_string( $html ) || false === strpos( $html, 'job_listing' ) ) {
		return $html;
	}
	return preg_replace_callback(
		'~(<article[^>]*\bpost-(\d+)\b[^>]*>.*?)(</div>\s*</div>\s*</article>)~s',
		function ( $m ) {
			$ts = get_post_time( 'U', true, (int) $m[2] );
			if ( ! $ts || false !== strpos( $m[1], 'tj-posted' ) ) {
				return $m[0];
			}
			$ago  = human_time_diff( $ts, time() );
			$time = sprintf(
				'<span class="tj-posted"><time datetime="%s">%s</time></span>',
				esc_attr( gmdate( 'c', $ts ) ),
				esc_html( sprintf( /* translators: %s: time span */ __( 'Posted %s ago', 'techjobs360' ), $ago ) )
			);
			return $m[1] . $time . $m[3];
		},
		$html
	);
}
add_filter( 'job_manager_job_listings_output', 'tj360_add_dates_to_cards', 20 );

add_filter(
	'job_manager_get_listings_result',
	function ( $result ) {
		if ( is_array( $result ) && isset( $result['html'] ) ) {
			$result['html'] = tj360_add_dates_to_cards( $result['html'] );
		}
		return $result;
	}
);

add_action(
	'wp_head',
	function () {
		echo '<style id="tj360-job-dates">'
			. '.job_listing .tj-posted{display:block;margin-top:4px;font-size:.85em;color:#4b5563}'
			. '@media(max-width:600px){.job_listing .tj-posted{font-size:.9em}body{padding-bottom:84px}}'
			. '</style>';
	}
);
