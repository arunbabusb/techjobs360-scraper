<?php
/**
 * TJ360 Job Intelligence Pro — job_listing_region slug map
 *
 * Slugs MUST match job_scraper.py (REGION_CONTINENTS / REGION_COUNTRIES /
 * REMOTE_REGION) so plugin-classified jobs land in the same location tree the
 * scraper builds — one hierarchy, no parallel "United States" vs "USA" terms.
 * Countries absent here still resolve: the engine falls back to
 * sanitize_title(country name), which is exactly what the scraper's
 * _get_or_create_region_id() does for unknown countries.
 */

if (!defined('ABSPATH')) exit;

return array(
    // Continent display name (as used in data/cities.php) => term slug + name.
    // Note: cities.php says "South America"; the site's tree calls it Latin America.
    'continents' => array(
        'Asia'          => array('slug' => 'asia',          'name' => 'Asia'),
        'Europe'        => array('slug' => 'europe',        'name' => 'Europe'),
        'North America' => array('slug' => 'north-america', 'name' => 'North America'),
        'South America' => array('slug' => 'latin-america', 'name' => 'Latin America'),
        'Africa'        => array('slug' => 'africa',        'name' => 'Africa'),
        'Oceania'       => array('slug' => 'oceania',       'name' => 'Oceania'),
    ),

    // Country display name (as used in data/cities.php) => canonical region slug/name.
    'countries' => array(
        'India'          => array('slug' => 'india',          'name' => 'India'),
        'USA'            => array('slug' => 'united-states',  'name' => 'United States'),
        'United States'  => array('slug' => 'united-states',  'name' => 'United States'),
        'UK'             => array('slug' => 'united-kingdom', 'name' => 'United Kingdom'),
        'United Kingdom' => array('slug' => 'united-kingdom', 'name' => 'United Kingdom'),
        'Canada'         => array('slug' => 'canada',         'name' => 'Canada'),
        'Australia'      => array('slug' => 'australia',      'name' => 'Australia'),
        'Germany'        => array('slug' => 'germany',        'name' => 'Germany'),
        'France'         => array('slug' => 'france',         'name' => 'France'),
        'Netherlands'    => array('slug' => 'netherlands',    'name' => 'Netherlands'),
        'Spain'          => array('slug' => 'spain',          'name' => 'Spain'),
        'Ireland'        => array('slug' => 'ireland',        'name' => 'Ireland'),
        'UAE'            => array('slug' => 'uae',            'name' => 'UAE'),
        'United Arab Emirates' => array('slug' => 'uae',      'name' => 'UAE'),
        'Singapore'      => array('slug' => 'singapore',      'name' => 'Singapore'),
        'Japan'          => array('slug' => 'japan',          'name' => 'Japan'),
        'South Korea'    => array('slug' => 'south-korea',    'name' => 'South Korea'),
        'China'          => array('slug' => 'china',          'name' => 'China'),
        'Mexico'         => array('slug' => 'mexico',         'name' => 'Mexico'),
        'Brazil'         => array('slug' => 'brazil',         'name' => 'Brazil'),
        'Argentina'      => array('slug' => 'argentina',      'name' => 'Argentina'),
        'Colombia'       => array('slug' => 'colombia',       'name' => 'Colombia'),
        'South Africa'   => array('slug' => 'south-africa',   'name' => 'South Africa'),
        'Nigeria'        => array('slug' => 'nigeria',        'name' => 'Nigeria'),
        'Egypt'          => array('slug' => 'egypt',          'name' => 'Egypt'),
        'Kenya'          => array('slug' => 'kenya',          'name' => 'Kenya'),
        'Morocco'        => array('slug' => 'morocco',        'name' => 'Morocco'),
    ),

    // Remote/anywhere jobs get the scraper's Remote/Global bucket.
    'remote' => array('slug' => 'remote-global', 'name' => 'Remote/Global'),
);
