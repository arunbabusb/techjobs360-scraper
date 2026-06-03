<?php
/**
 * TechJobs360 SEO Helper Functions (standalone fallback)
 *
 * The same functions live inside techjobs360-seo-enhancer.php. This file is
 * required by rankmath-job-fix.php as a safety net so the JobPosting schema
 * fix still works even if the SEO Enhancer plugin is deactivated.
 *
 * If the SEO Enhancer is active, its definitions win (loaded first because
 * its plugin file is included before this is required), and these no-op.
 */

if (!defined('ABSPATH')) exit;

if (!function_exists('tj360_decode_entities')) {
    function tj360_decode_entities($text): string {
        if ($text === null || $text === '') return '';
        if (is_array($text)) $text = implode(', ', $text);
        $s = (string) $text;
        $prev = '';
        $rounds = 0;
        while ($prev !== $s && $rounds < 3) {
            $prev = $s;
            $s = html_entity_decode($s, ENT_QUOTES | ENT_HTML5, 'UTF-8');
            $rounds++;
        }
        return trim(preg_replace('/\s+/u', ' ', $s));
    }
}

if (!function_exists('tj360_country_to_iso')) {
    function tj360_country_to_iso(string $country): string {
        $c = strtolower(trim($country));
        if ($c === '') return '';
        $map = [
            'united states' => 'US', 'usa' => 'US', 'us' => 'US', 'america' => 'US',
            'united kingdom' => 'GB', 'uk' => 'GB', 'gb' => 'GB', 'britain' => 'GB', 'england' => 'GB',
            'canada' => 'CA', 'ca' => 'CA',
            'australia' => 'AU', 'au' => 'AU',
            'india' => 'IN', 'in' => 'IN',
            'germany' => 'DE', 'de' => 'DE', 'deutschland' => 'DE',
            'france' => 'FR', 'fr' => 'FR',
            'spain' => 'ES', 'es' => 'ES', 'espana' => 'ES',
            'italy' => 'IT', 'it' => 'IT',
            'netherlands' => 'NL', 'nl' => 'NL', 'holland' => 'NL',
            'ireland' => 'IE', 'ie' => 'IE',
            'poland' => 'PL', 'pl' => 'PL',
            'portugal' => 'PT', 'pt' => 'PT',
            'sweden' => 'SE', 'se' => 'SE',
            'norway' => 'NO', 'no' => 'NO',
            'finland' => 'FI', 'fi' => 'FI',
            'denmark' => 'DK', 'dk' => 'DK',
            'mexico' => 'MX', 'mx' => 'MX',
            'brazil' => 'BR', 'br' => 'BR', 'brasil' => 'BR',
            'argentina' => 'AR', 'ar' => 'AR',
            'colombia' => 'CO', 'co' => 'CO',
            'singapore' => 'SG', 'sg' => 'SG',
            'japan' => 'JP', 'jp' => 'JP',
            'china' => 'CN', 'cn' => 'CN',
            'south korea' => 'KR', 'korea' => 'KR', 'kr' => 'KR',
            'uae' => 'AE', 'united arab emirates' => 'AE', 'ae' => 'AE',
            'south africa' => 'ZA', 'za' => 'ZA',
            'nigeria' => 'NG', 'ng' => 'NG',
            'kenya' => 'KE', 'ke' => 'KE',
            'egypt' => 'EG', 'eg' => 'EG',
            'morocco' => 'MA', 'ma' => 'MA',
        ];
        return $map[$c] ?? '';
    }
}

if (!function_exists('tj360_parse_location')) {
    function tj360_parse_location(string $location): array {
        $location = tj360_decode_entities($location);
        if ($location === '' || stripos($location, 'remote') !== false
            || stripos($location, 'worldwide') !== false
            || stripos($location, 'anywhere') !== false) {
            return ['', ''];
        }
        $parts = array_map('trim', explode(',', $location));
        if (count($parts) >= 2) {
            return [$parts[0], tj360_country_to_iso(end($parts))];
        }
        $iso = tj360_country_to_iso($location);
        if ($iso) return ['', $iso];
        return [$location, ''];
    }
}

if (!function_exists('tj360_is_remote_job')) {
    function tj360_is_remote_job(string $title, string $description, string $location): bool {
        $haystack = strtolower("$title $description $location");
        foreach (['remote', 'work from home', 'wfh', 'telecommute', 'anywhere', 'work from anywhere'] as $s) {
            if (strpos($haystack, $s) !== false) return true;
        }
        return false;
    }
}

if (!function_exists('tj360_detect_currency')) {
    function tj360_detect_currency(string $description, string $location_iso): string {
        if (strpos($description, '£') !== false) return 'GBP';
        if (strpos($description, '€') !== false) return 'EUR';
        if (strpos($description, '₹') !== false) return 'INR';
        if (strpos($description, '$') !== false) {
            if ($location_iso === 'AU') return 'AUD';
            if ($location_iso === 'CA') return 'CAD';
            return 'USD';
        }
        $by_iso = [
            'GB' => 'GBP', 'IN' => 'INR', 'AU' => 'AUD', 'CA' => 'CAD',
            'US' => 'USD', 'DE' => 'EUR', 'FR' => 'EUR', 'NL' => 'EUR',
            'IE' => 'EUR', 'ES' => 'EUR', 'IT' => 'EUR', 'PT' => 'EUR',
            'PL' => 'PLN', 'SE' => 'SEK', 'NO' => 'NOK', 'DK' => 'DKK',
            'JP' => 'JPY', 'SG' => 'SGD', 'AE' => 'AED', 'ZA' => 'ZAR',
            'MX' => 'MXN', 'BR' => 'BRL',
        ];
        return $by_iso[$location_iso] ?? 'USD';
    }
}

if (!function_exists('tj360_detect_employment_type')) {
    function tj360_detect_employment_type(string $title, string $description, string $job_type_meta): string {
        $haystack = strtolower("$title $description $job_type_meta");
        if (strpos($haystack, 'intern') !== false) return 'INTERN';
        if (strpos($haystack, 'part-time') !== false || strpos($haystack, 'part time') !== false) return 'PART_TIME';
        if (strpos($haystack, 'contract') !== false || strpos($haystack, 'freelance') !== false
            || strpos($haystack, 'contractor') !== false) return 'CONTRACTOR';
        if (strpos($haystack, 'temporary') !== false || strpos($haystack, 'temp') !== false) return 'TEMPORARY';
        if (strpos($haystack, 'volunteer') !== false) return 'VOLUNTEER';
        return 'FULL_TIME';
    }
}
