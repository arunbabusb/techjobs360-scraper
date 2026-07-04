<?php
/**
 * TJ360 Job Intelligence Pro — Salary Parsing Patterns
 * Currency detection patterns and salary band definitions.
 */

if (!defined('ABSPATH')) exit;

return array(
    'currencies' => array(
        'INR' => array(
            'symbols' => array('₹', 'rs', 'rs.', 'inr', 'rupee', 'rupees'),
            'multipliers' => array(
                'lpa'   => 100000,
                'lakhs' => 100000,
                'lakh'  => 100000,
                'lac'   => 100000,
                'lacs'  => 100000,
                'l'     => 100000,
                'cr'    => 10000000,
                'crore' => 10000000,
                'k'     => 1000,
            ),
            'annual_multiplier_from_monthly' => 12,
            'bands' => array(
                '0-3 LPA'   => array(0, 300000),
                '3-6 LPA'   => array(300000, 600000),
                '6-10 LPA'  => array(600000, 1000000),
                '10-20 LPA' => array(1000000, 2000000),
                '20-40 LPA' => array(2000000, 4000000),
                '40+ LPA'   => array(4000000, PHP_INT_MAX),
            ),
        ),
        'USD' => array(
            'symbols' => array('$', 'usd', 'us$', 'usd$'),
            'multipliers' => array(
                'k' => 1000,
                'm' => 1000000
            ),
            'annual_multiplier_from_monthly' => 12,
            'bands' => array(
                '$0-50k'    => array(0, 50000),
                '$50-100k'  => array(50000, 100000),
                '$100-150k' => array(100000, 150000),
                '$150-200k' => array(150000, 200000),
                '$200k+'    => array(200000, PHP_INT_MAX),
            ),
        ),
        'GBP' => array(
            'symbols' => array('£', 'gbp', 'ukp'),
            'multipliers' => array(
                'k' => 1000,
                'm' => 1000000
            ),
            'annual_multiplier_from_monthly' => 12,
            'bands' => array(
                '£0-30k'    => array(0, 30000),
                '£30-50k'   => array(30000, 50000),
                '£50-80k'   => array(50000, 80000),
                '£80-120k'  => array(80000, 120000),
                '£120k+'    => array(120000, PHP_INT_MAX),
            ),
        ),
        'EUR' => array(
            'symbols' => array('€', 'eur', 'euro', 'euros'),
            'multipliers' => array(
                'k' => 1000,
                'm' => 1000000
            ),
            'annual_multiplier_from_monthly' => 12,
            'bands' => array(
                '€0-40k'    => array(0, 40000),
                '€40-60k'   => array(40000, 60000),
                '€60-90k'   => array(60000, 90000),
                '€90-130k'  => array(90000, 130000),
                '€130k+'    => array(130000, PHP_INT_MAX),
            ),
        ),
        'AED' => array(
            'symbols' => array('aed', 'dhs', 'dh', 'dirham'),
            'multipliers' => array(
                'k' => 1000,
                'm' => 1000000
            ),
            'annual_multiplier_from_monthly' => 12, // Usually quoted monthly in UAE
            'bands' => array(
                '0-10k AED/mo'    => array(0, 120000),
                '10k-20k AED/mo'  => array(120000, 240000),
                '20k-30k AED/mo'  => array(240000, 360000),
                '30k-50k AED/mo'  => array(360000, 600000),
                '50k+ AED/mo'     => array(600000, PHP_INT_MAX),
            ),
        ),
        'CAD' => array(
            'symbols' => array('c$', 'cad', 'ca$'),
            'multipliers' => array(
                'k' => 1000,
                'm' => 1000000
            ),
            'annual_multiplier_from_monthly' => 12,
            'bands' => array(
                'C$0-60k'    => array(0, 60000),
                'C$60-100k'  => array(60000, 100000),
                'C$100-150k' => array(100000, 150000),
                'C$150k+'    => array(150000, PHP_INT_MAX),
            ),
        ),
        'AUD' => array(
            'symbols' => array('a$', 'aud', 'au$'),
            'multipliers' => array(
                'k' => 1000,
                'm' => 1000000
            ),
            'annual_multiplier_from_monthly' => 12,
            'bands' => array(
                'A$0-70k'    => array(0, 70000),
                'A$70-120k'  => array(70000, 120000),
                'A$120-180k' => array(120000, 180000),
                'A$180k+'    => array(180000, PHP_INT_MAX),
            ),
        ),
        'SGD' => array(
            'symbols' => array('s$', 'sgd'),
            'multipliers' => array(
                'k' => 1000,
                'm' => 1000000
            ),
            'annual_multiplier_from_monthly' => 12,
            'bands' => array(
                'S$0-60k'    => array(0, 60000),
                'S$60-100k'  => array(60000, 100000),
                'S$100-150k' => array(100000, 150000),
                'S$150k+'    => array(150000, PHP_INT_MAX),
            ),
        ),
    ),
    'period_patterns' => array(
        'year'  => array('per year', 'per annum', 'p.a.', 'pa', 'annual', 'annually', '/year', '/yr', '/annum', 'lpa', '/ year', '/ yr', 'a year'),
        'month' => array('per month', 'monthly', '/month', '/mo', 'pm', 'pcm', '/ month', '/ mo', 'a month'),
        'hour'  => array('per hour', 'hourly', '/hour', '/hr', 'ph', '/ hour', '/ hr', 'an hour'),
        'day'   => array('per day', 'daily', '/day', '/ day', 'a day'),
        'week'  => array('per week', 'weekly', '/week', '/wk', 'pw', '/ week', '/ wk', 'a week'),
    ),
    'country_default_currency' => array(
        'India'          => 'INR',
        'United States'  => 'USD',
        'USA'            => 'USD',
        'United Kingdom' => 'GBP',
        'UK'             => 'GBP',
        'Canada'         => 'CAD',
        'Australia'      => 'AUD',
        'UAE'            => 'AED',
        'United Arab Emirates' => 'AED',
        'Singapore'      => 'SGD',
        'Germany'        => 'EUR',
        'France'         => 'EUR',
        'Netherlands'    => 'EUR',
        'Ireland'        => 'EUR',
        'Spain'          => 'EUR',
        'Italy'          => 'EUR',
        'Portugal'       => 'EUR',
        'Belgium'        => 'EUR',
        'Austria'        => 'EUR',
        'Finland'        => 'EUR',
        'Greece'         => 'EUR',
    ),
);
