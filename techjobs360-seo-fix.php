<?php
/**
 * Plugin Name: TechJobs360 Helper
 * Plugin URI:  https://techjobs360.com
 * Description: Slim helper plugin — enqueues menu-fix JS, fixes the
 *              "Internships" menu link, lazy-loads company logos, and
 *              preconnects to Google Fonts. All SEO/meta/OG/schema is
 *              left to Rank Math (do not duplicate).
 * Version:     2.0.0
 * Author:      TechJobs360
 * License:     GPL-2.0+
 */

if ( ! defined( 'ABSPATH' ) ) {
    exit;
}

/* 1. Enqueue menu-fix JS (CSS lives in the child theme) */
add_action( 'wp_enqueue_scripts', function () {
    wp_enqueue_script(
        'tj-menu-fix',
        plugin_dir_url( __FILE__ ) . 'techjobs360-menu-fix.js',
        array(),
        '2.0.0',
        true
    );
} );

/* 2. Font preconnect (cheap perf win) */
add_action( 'wp_head', function () {
    echo '<link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>' . "\n";
    echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\n";
}, 1 );

/* 3. Fix "Internships" menu item that points to cybersecurity */
add_filter( 'wp_nav_menu_objects', function ( $items ) {
    foreach ( $items as $item ) {
        if (
            strtolower( $item->title ) === 'internships' &&
            strpos( $item->url, 'cybersecurity' ) !== false
        ) {
            $item->url = str_replace(
                'job_listing_category=cybersecurity',
                'job_listing_category=internships',
                $item->url
            );
        }
    }
    return $items;
}, 10, 1 );

/* 4. Lazy-load company logos only (NEVER blanket-lazy — would hurt LCP) */
add_filter( 'wp_get_attachment_image_attributes', function ( $attr ) {
    if ( is_admin() || isset( $attr['loading'] ) ) {
        return $attr;
    }
    $class = isset( $attr['class'] ) ? $attr['class'] : '';
    if (
        strpos( $class, 'company-logo' )   !== false ||
        strpos( $class, 'company_logo' )   !== false ||
        strpos( $class, 'job_listing-logo' ) !== false
    ) {
        $attr['loading'] = 'lazy';
    }
    return $attr;
}, 10, 1 );

/* ═══════════════════════════════════════════════════════════════════════════
   5. SCHEMA.ORG JobPosting STRUCTURED DATA (kept — Rank Math's job schema
      coverage is inconsistent for WP Job Manager custom fields).
   ═══════════════════════════════════════════════════════════════════════════ */

add_action( 'wp_head', 'tj_add_job_schema', 10 );

function tj_add_job_schema() {
    if ( ! is_singular( 'job_listing' ) ) {
        return;
    }

    $post_id = get_the_ID();
    $post    = get_post( $post_id );

    $company      = get_post_meta( $post_id, '_company_name',    true );
    $company_url  = get_post_meta( $post_id, '_company_website', true );
    $location     = get_post_meta( $post_id, '_job_location',    true );
    $job_type     = get_post_meta( $post_id, '_job_type',        true );
    $salary       = get_post_meta( $post_id, '_job_salary',      true );
    $apply_url    = get_post_meta( $post_id, '_application',     true );
    $closing_date = get_post_meta( $post_id, '_job_expires',     true );
    $remote       = get_post_meta( $post_id, '_remote_position', true );

    $employment_type_map = array(
        'full-time'  => 'FULL_TIME',
        'part-time'  => 'PART_TIME',
        'contract'   => 'CONTRACTOR',
        'temporary'  => 'TEMPORARY',
        'internship' => 'INTERN',
        'freelance'  => 'OTHER',
        'volunteer'  => 'VOLUNTEER',
    );
    $employment_type = 'FULL_TIME';
    if ( $job_type ) {
        $slug = sanitize_title( $job_type );
        $employment_type = isset( $employment_type_map[ $slug ] ) ? $employment_type_map[ $slug ] : 'FULL_TIME';
    }

    $job_location_block = null;
    if ( ! $remote && $location ) {
        $country_code = 'IN';
        $known_countries = array(
            'india' => 'IN', 'usa' => 'US', 'united states' => 'US',
            'uk' => 'GB', 'united kingdom' => 'GB', 'germany' => 'DE',
            'singapore' => 'SG', 'australia' => 'AU', 'canada' => 'CA', 'uae' => 'AE',
        );
        $loc_lower = strtolower( $location );
        foreach ( $known_countries as $name => $code ) {
            if ( strpos( $loc_lower, $name ) !== false ) { $country_code = $code; break; }
        }
        $job_location_block = array(
            '@type'   => 'Place',
            'address' => array(
                '@type'           => 'PostalAddress',
                'addressLocality' => esc_html( $location ),
                'addressCountry'  => $country_code,
            ),
        );
    }

    $hiring_org = array(
        '@type' => 'Organization',
        'name'  => $company ? esc_html( $company ) : esc_html( get_bloginfo( 'name' ) ),
    );
    if ( $company_url ) {
        $hiring_org['sameAs'] = esc_url( $company_url );
    }

    $schema = array(
        '@context'           => 'https://schema.org',
        '@type'              => 'JobPosting',
        'title'              => esc_html( get_the_title( $post_id ) ),
        'description'        => wp_strip_all_tags( $post->post_content ),
        'datePosted'         => get_the_date( 'c', $post_id ),
        'hiringOrganization' => $hiring_org,
        'employmentType'     => $employment_type,
        'jobLocationType'    => $remote ? 'TELECOMMUTE' : 'ON_SITE',
    );

    if ( ! $remote && $job_location_block ) {
        $schema['jobLocation'] = $job_location_block;
    }
    if ( $remote ) {
        $schema['applicantLocationRequirements'] = array( '@type' => 'Country', 'name' => 'Worldwide' );
    }
    if ( $closing_date ) {
        $ts = strtotime( $closing_date );
        if ( $ts ) { $schema['validThrough'] = date( 'c', $ts ); }
    }
    if ( $apply_url ) {
        $schema['url']      = esc_url( get_permalink( $post_id ) );
        $schema['applyUrl'] = esc_url( $apply_url );
    }

    if ( $salary ) {
        $currency_map = array(
            '₹' => 'INR', 'Rs' => 'INR', 'INR' => 'INR',
            '$' => 'USD', 'USD' => 'USD', '£' => 'GBP', 'GBP' => 'GBP',
            '€' => 'EUR', 'EUR' => 'EUR',
            'AED' => 'AED', 'SGD' => 'SGD', 'AUD' => 'AUD',
        );
        $currency = null;
        foreach ( $currency_map as $sym => $code ) {
            if ( mb_strpos( $salary, $sym ) !== false ) { $currency = $code; break; }
        }
        if ( $currency ) {
            $parse_num = function ( $s ) {
                $s = strtolower( trim( $s ) );
                $n = floatval( preg_replace( '/[^0-9\.]/', '', $s ) );
                if ( substr( $s, -1 ) === 'k' ) { $n *= 1000; }
                return $n;
            };
            if ( preg_match( '/([0-9][0-9,\.]*\s*[kK]?)\s*[-–—to]+\s*([0-9][0-9,\.]*\s*[kK]?)/', $salary, $m ) ) {
                $min_v = $parse_num( $m[1] ); $max_v = $parse_num( $m[2] );
                if ( $min_v > 0 && $max_v >= $min_v ) {
                    $schema['baseSalary'] = array(
                        '@type'    => 'MonetaryAmount',
                        'currency' => $currency,
                        'value'    => array(
                            '@type'    => 'QuantitativeValue',
                            'minValue' => $min_v,
                            'maxValue' => $max_v,
                            'unitText' => 'YEAR',
                        ),
                    );
                }
            } else {
                $n = $parse_num( $salary );
                if ( $n > 0 ) {
                    $schema['baseSalary'] = array(
                        '@type'    => 'MonetaryAmount',
                        'currency' => $currency,
                        'value'    => array(
                            '@type'    => 'QuantitativeValue',
                            'value'    => $n,
                            'unitText' => 'YEAR',
                        ),
                    );
                }
            }
        }
    }

    echo '<script type="application/ld+json">'
        . wp_json_encode( $schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE )
        . '</script>' . "\n";
}

/* 6. WebSite schema on homepage (search action box in Google) */
add_action( 'wp_head', function () {
    if ( ! ( is_front_page() || is_home() ) ) { return; }
    $schema = array(
        '@context'        => 'https://schema.org',
        '@type'           => 'WebSite',
        'name'            => get_bloginfo( 'name' ),
        'url'             => home_url( '/' ),
        'description'     => get_bloginfo( 'description' ),
        'potentialAction' => array(
            '@type'       => 'SearchAction',
            'target'      => array(
                '@type'       => 'EntryPoint',
                'urlTemplate' => home_url( '/?s={search_term_string}' ),
            ),
            'query-input' => 'required name=search_term_string',
        ),
    );
    $logo_id = get_theme_mod( 'custom_logo' );
    if ( $logo_id ) {
        $logo = wp_get_attachment_image_src( $logo_id, 'full' );
        if ( $logo ) { $schema['image'] = $logo[0]; }
    }
    echo '<script type="application/ld+json">'
        . wp_json_encode( $schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE )
        . '</script>' . "\n";
}, 10 );
