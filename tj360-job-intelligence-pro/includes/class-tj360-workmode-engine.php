<?php
/**
 * TJ360 Job Intelligence Pro — Work Mode Engine
 *
 * Returns the smart-filter vocabulary: remote | hybrid | onsite.
 * Location and title are trusted; the description only counts for strong
 * phrases ("fully remote", "remote-first"), because "remote" appears in
 * countless descriptions that then say "this is not a remote role".
 */

if (!defined('ABSPATH')) exit;

class TJ360_Workmode_Engine {

    public function detect($location, $title = '', $description = '') {
        $strong = strtolower(trim((string) $location . ' ' . (string) $title));
        $desc   = substr(strtolower(wp_strip_all_tags((string) $description)), 0, 4000);

        // Explicit negations veto weaker remote signals from the description.
        $negated = (bool) preg_match('/\b(not?\s+(a\s+)?remote|on[- ]?site only|office[- ]based|no remote work|this is not a remote)\b/', $desc);

        if (preg_match('/\bhybrid\b/', $strong)) return 'hybrid';
        if (preg_match('/\b(remote|work from home|wfh|anywhere|telecommute)\b/', $strong)) return 'remote';

        if (preg_match('/\bhybrid\b/', $desc) && !preg_match('/\bnot?\s+hybrid\b/', $desc)) return 'hybrid';
        if (!$negated && preg_match('/\b(fully remote|100%\s*remote|remote[- ]first|remote position|remote role|remote job|work from anywhere|work from home)\b/', $desc)) {
            return 'remote';
        }

        return 'onsite';
    }
}
