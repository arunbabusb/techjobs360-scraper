<?php
/**
 * JobPosting JSON-LD. OFF by default because techjobs360-seo-enhancer.php
 * already emits full JobPosting schema — turn this on only after retiring
 * that snippet (duplicate JobPosting blocks trigger Search Console spam
 * signals). Kept here so the plugin is complete on its own.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'wp_head', function () {
	if ( ! tj360p_on( 'enable_schema' ) || ! is_singular( 'job_listing' ) ) {
		return;
	}
	$post = get_post();
	$job  = tj360p_job_data( $post );

	$expires = get_post_meta( $post->ID, TJ360P_META_EXPIRES, true );
	$schema  = array(
		'@context'      => 'https://schema.org/',
		'@type'         => 'JobPosting',
		'title'         => $job['title'],
		'description'   => wp_kses_post( apply_filters( 'the_content', $post->post_content ) ),
		'datePosted'    => get_the_date( 'c', $post ),
		'hiringOrganization' => array(
			'@type' => 'Organization',
			'name'  => $job['company'] ? $job['company'] : get_bloginfo( 'name' ),
		),
		'jobLocation'   => array(
			'@type'   => 'Place',
			'address' => array(
				'@type'           => 'PostalAddress',
				'addressLocality' => $job['location'],
			),
		),
	);
	if ( $expires && strtotime( $expires ) ) {
		$schema['validThrough'] = gmdate( 'c', strtotime( $expires ) );
	}
	if ( $job['types'] ) {
		$schema['employmentType'] = strtoupper( str_replace( array( ' ', '-' ), '_', $job['types'][0] ) );
	}
	if ( 'remote' === $job['mode'] ) {
		$schema['jobLocationType'] = 'TELECOMMUTE';
	}
	$sal_min = (float) get_post_meta( $post->ID, TJ360P_META_SALARY_MIN, true );
	$sal_max = (float) get_post_meta( $post->ID, TJ360P_META_SALARY_MAX, true );
	$sal_cur = get_post_meta( $post->ID, TJ360P_META_SALARY_CUR, true );
	if ( $sal_min > 0 || $sal_max > 0 ) {
		$schema['baseSalary'] = array(
			'@type'    => 'MonetaryAmount',
			'currency' => $sal_cur ? strtoupper( $sal_cur ) : 'USD',
			'value'    => array_filter( array(
				'@type'    => 'QuantitativeValue',
				'minValue' => $sal_min > 0 ? $sal_min : null,
				'maxValue' => $sal_max > 0 ? $sal_max : null,
				'unitText' => 'YEAR',
			) ),
		);
	}
	echo '<script type="application/ld+json">' . wp_json_encode( $schema, JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
} );
