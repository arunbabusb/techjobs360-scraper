<?php
/**
 * TJ360 Job Intelligence Pro — Region Engine
 *
 * Multi-level location detection: city lookup → country name → source domain
 * → description signals. Returns display values for meta PLUS the canonical
 * job_listing_region slug/name so the job files into the same location tree
 * the scraper maintains.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Region_Engine {
    private $cities;
    private $regions;

    /** Country display name (must match cities.php values) => match keywords. */
    private $country_keywords = array(
        'India'          => array('india'),
        'USA'            => array('usa', 'united states', 'u.s.a', 'u.s.', 'america'),
        'UK'             => array('uk', 'united kingdom', 'england', 'scotland', 'wales', 'great britain'),
        'Canada'         => array('canada'),
        'Australia'      => array('australia'),
        'New Zealand'    => array('new zealand'),
        'Germany'        => array('germany', 'deutschland'),
        'France'         => array('france'),
        'Netherlands'    => array('netherlands', 'holland'),
        'Spain'          => array('spain'),
        'Italy'          => array('italy'),
        'Ireland'        => array('ireland'),
        'Poland'         => array('poland'),
        'Portugal'       => array('portugal'),
        'Sweden'         => array('sweden'),
        'Switzerland'    => array('switzerland'),
        'UAE'            => array('uae', 'united arab emirates'),
        'Saudi Arabia'   => array('saudi arabia', 'ksa'),
        'Qatar'          => array('qatar'),
        'Singapore'      => array('singapore'),
        'Japan'          => array('japan'),
        'South Korea'    => array('south korea'),
        'China'          => array('china'),
        'Hong Kong'      => array('hong kong'),
        'Malaysia'       => array('malaysia'),
        'Indonesia'      => array('indonesia'),
        'Philippines'    => array('philippines'),
        'Thailand'       => array('thailand'),
        'Vietnam'        => array('vietnam'),
        'Pakistan'       => array('pakistan'),
        'Bangladesh'     => array('bangladesh'),
        'Sri Lanka'      => array('sri lanka'),
        'Mexico'         => array('mexico'),
        'Brazil'         => array('brazil', 'brasil'),
        'Argentina'      => array('argentina'),
        'Colombia'       => array('colombia'),
        'South Africa'   => array('south africa'),
        'Nigeria'        => array('nigeria'),
        'Kenya'          => array('kenya'),
        'Egypt'          => array('egypt'),
        'Morocco'        => array('morocco'),
        'Israel'         => array('israel'),
    );

    /** Country display name => continent display name (for non-city matches). */
    private $country_continents = array(
        'India' => 'Asia', 'USA' => 'North America', 'UK' => 'Europe',
        'Canada' => 'North America', 'Australia' => 'Oceania', 'New Zealand' => 'Oceania',
        'Germany' => 'Europe', 'France' => 'Europe', 'Netherlands' => 'Europe',
        'Spain' => 'Europe', 'Italy' => 'Europe', 'Ireland' => 'Europe',
        'Poland' => 'Europe', 'Portugal' => 'Europe', 'Sweden' => 'Europe',
        'Switzerland' => 'Europe', 'UAE' => 'Asia', 'Saudi Arabia' => 'Asia',
        'Qatar' => 'Asia', 'Singapore' => 'Asia', 'Japan' => 'Asia',
        'South Korea' => 'Asia', 'China' => 'Asia', 'Hong Kong' => 'Asia',
        'Malaysia' => 'Asia', 'Indonesia' => 'Asia', 'Philippines' => 'Asia',
        'Thailand' => 'Asia', 'Vietnam' => 'Asia', 'Pakistan' => 'Asia',
        'Bangladesh' => 'Asia', 'Sri Lanka' => 'Asia', 'Israel' => 'Asia',
        'Mexico' => 'North America', 'Brazil' => 'South America',
        'Argentina' => 'South America', 'Colombia' => 'South America',
        'South Africa' => 'Africa', 'Nigeria' => 'Africa', 'Kenya' => 'Africa',
        'Egypt' => 'Africa', 'Morocco' => 'Africa',
    );

    /** Display-name normalization for well-known city aliases. */
    private $city_display = array(
        'bangalore' => 'Bengaluru', 'bombay' => 'Mumbai', 'madras' => 'Chennai',
        'calcutta' => 'Kolkata', 'sf' => 'San Francisco', 'nyc' => 'New York',
        'la' => 'Los Angeles', 'dc' => 'Washington DC', 'hk' => 'Hong Kong',
        'kl' => 'Kuala Lumpur', 'cdmx' => 'Mexico City', 'hcmc' => 'Ho Chi Minh City',
        'saigon' => 'Ho Chi Minh City',
    );

    public function __construct() {
        $this->cities  = require TJ360_JIP_PATH . 'data/cities.php';
        $this->regions = require TJ360_JIP_PATH . 'data/regions.php';
    }

    /**
     * @return array{country:string, city:string, state:string, continent:string,
     *               is_remote:bool, region_slug:?string, region_name:?string,
     *               confidence:int, method:string}
     */
    public function detect($location, $title = '', $description = '', $source_url = '') {
        $result = array(
            'country' => '', 'city' => '', 'state' => '', 'continent' => '',
            'is_remote' => false, 'region_slug' => null, 'region_name' => null,
            'confidence' => 0, 'method' => 'none',
        );

        $location_lower = strtolower(trim((string) $location));

        // Remote signal in the location field itself
        if ($location_lower !== '' && preg_match('/\b(remote|worldwide|anywhere|work from home|wfh)\b/', $location_lower)) {
            $result['is_remote'] = true;
        }

        // METHOD 1: City lookup — most specific, exact token match against the
        // comma/pipe/slash-separated parts of the location string.
        if ($location_lower !== '') {
            $tokens = preg_split('/[,|\/\-–(){}\n]+/', $location_lower);
            $tokens = array_filter(array_map('trim', (array) $tokens));
            $tokens[] = $location_lower;

            foreach ($tokens as $token) {
                if (isset($this->cities[$token])) {
                    $city_data = $this->cities[$token];
                    $result['city']      = $this->city_display[$token] ?? ucwords($token);
                    $result['country']   = $city_data['country'];
                    $result['state']     = $city_data['state'];
                    $result['continent'] = $city_data['continent'];
                    $result['confidence'] = 95;
                    $result['method']    = 'city_lookup';
                    break;
                }
            }
        }

        // METHOD 2: Country name in the location string
        if ($result['country'] === '' && $location_lower !== '') {
            $country = $this->match_country($location_lower);
            if ($country) {
                $result['country']   = $country;
                $result['continent'] = $this->country_continents[$country] ?? '';
                $result['confidence'] = 90;
                $result['method']    = 'country_in_location';
            }
        }

        // METHOD 3: Source domain heuristics
        if ($result['country'] === '' && $source_url !== '') {
            $host = strtolower((string) wp_parse_url($source_url, PHP_URL_HOST));
            $tld_map = array(
                '.co.uk' => 'UK', '.uk' => 'UK', '.com.au' => 'Australia', '.au' => 'Australia',
                '.co.in' => 'India', '.in' => 'India', '.ca' => 'Canada', '.de' => 'Germany',
                '.fr' => 'France', '.nl' => 'Netherlands', '.sg' => 'Singapore', '.ae' => 'UAE',
                '.co.za' => 'South Africa', '.ie' => 'Ireland', '.nz' => 'New Zealand',
            );
            foreach ($tld_map as $suffix => $country) {
                if ($host !== '' && substr($host, -strlen($suffix)) === $suffix) {
                    $result['country']   = $country;
                    $result['continent'] = $this->country_continents[$country] ?? '';
                    $result['confidence'] = 80;
                    $result['method']    = 'source_domain';
                    break;
                }
            }
        }

        // METHOD 4: Description signals (currency, work-authorization phrases)
        if ($result['country'] === '' && $description !== '') {
            $desc_lower = strtolower(wp_strip_all_tags($description));
            if (strpos($desc_lower, '₹') !== false || preg_match('/\b(lpa|lakhs?|crore)\b/', $desc_lower)) {
                $result['country'] = 'India';
                $result['confidence'] = 70;
                $result['method'] = 'currency_signal';
            } elseif (preg_match('/\b(right to work in the uk|uk[- ]based|sc cleared)\b/', $desc_lower)) {
                $result['country'] = 'UK';
                $result['confidence'] = 80;
                $result['method'] = 'nlp_description';
            } elseif (preg_match('/\b(us[- ]based|authorized to work in the (us|united states)|green card)\b/', $desc_lower)) {
                $result['country'] = 'USA';
                $result['confidence'] = 80;
                $result['method'] = 'nlp_description';
            }
            if ($result['country'] !== '') {
                $result['continent'] = $this->country_continents[$result['country']] ?? '';
            }
        }

        // Map country → canonical job_listing_region slug/name
        if ($result['country'] !== '') {
            if (isset($this->regions['countries'][$result['country']])) {
                $r = $this->regions['countries'][$result['country']];
                $result['region_slug'] = $r['slug'];
                $result['region_name'] = $r['name'];
            } else {
                // Same fallback the scraper uses for unlisted countries.
                $result['region_slug'] = sanitize_title($result['country']);
                $result['region_name'] = $result['country'];
            }
        } elseif ($result['is_remote']) {
            $result['region_slug'] = $this->regions['remote']['slug'];
            $result['region_name'] = $this->regions['remote']['name'];
        }

        return $result;
    }

    private function match_country($location_lower) {
        foreach ($this->country_keywords as $country => $keywords) {
            foreach ($keywords as $kw) {
                if (preg_match('/(?<![a-z])' . preg_quote($kw, '/') . '(?![a-z])/', $location_lower)) {
                    return $country;
                }
            }
        }
        return null;
    }
}
