<?php
/**
 * TJ360 Job Intelligence Pro — Main Intelligence Coordinator
 *
 * Every job that enters WordPress — from the GitHub scraper (REST), Apify/
 * Make.com webhooks (REST), WP All Import, or manual posting — is funnelled
 * through process_job() and comes out with:
 *
 *   - job_listing_category terms (primary + secondary, NEVER uncategorized:
 *     falls back to "Other Tech"), plus Fresher / Off-Campus terms
 *   - job_listing_region terms (continent > country, same slugs the scraper
 *     uses, so the location filter tree stays a single hierarchy)
 *   - job_listing_type term (full-time / contract / internship / ...)
 *   - tj360_skill terms + _tj360_skills meta
 *   - smart-filter meta in EXACTLY the vocabulary techjobs360-smart-filters.php
 *     consumes: _tj_work_mode (remote|hybrid|onsite), _tj_seniority
 *     (fresher|junior|mid|senior), _tj_salary_min/_tj_salary_max (annualized
 *     numbers) and _tj_salary_currency
 *   - a dedupe fingerprint + confidence score
 *
 * INGESTION — why three hooks plus a cron sweep:
 *   save_post fires BEFORE the REST controller writes meta (_job_location,
 *   _company_name), so classifying there sees empty inputs for every
 *   scraper/webhook job. rest_after_insert_job_listing fires after meta and
 *   terms are saved, so REST jobs are processed there instead. pmxi_saved_post
 *   covers WP All Import. The 15-minute sweep is the safety net: it processes
 *   anything the hooks missed (or that was saved with incomplete meta), which
 *   is the actual guarantee that no job stays uncategorized.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Intelligence {
    const CRON_HOOK   = 'tj360_jip_sweep';
    const SWEEP_BATCH = 25;
    const LOCK_KEY     = 'tj360_jip_sweep_lock';
    const LOCK_TTL     = 5 * MINUTE_IN_SECONDS;

    private static $instance = null;
    private $is_processing = false;
    private $engines_loaded = false;

    private $category_engine;
    private $region_engine;
    private $salary_engine;
    private $skills_engine;
    private $seniority_engine;
    private $workmode_engine;
    private $jobtype_engine;
    private $dedupe_engine;

    public static function instance() {
        if (self::$instance === null) {
            self::$instance = new self();
        }
        return self::$instance;
    }

    public function init() {
        // Admin edits / WPJM frontend submissions (meta is saved in the same
        // request before priority 99). REST requests are skipped here and
        // handled by rest_after_insert_job_listing below, which fires after
        // the REST controller has persisted meta + terms.
        add_action('save_post_job_listing', array($this, 'on_save_post'), 99, 2);
        add_action('rest_after_insert_job_listing', array($this, 'on_rest_insert'), 20, 2);
        // WP All Import: fires after all meta/images for the record are saved.
        add_action('pmxi_saved_post', array($this, 'on_import_saved'), 20, 1);

        add_action(self::CRON_HOOK, array($this, 'run_sweep'));
        add_filter('cron_schedules', array($this, 'register_cron_interval'));
        if (!wp_next_scheduled(self::CRON_HOOK)) {
            self::schedule_sweep();
        }
    }

    public function register_cron_interval($schedules) {
        if (!isset($schedules['tj360_15min'])) {
            $schedules['tj360_15min'] = array(
                'interval' => 15 * MINUTE_IN_SECONDS,
                'display'  => 'Every 15 minutes (TJ360 Intelligence sweep)',
            );
        }
        return $schedules;
    }

    public static function schedule_sweep() {
        if (!wp_next_scheduled(self::CRON_HOOK)) {
            wp_schedule_event(time() + MINUTE_IN_SECONDS, 'tj360_15min', self::CRON_HOOK);
        }
    }

    public static function unschedule_sweep() {
        wp_clear_scheduled_hook(self::CRON_HOOK);
    }

    // ── Ingestion entry points ───────────────────────────────────────────

    public function on_save_post($post_id, $post) {
        if (defined('REST_REQUEST') && REST_REQUEST) return;
        if (wp_is_post_revision($post_id) || wp_is_post_autosave($post_id)) return;
        $force = !empty($_POST['tj360_force_reprocess']);
        $this->process_job($post_id, $force);
    }

    public function on_rest_insert($post, $request) {
        $this->process_job($post->ID);
    }

    public function on_import_saved($post_id) {
        if (get_post_type($post_id) !== 'job_listing') return;
        $this->process_job($post_id);
    }

    /**
     * Background sweep: process every job the entry-point hooks missed, plus
     * jobs stamped by an older engine version or processed with incomplete
     * meta ("partial"). Re-arms itself in 60s while a backlog remains, so a
     * bulk reprocess drains quickly without ever risking a request timeout.
     *
     * Guarded by a transient lock: on hosts where WP-Cron's own schedule
     * storage is unreliable (frequent "could not be saved" errors), cron can
     * fire this hook more than once concurrently. Without a lock, overlapping
     * runs hammer the same 25-100 posts at once — duplicate term-relationship
     * INSERTs, and (worse) each update_post_meta() call triggers WP Job
     * Manager's cache-flush, which deletes a broad set of transients; dozens
     * of those colliding at once is what caused the DB deadlocks and dropped
     * connections ("MySQL server has gone away") that took the /jobs/ page
     * down. The lock makes overlapping firings a cheap no-op instead.
     */
    public function run_sweep() {
        if (get_transient(self::LOCK_KEY)) return;
        set_transient(self::LOCK_KEY, 1, self::LOCK_TTL);

        try {
            $ids = self::get_pending_ids(self::SWEEP_BATCH);

            // Suspend WP Job Manager's per-meta-write cache flush for the
            // duration of the batch and fire it once at the end instead of
            // once per job — this is what was overloading wp_options.
            $wpjm_cache_cb = array('WP_Job_Manager_Cache_Helper', 'maybe_flush_get_job_listings_cache_on_meta_update');
            $suspend_wpjm_cache = class_exists('WP_Job_Manager_Cache_Helper')
                && method_exists('WP_Job_Manager_Cache_Helper', 'maybe_flush_get_job_listings_cache_on_meta_update');
            if ($suspend_wpjm_cache) {
                remove_action('update_post_meta', $wpjm_cache_cb);
            }

            foreach ($ids as $post_id) {
                // final=true: even if inputs are still incomplete, stamp the job
                // as done so a meta-less import can't be re-swept forever.
                $this->process_job((int) $post_id, false, true);
            }

            if ($suspend_wpjm_cache) {
                add_action('update_post_meta', $wpjm_cache_cb, 10, 4);
                if (method_exists('WP_Job_Manager_Cache_Helper', 'flush_get_job_listings_cache')) {
                    WP_Job_Manager_Cache_Helper::flush_get_job_listings_cache();
                }
            }

            if (count($ids) === self::SWEEP_BATCH) {
                // Backlog remains (e.g. after a bulk reprocess): re-arm in 60s so
                // it keeps draining without waiting for the 15-min tick. The lock
                // above (not this check) is what prevents overlap.
                wp_schedule_single_event(time() + MINUTE_IN_SECONDS, self::CRON_HOOK);
            }
        } finally {
            delete_transient(self::LOCK_KEY);
        }
    }

    /** IDs of publish/pending jobs not yet processed by the current engine. */
    public static function get_pending_ids($limit = 100) {
        global $wpdb;
        return $wpdb->get_col($wpdb->prepare(
            "SELECT p.ID FROM {$wpdb->posts} p
             LEFT JOIN {$wpdb->postmeta} m ON m.post_id = p.ID AND m.meta_key = '_tj360_processed'
             WHERE p.post_type = 'job_listing'
               AND p.post_status IN ('publish', 'pending')
               AND (m.meta_value IS NULL OR m.meta_value != %s)
             ORDER BY p.ID DESC
             LIMIT %d",
            TJ360_JIP_ENGINE_VERSION,
            $limit
        ));
    }

    // ── Engines ──────────────────────────────────────────────────────────

    private function init_engines() {
        if ($this->engines_loaded) return;

        require_once TJ360_JIP_PATH . 'includes/class-tj360-category-engine.php';
        require_once TJ360_JIP_PATH . 'includes/class-tj360-region-engine.php';
        require_once TJ360_JIP_PATH . 'includes/class-tj360-salary-engine.php';
        require_once TJ360_JIP_PATH . 'includes/class-tj360-skills-engine.php';
        require_once TJ360_JIP_PATH . 'includes/class-tj360-seniority-engine.php';
        require_once TJ360_JIP_PATH . 'includes/class-tj360-workmode-engine.php';
        require_once TJ360_JIP_PATH . 'includes/class-tj360-jobtype-engine.php';
        require_once TJ360_JIP_PATH . 'includes/class-tj360-deduplication-engine.php';

        $this->category_engine  = new TJ360_Category_Engine();
        $this->region_engine    = new TJ360_Region_Engine();
        $this->salary_engine    = new TJ360_Salary_Engine();
        $this->skills_engine    = new TJ360_Skills_Engine();
        $this->seniority_engine = new TJ360_Seniority_Engine();
        $this->workmode_engine  = new TJ360_Workmode_Engine();
        $this->jobtype_engine   = new TJ360_Jobtype_Engine();
        $this->dedupe_engine    = new TJ360_Deduplication_Engine();
        $this->engines_loaded   = true;
    }

    // ── The pipeline ─────────────────────────────────────────────────────

    /**
     * @param int  $post_id Job listing ID.
     * @param bool $force   Reprocess even if already stamped with the current engine version.
     * @param bool $final   Stamp as done even when title/company/location are incomplete (sweep mode).
     */
    public function process_job($post_id, $force = false, $final = false) {
        if ($this->is_processing) return;

        $post = get_post($post_id);
        if (!$post || $post->post_type !== 'job_listing') return;
        if (!in_array($post->post_status, array('publish', 'pending'), true)) return;

        $stamp = get_post_meta($post_id, '_tj360_processed', true);
        if ($stamp === TJ360_JIP_ENGINE_VERSION && !$force) return;

        $this->is_processing = true;
        $this->init_engines();
        $tax_mgr = TJ360_Taxonomy_Manager::instance();

        $title       = (string) $post->post_title;
        $description = (string) $post->post_content;
        $company     = (string) get_post_meta($post_id, '_company_name', true);
        $location    = (string) get_post_meta($post_id, '_job_location', true);
        $source_url  = (string) get_post_meta($post_id, '_application', true);

        // Inputs missing usually means an importer that writes meta after the
        // post insert. Stamp "partial" so the sweep retries once with full data.
        $incomplete = ($company === '' && $location === '');

        // 1. Deduplication (first pass only — a job keeps its fingerprint for life)
        if (!get_post_meta($post_id, '_tj360_fingerprint', true) && $title !== '' && $company !== '') {
            $fingerprint = $this->dedupe_engine->generate_fingerprint($title, $company, $location);
            $existing_id = $this->dedupe_engine->exists($fingerprint);

            if ($existing_id && $existing_id !== (int) $post_id && get_post_status($existing_id) === 'publish') {
                update_post_meta($post_id, '_tj360_duplicate_of', $existing_id);
                update_post_meta($post_id, '_tj360_processed', TJ360_JIP_ENGINE_VERSION);
                if ($post->post_status === 'publish' && apply_filters('tj360_jip_unpublish_duplicates', true)) {
                    wp_update_post(array('ID' => $post_id, 'post_status' => 'pending'));
                }
                $this->is_processing = false;
                return;
            }
            update_post_meta($post_id, '_tj360_fingerprint', $fingerprint);
        }

        // 2. Skills
        $skills = $this->skills_engine->extract($title . ' ' . $description);
        if (!empty($skills)) {
            wp_set_object_terms($post_id, $skills, 'tj360_skill', false);
            update_post_meta($post_id, '_tj360_skills', wp_json_encode($skills));
        }

        // 3. Seniority (needed before categories: feeds Fresher/Off-Campus terms)
        $seniority = $this->seniority_engine->detect($title, $description);
        if ($force || get_post_meta($post_id, '_tj_seniority', true) === '') {
            update_post_meta($post_id, '_tj_seniority', $seniority['key']);
        }
        update_post_meta($post_id, '_tj360_seniority_label', $seniority['label']);

        // 4. Category classification — never leaves a job uncategorized
        $cat_data = $this->category_engine->classify($title, $description, $skills);
        $term_ids = array();

        if ($cat_data['primary']) {
            $tid = $tax_mgr->resolve_category($cat_data['primary']['slug'], $cat_data['primary']['name'], $cat_data['primary']['fallback']);
            if ($tid) $term_ids[] = $tid;
            foreach ($cat_data['secondary'] as $sec) {
                $tid = $tax_mgr->resolve_category($sec['slug'], $sec['name'], $sec['fallback']);
                if ($tid) $term_ids[] = $tid;
            }
        }
        // Fresher / Off-Campus experience-level terms (same slugs the site's
        // homepage chips deep-link to: /?job_listing_category=fresher).
        if ($seniority['is_off_campus']) {
            $tid = $tax_mgr->resolve_category('off-campus', 'Off-Campus Drive', null, true);
            if ($tid) $term_ids[] = $tid;
        }
        if ($seniority['key'] === 'fresher') {
            $tid = $tax_mgr->resolve_category('fresher', 'Fresher & Entry-Level', null, true);
            if ($tid) $term_ids[] = $tid;
        }

        $existing_cats = wp_get_object_terms($post_id, 'job_listing_category', array('fields' => 'ids'));
        $has_existing  = !is_wp_error($existing_cats) && !empty($existing_cats);

        if (!empty($term_ids)) {
            // Merge with whatever the scraper / an admin already assigned —
            // enrich, never strip a human-curated term.
            $merged = $has_existing ? array_values(array_unique(array_merge($existing_cats, $term_ids))) : array_values(array_unique($term_ids));
            wp_set_object_terms($post_id, array_map('intval', $merged), 'job_listing_category', false);
        } elseif (!$has_existing) {
            // Nothing matched and nothing assigned: catch-all, same bucket the
            // scraper uses, so "Uncategorized" can never happen.
            $tid = $tax_mgr->resolve_category('other-tech', 'Other Tech', null, true);
            if ($tid) wp_set_object_terms($post_id, array($tid), 'job_listing_category', false);
        }

        update_post_meta($post_id, '_tj360_confidence', $cat_data['confidence']);
        update_post_meta($post_id, '_tj360_confidence_breakdown', wp_json_encode($cat_data['all_scores']));

        // 5. Location → existing job_listing_region taxonomy (continent > country)
        $loc_data = $this->region_engine->detect($location, $title, $description, $source_url);

        if ($loc_data['country']) {
            update_post_meta($post_id, '_tj360_country', $loc_data['country']);
            update_post_meta($post_id, '_tj360_continent', $loc_data['continent']);
            if ($loc_data['city'])  update_post_meta($post_id, '_tj360_city', $loc_data['city']);
            if ($loc_data['state']) update_post_meta($post_id, '_tj360_state', $loc_data['state']);

            // Tidy a messy multi-line location down to "City, Country"
            if ($loc_data['city'] && (strlen($location) > 60 || strpos($location, "\n") !== false)) {
                update_post_meta($post_id, '_job_location', $loc_data['city'] . ', ' . $loc_data['country']);
            }
        }

        $existing_regions = wp_get_object_terms($post_id, 'job_listing_region', array('fields' => 'ids'));
        if ((is_wp_error($existing_regions) || empty($existing_regions)) && $loc_data['region_slug']) {
            $region_ids = $tax_mgr->resolve_region($loc_data);
            if (!empty($region_ids)) {
                wp_set_object_terms($post_id, $region_ids, 'job_listing_region', false);
            }
        }

        // 6. Work mode — lowercase remote|hybrid|onsite, the exact vocabulary
        // techjobs360-smart-filters.php matches on. Fill-if-empty so a value
        // the scraper already computed is left alone.
        $workmode = $this->workmode_engine->detect($location, $title, $description);
        if ($loc_data['is_remote']) $workmode = 'remote';
        if ($force || get_post_meta($post_id, '_tj_work_mode', true) === '') {
            update_post_meta($post_id, '_tj_work_mode', $workmode);
        }
        if ($workmode === 'remote' && $loc_data['region_slug'] === null) {
            $region_ids = $tax_mgr->resolve_region(array('region_slug' => 'remote-global', 'region_name' => 'Remote/Global', 'continent' => ''));
            if (!empty($region_ids)) {
                wp_set_object_terms($post_id, $region_ids, 'job_listing_region', true);
            }
        }

        // 7. Employment type — only when the job has none (the scraper sets these)
        $existing_types = wp_get_object_terms($post_id, 'job_listing_type', array('fields' => 'ids'));
        if (is_wp_error($existing_types) || empty($existing_types)) {
            $type_id = $this->jobtype_engine->detect($post_id, $title, $description);
            if ($type_id) {
                wp_set_object_terms($post_id, array($type_id), 'job_listing_type', false);
            }
        }

        // 8. Salary — parse only text with real currency context (an explicit
        // raw field from Make/Apify, WPJM's _job_salary, else the description
        // scanned in currency-anchored windows so "3+ years experience" can
        // never become a salary).
        if ($force || get_post_meta($post_id, '_tj_salary_min', true) === '') {
            $raw_salary = get_post_meta($post_id, '_tj_salary_raw', true);
            if ($raw_salary === '') $raw_salary = get_post_meta($post_id, '_job_salary', true);

            $salary_data = $raw_salary !== ''
                ? $this->salary_engine->parse($raw_salary, $loc_data['country'])
                : $this->salary_engine->parse_from_description($description, $loc_data['country']);

            if ($salary_data['annual_min'] !== null) {
                update_post_meta($post_id, '_tj_salary_min', $salary_data['annual_min']);
                update_post_meta($post_id, '_tj_salary_max', $salary_data['annual_max']);
                update_post_meta($post_id, '_tj_salary_currency', $salary_data['currency']);
                if ($salary_data['band']) {
                    update_post_meta($post_id, '_tj360_salary_band', $salary_data['band']);
                }
            }
        }

        // 9. Stamp. "partial" makes the sweep retry once after importers finish
        // writing meta; the sweep passes $final so nothing loops forever.
        $stamp_value = ($incomplete && !$final) ? TJ360_JIP_ENGINE_VERSION . '-partial' : TJ360_JIP_ENGINE_VERSION;
        update_post_meta($post_id, '_tj360_processed', $stamp_value);
        update_post_meta($post_id, '_tj360_processed_at', current_time('mysql'));

        do_action('tj360_jip_job_processed', $post_id, $cat_data, $loc_data);

        $this->is_processing = false;
    }
}
