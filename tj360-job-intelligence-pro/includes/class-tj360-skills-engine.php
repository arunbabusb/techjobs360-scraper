<?php
/**
 * TJ360 Job Intelligence Pro — Skills Engine
 * Extracts standardized skills from job text against data/skills.php.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Skills_Engine {
    private $dictionary;

    /** Special-character tech names → safe placeholder tokens for matching. */
    private $normalize_from = array('c++', 'c#', '.net', 'next.js', 'node.js', 'nuxt.js', 'vue.js', 'react.js', 'express.js', 'nest.js', 'asp.net core', 'asp.net', '.net core');
    private $normalize_to   = array('cplusplus', 'csharp', 'dotnet', 'nextjs', 'nodejs', 'nuxtjs', 'vuejs', 'reactjs', 'expressjs', 'nestjs', 'aspnet core', 'aspnet', 'dotnet core');

    public function __construct() {
        $this->dictionary = require TJ360_JIP_PATH . 'data/skills.php';
    }

    /**
     * @param string $text Job title + description.
     * @return string[] Canonical skill display names, highest weight first.
     */
    public function extract($text) {
        $extracted = array();

        // Bound the scan: skills listed past ~8k chars are boilerplate.
        $text = ' ' . substr(strtolower(wp_strip_all_tags((string) $text)), 0, 8000) . ' ';
        $text = str_replace($this->normalize_from, $this->normalize_to, $text);

        foreach ($this->dictionary as $domain => $skills) {
            foreach ($skills as $key => $data) {
                $variations = array_merge(array($key), $data['aliases'] ?? array());

                foreach ($variations as $variation) {
                    $check = str_replace($this->normalize_from, $this->normalize_to, $variation);
                    // (?<![a-z0-9])...(?![a-z0-9]) instead of \b: keeps "java"
                    // out of "javascript" AND anchors names ending in symbols.
                    // +/# stay excluded so "c programming" can't fire inside
                    // c++/c#; '.' is NOT excluded (dotted names like node.js
                    // are pre-normalized), so a sentence-ending period after a
                    // skill doesn't block the match.
                    if (preg_match('/(?<![a-z0-9+#])' . preg_quote($check, '/') . '(?![a-z0-9+#])/i', $text)) {
                        $extracted[$data['display']] = (int) ($data['weight'] ?? 5);
                        break;
                    }
                }
            }
        }

        arsort($extracted);
        return array_slice(array_keys($extracted), 0, 25);
    }
}
