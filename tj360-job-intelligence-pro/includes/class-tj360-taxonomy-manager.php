<?php
/**
 * TJ360 Job Intelligence Pro — Taxonomy Manager
 *
 * Registers the Skills taxonomy and the intelligence post-meta, and resolves
 * category / region terms against the taxonomies the site ALREADY uses
 * (job_listing_category, job_listing_region) instead of inventing parallel
 * ones. The region slugs match job_scraper.py's REGION_COUNTRIES exactly so
 * the location filter stays one clean continent > country tree.
 */

if (!defined('ABSPATH')) exit;

class TJ360_Taxonomy_Manager {
    private static $instance = null;

    /** Runtime caches so a sweep batch doesn't re-query the same terms 100x. */
    private $category_cache = array();
    private $region_cache   = array();
    private $regions_map    = null;

    public static function instance() {
        if (self::$instance === null) {
            self::$instance = new self();
        }
        return self::$instance;
    }

    public function init() {
        add_action('init', array($this, 'register_taxonomies'), 0);
        add_action('init', array($this, 'register_post_meta_keys'), 25);
    }

    public function register_taxonomies() {
        register_taxonomy('tj360_skill', array('job_listing'), array(
            'hierarchical'          => false,
            'labels'                => array(
                'name'          => _x('Skills', 'taxonomy general name', 'tj360-jip'),
                'singular_name' => _x('Skill', 'taxonomy singular name', 'tj360-jip'),
                'menu_name'     => __('Skills', 'tj360-jip'),
                'all_items'     => __('All Skills', 'tj360-jip'),
                'edit_item'     => __('Edit Skill', 'tj360-jip'),
                'add_new_item'  => __('Add New Skill', 'tj360-jip'),
            ),
            'show_ui'               => true,
            'show_admin_column'     => true,
            'update_count_callback' => '_update_post_term_count',
            'query_var'             => true,
            'rewrite'               => array('slug' => 'skill'),
            'show_in_rest'          => true,
        ));
    }

    public function register_post_meta_keys() {
        $auth = function() { return current_user_can('edit_posts'); };
        $register = function($key, $type = 'string') use ($auth) {
            if (registered_meta_key_exists('post', $key, 'job_listing')) return;
            register_post_meta('job_listing', $key, array(
                'show_in_rest'  => true,
                'single'        => true,
                'type'          => $type,
                'auth_callback' => $auth,
            ));
        };

        // Smart-filter meta. techjobs360-smart-filters.php registers these too;
        // the guard above makes double-activation harmless either way.
        $register('_tj_work_mode');
        $register('_tj_seniority');
        $register('_tj_salary_min', 'number');
        $register('_tj_salary_max', 'number');
        $register('_tj_salary_currency');

        // Intelligence meta
        $register('_tj360_country');
        $register('_tj360_city');
        $register('_tj360_state');
        $register('_tj360_continent');
        $register('_tj360_salary_band');
        $register('_tj_salary_raw');
        $register('_tj360_seniority_label');
        $register('_tj360_confidence', 'number');
        $register('_tj360_confidence_breakdown');
        $register('_tj360_fingerprint');
        $register('_tj360_processed');
        $register('_tj360_processed_at');
        $register('_tj360_skills');
        $register('_tj360_source');
    }

    public function activate() {
        $this->register_taxonomies();
    }

    // ── Category resolution ──────────────────────────────────────────────

    /**
     * Resolve a category slug to a term ID in job_listing_category.
     *
     * Order: existing term by slug → fallback slug (the site deliberately
     * merged some buckets, e.g. Cloud Engineering files under DevOps & SRE) →
     * create the term when explicitly allowed (used for the guaranteed
     * catch-alls: other-tech, fresher, off-campus).
     *
     * @return int|null
     */
    public function resolve_category($slug, $name, $fallback_slug = null, $may_create = false) {
        $cache_key = $slug . '|' . (string) $fallback_slug;
        if (array_key_exists($cache_key, $this->category_cache)) {
            return $this->category_cache[$cache_key];
        }

        $result = null;
        $term = get_term_by('slug', $slug, 'job_listing_category');
        if ($term) {
            $result = (int) $term->term_id;
        } elseif ($fallback_slug) {
            $fb = get_term_by('slug', $fallback_slug, 'job_listing_category');
            if ($fb) $result = (int) $fb->term_id;
        }

        if ($result === null && ($may_create || apply_filters('tj360_jip_auto_create_categories', false))) {
            $inserted = wp_insert_term($name, 'job_listing_category', array('slug' => $slug));
            if (!is_wp_error($inserted)) {
                $result = (int) $inserted['term_id'];
            } elseif ($inserted->get_error_data('term_exists')) {
                $result = (int) $inserted->get_error_data('term_exists');
            }
        }

        $this->category_cache[$cache_key] = $result;
        return $result;
    }

    // ── Region resolution (job_listing_region) ───────────────────────────

    private function regions_map() {
        if ($this->regions_map === null) {
            $this->regions_map = require TJ360_JIP_PATH . 'data/regions.php';
        }
        return $this->regions_map;
    }

    /**
     * Resolve the detected location to job_listing_region term IDs
     * (continent parent + country child, nested), creating missing terms with
     * the same slugs job_scraper.py would — one shared hierarchy, no dupes.
     *
     * @param array $loc_data ['region_slug', 'region_name', 'continent', ...]
     * @return int[]
     */
    public function resolve_region($loc_data) {
        $slug = $loc_data['region_slug'] ?? null;
        $name = $loc_data['region_name'] ?? '';
        if (!$slug || !taxonomy_exists('job_listing_region')) return array();

        if (array_key_exists($slug, $this->region_cache)) {
            return $this->region_cache[$slug];
        }

        $map = $this->regions_map();
        $ids = array();

        $continent_slug = null;
        if (!empty($loc_data['continent']) && isset($map['continents'][$loc_data['continent']])) {
            $continent_slug = $map['continents'][$loc_data['continent']]['slug'];
        }

        $parent_id = 0;
        if ($continent_slug && $continent_slug !== $slug) {
            $parent_id = $this->ensure_region_term(
                $continent_slug,
                $map['continents'][$loc_data['continent']]['name'],
                0
            );
            if ($parent_id) $ids[] = $parent_id;
        }

        $term_id = $this->ensure_region_term($slug, $name, (int) $parent_id);
        if ($term_id) $ids[] = $term_id;

        $this->region_cache[$slug] = $ids;
        return $ids;
    }

    private function ensure_region_term($slug, $name, $parent_id = 0) {
        $term = get_term_by('slug', $slug, 'job_listing_region');
        if ($term) {
            // Nest an orphaned country under its continent (idempotent).
            if ($parent_id && (int) $term->parent === 0 && (int) $term->term_id !== (int) $parent_id) {
                wp_update_term($term->term_id, 'job_listing_region', array('parent' => $parent_id));
            }
            return (int) $term->term_id;
        }
        $inserted = wp_insert_term($name, 'job_listing_region', array('slug' => $slug, 'parent' => $parent_id));
        if (!is_wp_error($inserted)) {
            return (int) $inserted['term_id'];
        }
        if ($inserted->get_error_data('term_exists')) {
            return (int) $inserted->get_error_data('term_exists');
        }
        return 0;
    }
}
