<?php
/**
 * TJ360 Job Intelligence Pro — Category Engine
 *
 * Weighted keyword scoring. Title hits count double, ties break toward the
 * more specific category (rule order = priority, catch-all last), and every
 * rule can carry a `fallback` slug so categories the site deliberately merged
 * (e.g. Cloud Engineering → DevOps & SRE) still resolve to a real term.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Category_Engine {
    private $rules;

    public function __construct() {
        $this->rules = require TJ360_JIP_PATH . 'data/category-rules.php';
    }

    /**
     * @param string $title
     * @param string $description
     * @param array  $skills Extracted skill display names (adds small boosts).
     * @return array{primary:?array, secondary:array, confidence:int, all_scores:array}
     */
    public function classify($title, $description = '', $skills = array()) {
        $title_lower = ' ' . strtolower((string) $title) . ' ';
        // Cap the body: keyword stuffing at the bottom of long descriptions
        // (SEO footers, "related searches") is noise, and this bounds regex cost.
        $desc_lower = ' ' . substr(strtolower(wp_strip_all_tags((string) $description)), 0, 6000) . ' ';

        $scores = array();
        $priorities = array_flip(array_keys($this->rules)); // rule order = specificity

        foreach ($this->rules as $cat_key => $cat_data) {
            $score = 0;
            foreach ($cat_data['keywords'] as $kw) {
                $pattern = self::boundary_pattern($kw['pattern']);
                if (preg_match($pattern, $title_lower)) {
                    $score += $kw['weight'] * 2;
                } elseif (preg_match($pattern, $desc_lower)) {
                    $score += $kw['weight'];
                }
            }
            $scores[$cat_key] = $score;
        }

        // Rank: score desc, then rule order asc (specific beats catch-all on ties)
        uksort($scores, function($a, $b) use ($scores, $priorities) {
            if ($scores[$a] !== $scores[$b]) {
                return $scores[$b] <=> $scores[$a];
            }
            return $priorities[$a] <=> $priorities[$b];
        });

        $primary = null;
        $secondary = array();
        $top_score = 0;

        foreach ($scores as $cat_key => $score) {
            if ($score < ($this->rules[$cat_key]['min_score'] ?? 5)) continue;

            $entry = array(
                'slug'     => $this->rules[$cat_key]['slug'],
                'name'     => $this->rules[$cat_key]['name'],
                'fallback' => $this->rules[$cat_key]['fallback'] ?? null,
                'score'    => $score,
            );

            if ($primary === null) {
                $primary = $entry;
                $top_score = $score;
            } elseif ($score >= $top_score * 0.5 && count($secondary) < 2) {
                // The generic Software Engineering bucket adds no signal as a
                // secondary when a specific primary already won.
                if ($cat_key === 'software-engineering') continue;
                $secondary[] = $entry;
            }
        }

        // Confidence: how decisively the winner beat both the runner-up and a
        // "solid match" baseline. 100 = unambiguous title match; <40 = weak.
        $confidence = 0;
        if ($primary !== null) {
            $runner_up = 0;
            foreach ($scores as $cat_key => $score) {
                if ($this->rules[$cat_key]['slug'] !== $primary['slug']) {
                    $runner_up = max($runner_up, $score);
                    break; // scores already sorted desc
                }
            }
            $strength  = min(1.0, $top_score / 20);                       // 20 = strong title hit
            $margin    = $top_score > 0 ? 1 - min(1.0, $runner_up / $top_score) : 0;
            $confidence = (int) round((0.6 * $strength + 0.4 * max($margin, 0.25)) * 100);
            $confidence = max(10, min(100, $confidence));
        }

        return array(
            'primary'    => $primary,
            'secondary'  => $secondary,
            'confidence' => $confidence,
            'all_scores' => array_filter($scores),
        );
    }

    /**
     * Word-ish boundary that also works for patterns starting/ending with
     * non-word chars ('.net developer', 'c#', 'ci/cd') where \b silently
     * fails to anchor.
     */
    public static function boundary_pattern($keyword) {
        return '/(?<![a-z0-9])' . preg_quote($keyword, '/') . '(?![a-z0-9])/i';
    }
}
