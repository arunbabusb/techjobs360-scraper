<?php
/**
 * TJ360 Job Intelligence Pro — Employment Type Engine
 *
 * Detects full-time / part-time / contract / internship / freelance /
 * temporary and resolves it to an EXISTING job_listing_type term (WPJM ships
 * these; the scraper already assigns them by ID). Never creates new type
 * terms — an unknown type just stays unassigned rather than polluting the
 * Job Type filter.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Jobtype_Engine {

    /** detection key => [term name candidates to look up], in priority order */
    private $types = array(
        'internship' => array('Internship'),
        'contract'   => array('Contract', 'Contractor'),
        'freelance'  => array('Freelance'),
        'part-time'  => array('Part Time', 'Part-time'),
        'temporary'  => array('Temporary'),
        'full-time'  => array('Full Time', 'Full-time'),
    );

    private $keywords = array(
        'internship' => array('internship', 'intern', 'apprenticeship', 'graduate trainee'),
        'contract'   => array('contract', 'contractor', 'fixed term', 'fixed-term', 'c2c', 'corp to corp', 'w2 contract'),
        'freelance'  => array('freelance', 'freelancer'),
        'part-time'  => array('part time', 'part-time', 'parttime'),
        'temporary'  => array('temporary', 'temp position', 'seasonal'),
        'full-time'  => array('full time', 'full-time', 'fulltime', 'permanent', 'fte'),
    );

    private $term_cache = array();

    /**
     * @return int|null Resolved job_listing_type term ID.
     */
    public function detect($post_id, $title = '', $description = '') {
        // A structured field (from Make/Apify payload meta) wins over text.
        $explicit = strtolower((string) get_post_meta($post_id, '_employment_type', true));
        $text = $explicit !== ''
            ? $explicit
            : strtolower((string) $title) . ' ' . substr(strtolower(wp_strip_all_tags((string) $description)), 0, 3000);

        foreach ($this->keywords as $type_key => $keywords) {
            foreach ($keywords as $kw) {
                if (preg_match('/(?<![a-z0-9])' . preg_quote($kw, '/') . '(?![a-z0-9])/', $text)) {
                    $term_id = $this->resolve_term($type_key);
                    if ($term_id) return $term_id;
                    break; // detected but term missing on site: stop, don't misfile
                }
            }
        }

        // Aggregated tech jobs default to Full Time (same default the scraper uses).
        return $this->resolve_term('full-time');
    }

    private function resolve_term($type_key) {
        if (array_key_exists($type_key, $this->term_cache)) {
            return $this->term_cache[$type_key];
        }
        $result = null;
        if (taxonomy_exists('job_listing_type')) {
            $term = get_term_by('slug', $type_key, 'job_listing_type');
            if (!$term) {
                foreach ($this->types[$type_key] as $name) {
                    $term = get_term_by('name', $name, 'job_listing_type');
                    if ($term) break;
                }
            }
            if ($term) $result = (int) $term->term_id;
        }
        $this->term_cache[$type_key] = $result;
        return $result;
    }
}
