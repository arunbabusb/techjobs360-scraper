<?php
/**
 * TJ360 Job Intelligence Pro — Deduplication Engine
 *
 * Fingerprint = normalized title|company|location. Titles are additionally
 * canonicalized ("Sr." → "senior", "SWE" → "software engineer") so the most
 * common cross-source near-duplicates hash identically.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Deduplication_Engine {

    public function generate_fingerprint($title, $company, $location) {
        $t = $this->normalize_title($title);
        $c = $this->clean($company);
        // Location trimmed to its first comma segment: "Bengaluru, Karnataka,
        // India" and "Bengaluru, India" hash the same, and "Remote - US" vs
        // "Remote (US)" also match once punctuation is cleaned.
        $l = $this->clean(strtok((string) $location, ','));

        return md5($t . '|' . $c . '|' . $l);
    }

    private function clean($str) {
        $str = strtolower(trim((string) $str));
        $str = preg_replace('/[^a-z0-9\s]/', ' ', $str);
        return trim(preg_replace('/\s+/', ' ', $str));
    }

    private function normalize_title($title) {
        $t = $this->clean($title);
        $subs = array(
            '/(?<![a-z])sr(?![a-z])/'   => 'senior',
            '/(?<![a-z])jr(?![a-z])/'   => 'junior',
            '/(?<![a-z])swe(?![a-z])/'  => 'software engineer',
            '/(?<![a-z])sde(?![a-z])/'  => 'software engineer',
            '/(?<![a-z])dev(?![a-z])/'  => 'developer',
            '/(?<![a-z])engr(?![a-z])/' => 'engineer',
        );
        $t = preg_replace(array_keys($subs), array_values($subs), $t);
        return trim(preg_replace('/\s+/', ' ', $t));
    }

    /**
     * @return int|false Existing post ID carrying the same fingerprint.
     */
    public function exists($fingerprint) {
        global $wpdb;
        $result = $wpdb->get_var($wpdb->prepare(
            "SELECT pm.post_id FROM {$wpdb->postmeta} pm
             INNER JOIN {$wpdb->posts} p ON p.ID = pm.post_id
             WHERE pm.meta_key = '_tj360_fingerprint' AND pm.meta_value = %s
               AND p.post_status IN ('publish', 'pending')
             LIMIT 1",
            $fingerprint
        ));
        return !empty($result) ? (int) $result : false;
    }
}
