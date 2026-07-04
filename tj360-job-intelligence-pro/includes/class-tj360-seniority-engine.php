<?php
/**
 * TJ360 Job Intelligence Pro — Seniority Engine
 *
 * Returns the smart-filter vocabulary techjobs360-smart-filters.php matches
 * on — fresher | junior | mid | senior — plus a display label and an
 * off-campus flag (feeds the site's Fresher / Off-Campus category chips).
 * Precedence mirrors job_scraper.py: fresher signals win over junior.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Seniority_Engine {

    private $labels = array(
        'fresher' => 'Fresher / Entry-level',
        'junior'  => 'Junior (1-3 yrs)',
        'mid'     => 'Mid (3-6 yrs)',
        'senior'  => 'Senior (6+ yrs)',
    );

    private $fresher_keywords = array(
        'intern', 'internship', 'trainee', 'fresher', 'freshers', 'fresh graduate',
        'recent graduate', 'entry level', 'entry-level', 'graduate trainee',
        'graduate engineer trainee', 'no experience required', 'no experience needed',
        'campus drive', 'campus hiring', 'campus recruitment', 'campus placement',
        'off campus', 'off-campus', 'offcampus',
    );

    private $off_campus_keywords = array(
        'off campus', 'off-campus', 'offcampus', 'campus drive', 'campus hiring',
        'campus recruitment', 'campus placement', 'pool campus',
    );

    private $junior_keywords = array('junior', 'jr', 'associate', 'graduate');

    private $senior_keywords = array(
        'senior', 'sr', 'staff', 'principal', 'lead', 'architect', 'head of',
        'director', 'vp', 'vice president', 'chief', 'cto', 'expert',
    );

    /**
     * @return array{key:string, label:string, is_off_campus:bool}
     */
    public function detect($title, $description = '') {
        $title_lower = strtolower((string) $title);
        $text_lower  = $title_lower . ' ' . substr(strtolower(wp_strip_all_tags((string) $description)), 0, 4000);

        $is_off_campus = $this->any_match($this->off_campus_keywords, $text_lower);

        // Title is the strongest signal; check in precedence order.
        if ($is_off_campus || $this->any_match($this->fresher_keywords, $title_lower)) {
            return $this->result('fresher', $is_off_campus);
        }
        if ($this->any_match($this->senior_keywords, $title_lower)) {
            return $this->result('senior', $is_off_campus);
        }
        if ($this->any_match($this->junior_keywords, $title_lower)) {
            return $this->result('junior', $is_off_campus);
        }

        // Fresher signals in the body (e.g. "freshers welcome") still count.
        if ($this->any_match($this->fresher_keywords, $text_lower)) {
            return $this->result('fresher', $is_off_campus);
        }

        // Years-of-experience: use the range minimum ("3-5 years" → 3).
        if (preg_match('/(\d{1,2})\s*(?:-|to|–)?\s*\d{0,2}\+?\s*(?:\+\s*)?years?/i', $text_lower, $m)) {
            $yoe = (int) $m[1];
            if ($yoe <= 1) return $this->result('fresher', $is_off_campus);
            if ($yoe <= 3) return $this->result('junior', $is_off_campus);
            if ($yoe <= 6) return $this->result('mid', $is_off_campus);
            return $this->result('senior', $is_off_campus);
        }

        // Unprefixed titles ("Software Engineer") default to mid.
        return $this->result('mid', $is_off_campus);
    }

    private function any_match($keywords, $text) {
        foreach ($keywords as $kw) {
            if (preg_match('/(?<![a-z0-9])' . preg_quote($kw, '/') . '(?![a-z0-9])/', $text)) {
                return true;
            }
        }
        return false;
    }

    private function result($key, $is_off_campus) {
        return array(
            'key'           => $key,
            'label'         => $this->labels[$key],
            'is_off_campus' => $is_off_campus,
        );
    }
}
