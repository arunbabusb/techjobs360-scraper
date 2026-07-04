<?php
/**
 * TJ360 Job Intelligence Pro — Salary Engine
 *
 * Parses raw salary text into annualized numbers plus a display band. Two
 * entry points:
 *   parse()                  — for a dedicated salary field (trusted text)
 *   parse_from_description() — scans a full description, but ONLY inside
 *     windows anchored to a currency signal (₹, $, LPA, "per annum"...), so
 *     "3+ years of experience" or a phone number can never become a salary.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Salary_Engine {
    private $patterns;

    public function __construct() {
        $this->patterns = require TJ360_JIP_PATH . 'data/salary-patterns.php';
    }

    /**
     * @return array{raw:string, min:?float, max:?float, annual_min:?float,
     *               annual_max:?float, currency:?string, period:string,
     *               band:?string, confidence:int}
     */
    public function parse($raw_text, $detected_country = '') {
        $result = array(
            'raw' => (string) $raw_text, 'min' => null, 'max' => null,
            'annual_min' => null, 'annual_max' => null,
            'currency' => null, 'period' => '', 'band' => null, 'confidence' => 0,
        );

        $text = strtolower(trim((string) $raw_text));
        if ($text === '') return $result;

        $currency_explicit = $this->detect_currency($text);
        $result['currency'] = $currency_explicit;

        if ($result['currency'] === null && $detected_country !== '' &&
            isset($this->patterns['country_default_currency'][$detected_country])) {
            $result['currency'] = $this->patterns['country_default_currency'][$detected_country];
        }
        if ($result['currency'] === null) return $result; // no currency, no salary

        $result['period'] = $this->detect_period($text);

        // Extract up to two numbers with their k/lakh/cr multipliers so
        // "₹8L - 1.2Cr", "10-20 LPA" and "$90k-120k" all parse.
        $clean = str_replace(',', '', $text);
        $vals = array();
        $mults = array();
        $mult_map = array(
            'lpa' => 100000, 'lakh' => 100000, 'lakhs' => 100000,
            'lac' => 100000, 'lacs' => 100000, 'l' => 100000,
            'cr' => 10000000, 'crore' => 10000000, 'crores' => 10000000,
            'k' => 1000, 'm' => 1000000,
        );
        // Trailing (?![a-z]) keeps "12 months" from reading as 12M.
        if (preg_match_all('/(\d+(?:\.\d+)?)\s*(lpa|lakhs?|lacs?|crores?|cr|k|m)?(?![a-z])/i', $clean, $m, PREG_SET_ORDER)) {
            foreach ($m as $match) {
                $val = (float) $match[1];
                if ($val <= 0) continue;
                $suffix = strtolower($match[2] ?? '');
                $mults[] = ($suffix !== '' && isset($mult_map[$suffix])) ? $mult_map[$suffix] : 1;
                if (in_array($suffix, array('lpa', 'lakh', 'lakhs', 'lac', 'lacs'), true)) {
                    $result['period'] = 'year';
                }
                $vals[] = $val;
                if (count($vals) >= 2) break;
            }
        }
        if (empty($vals)) return $result;

        // In a range like "12-15 lakhs" or "120-150k" the multiplier is
        // written once but applies to both bounds.
        if (count($vals) === 2 && $mults[0] === 1 && $mults[1] > 1) {
            $mults[0] = $mults[1];
        }
        $nums = array($vals[0] * $mults[0]);
        if (isset($vals[1])) $nums[] = $vals[1] * $mults[1];

        $min = min($nums);
        $max = max($nums);

        // Bare INR numbers like "10-20" almost always mean lakhs per year.
        if ($result['currency'] === 'INR' && $max < 100) {
            $min *= 100000;
            $max *= 100000;
            $result['period'] = 'year';
        }
        // Bare "100 - 150" in USD/GBP/EUR context usually means thousands/yr.
        if (in_array($result['currency'], array('USD', 'GBP', 'EUR', 'CAD', 'AUD'), true)
            && $max >= 30 && $max < 1000 && $result['period'] !== 'hour' && $result['period'] !== 'day') {
            $min *= 1000;
            $max *= 1000;
            $result['period'] = 'year';
        }
        if ($result['period'] === '' && $max >= 20000) {
            $result['period'] = 'year';
        }
        if ($result['period'] === '') {
            // AED and similar Gulf salaries are conventionally monthly.
            $result['period'] = ($result['currency'] === 'AED') ? 'month' : 'year';
        }

        $result['min'] = $min;
        $result['max'] = $max;
        $result['confidence'] = $currency_explicit ? 85 : 60;

        // Annualize
        $factor = 1;
        if ($result['period'] === 'month')     $factor = 12;
        elseif ($result['period'] === 'week')  $factor = 52;
        elseif ($result['period'] === 'day')   $factor = 250;
        elseif ($result['period'] === 'hour')  $factor = 2000;
        $result['annual_min'] = $min * $factor;
        $result['annual_max'] = $max * $factor;

        // Sanity floor/ceiling: annualized values outside plausible pay ranges
        // are parse errors — better no salary than a wrong smart-filter value.
        $config = $this->patterns['currencies'][$result['currency']];
        $plausible_max = 20 * end($config['bands'])[0]; // 20x the top band start
        if ($result['annual_min'] < 100 || $result['annual_max'] > max($plausible_max, 100000000)) {
            return array_merge($result, array(
                'min' => null, 'max' => null, 'annual_min' => null,
                'annual_max' => null, 'band' => null, 'confidence' => 0,
            ));
        }

        foreach ($config['bands'] as $band_name => $range) {
            if ($result['annual_min'] >= $range[0] && $result['annual_min'] < $range[1]) {
                $result['band'] = $band_name;
                break;
            }
        }

        return $result;
    }

    /**
     * Scan a full job description, extracting salary only from short windows
     * around a currency anchor. Returns the highest-confidence parse.
     */
    public function parse_from_description($description, $detected_country = '') {
        $empty = array(
            'raw' => '', 'min' => null, 'max' => null,
            'annual_min' => null, 'annual_max' => null,
            'currency' => null, 'period' => '', 'band' => null, 'confidence' => 0,
        );

        $text = strtolower(wp_strip_all_tags((string) $description));
        if ($text === '') return $empty;

        // Currency anchors that justify reading numbers around them.
        $anchor = '/(?:₹|\$|£|€|(?<![a-z])(?:inr|usd|gbp|eur|aed|cad|aud|sgd|lpa|lakhs?|salary|ctc|compensation|pay range|per annum|p\.a\.)(?![a-z]))/u';
        if (!preg_match_all($anchor, $text, $m, PREG_OFFSET_CAPTURE)) {
            return $empty;
        }

        $best = $empty;
        $seen = 0;
        foreach ($m[0] as $hit) {
            if (++$seen > 8) break; // enough anchors; avoid pathological docs
            $offset = max(0, $hit[1] - 30);
            $window = substr($text, $offset, 110);
            // The window must actually contain a digit to be worth parsing.
            if (!preg_match('/\d/', $window)) continue;
            $parsed = $this->parse($window, $detected_country);
            if ($parsed['annual_min'] !== null && $parsed['confidence'] > $best['confidence']) {
                $best = $parsed;
            }
        }
        // Description-derived salaries are inherently less certain.
        if ($best['confidence'] > 0) {
            $best['confidence'] = min($best['confidence'], 70);
        }
        return $best;
    }

    private function detect_currency($text) {
        foreach ($this->patterns['currencies'] as $currency_code => $config) {
            foreach ($config['symbols'] as $symbol) {
                if (preg_match('/^[a-z.]+$/i', $symbol)) {
                    if (preg_match('/(?<![a-z])' . preg_quote($symbol, '/') . '(?![a-z])/i', $text)) {
                        return $currency_code;
                    }
                } elseif (strpos($text, $symbol) !== false) {
                    return $currency_code;
                }
            }
        }
        // LPA implies INR even without ₹/Rs
        if (preg_match('/(?<![a-z])(lpa|lakhs?|lacs?)(?![a-z])/i', $text)) {
            return 'INR';
        }
        return null;
    }

    private function detect_period($text) {
        foreach ($this->patterns['period_patterns'] as $period => $keywords) {
            foreach ($keywords as $kw) {
                // Boundary-match short alphabetic tokens ('pa', 'pm') so they
                // can't fire inside words like "package" or "development".
                if (preg_match('/^[a-z.]+$/', $kw)) {
                    if (preg_match('/(?<![a-z])' . preg_quote($kw, '/') . '(?![a-z])/', $text)) {
                        return $period;
                    }
                } elseif (strpos($text, $kw) !== false) {
                    return $period;
                }
            }
        }
        return '';
    }
}
