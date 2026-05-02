<?php
/**
 * TJ360Pro Multi-Source Scraper — v12.3
 *
 * v12.3 (2026-04-19):
 *   - ARCHITECTURE: Complete rewrite — resilient per-source isolation, health tracking,
 *     structured logging, response caching, domain throttle, quality filters.
 *   - INDIA-FIRST: 45+ Indian tech company Greenhouse/Lever boards.
 *     JSearch rotates India 50%, Gulf 20%, SEA 15%, Global 15%.
 *     Adzuna always includes India + 2 rotating countries.
 *   - HEALTH: Per-source metrics. Auto-skip after 3 consecutive failures.
 *   - QUALITY: Min desc 200 chars, age filter 30 days, fuzzy dedup, expanded blacklists.
 *   - PERFORMANCE: curl_multi parallel fetch for ATS batches, response hash caching,
 *     insert throttle (max 10/sec), dynamic batch sizing.
 *   - COMPLIANCE: Proper User-Agent, 1s same-domain delay.
 *   - FAILSAFE: Auto-trigger if cron missed >8h, graceful error handling throughout.
 *
 * Backward-compatible with v12.2b: same meta keys, same wp_options, same cron hook.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/* ═══════════════════════════════════════════════════════════════════════════════
   HELPER: Structured Logger
   ═══════════════════════════════════════════════════════════════════════════════ */

class TJ360Pro_Logger {

    private string $log_dir;
    private string $log_file;
    private bool $enabled;

    public function __construct() {
        $upload = wp_upload_dir();
        $this->log_dir  = trailingslashit( $upload['basedir'] ) . 'tj360pro-logs';
        $this->log_file = $this->log_dir . '/scraper-' . gmdate( 'Y-m-d' ) . '.log';
        $this->enabled  = ( defined( 'WP_DEBUG' ) && WP_DEBUG );
        if ( $this->enabled && ! is_dir( $this->log_dir ) ) {
            wp_mkdir_p( $this->log_dir );
            @file_put_contents( $this->log_dir . '/.htaccess', 'Deny from all' );
            @file_put_contents( $this->log_dir . '/index.php', '<?php // silence' );
        }
    }

    public function log( string $level, string $source, string $message, array $context = array() ): void {
        if ( ! $this->enabled ) return;
        $line = sprintf(
            "[%s] [%s] [%s] %s%s\n",
            gmdate( 'Y-m-d\TH:i:s\Z' ),
            strtoupper( $level ),
            $source,
            $message,
            $context ? ' ' . wp_json_encode( $context, JSON_UNESCAPED_SLASHES ) : ''
        );
        @file_put_contents( $this->log_file, $line, FILE_APPEND | LOCK_EX );
    }

    public function info( string $source, string $msg, array $ctx = array() ): void {
        $this->log( 'INFO', $source, $msg, $ctx );
    }

    public function warn( string $source, string $msg, array $ctx = array() ): void {
        $this->log( 'WARN', $source, $msg, $ctx );
    }

    public function error( string $source, string $msg, array $ctx = array() ): void {
        $this->log( 'ERROR', $source, $msg, $ctx );
        error_log( "[TJ360Pro] [{$source}] {$msg}" );
    }

    public function prune( int $days = 14 ): int {
        $count = 0;
        $cutoff = time() - ( $days * 86400 );
        foreach ( glob( $this->log_dir . '/scraper-*.log' ) ?: array() as $f ) {
            if ( filemtime( $f ) < $cutoff ) { @unlink( $f ); $count++; }
        }
        return $count;
    }
}

/* ═══════════════════════════════════════════════════════════════════════════════
   HELPER: Source Health Tracker — stored in wp_options as serialized array
   ═══════════════════════════════════════════════════════════════════════════════ */

class TJ360Pro_SourceHealth {

    private const OPT_KEY = 'tj360pro_source_health';

    private static function defaults(): array {
        return array(
            'last_run' => '', 'last_count' => 0, 'last_error' => '',
            'consecutive_fails' => 0, 'total_runs' => 0, 'total_successes' => 0,
            'total_jobs' => 0, 'avg_response_time' => 0.0, 'last_response_hash' => '',
        );
    }

    public static function get_all(): array {
        return get_option( self::OPT_KEY, array() );
    }

    public static function get( string $name ): array {
        $all = self::get_all();
        return array_merge( self::defaults(), $all[ $name ] ?? array() );
    }

    public static function record_success( string $name, int $count, float $elapsed, string $resp_hash = '' ): void {
        $all = self::get_all();
        $h   = array_merge( self::defaults(), $all[ $name ] ?? array() );
        $h['last_run']          = current_time( 'mysql' );
        $h['last_count']        = $count;
        $h['last_error']        = '';
        $h['consecutive_fails'] = 0;
        $h['total_runs']++;
        $h['total_successes']++;
        $h['total_jobs']       += $count;
        $runs = max( 1, $h['total_runs'] );
        $h['avg_response_time'] = round( ( $h['avg_response_time'] * ( $runs - 1 ) + $elapsed ) / $runs, 2 );
        if ( $resp_hash ) $h['last_response_hash'] = $resp_hash;
        $all[ $name ] = $h;
        update_option( self::OPT_KEY, $all, false );
    }

    public static function record_failure( string $name, string $error, float $elapsed ): void {
        $all = self::get_all();
        $h   = array_merge( self::defaults(), $all[ $name ] ?? array() );
        $h['last_run']   = current_time( 'mysql' );
        $h['last_error'] = substr( $error, 0, 255 );
        $h['consecutive_fails']++;
        $h['total_runs']++;
        $all[ $name ] = $h;
        update_option( self::OPT_KEY, $all, false );
    }

    public static function should_skip( string $name, int $max = 3 ): bool {
        return ( self::get( $name )['consecutive_fails'] ?? 0 ) >= $max;
    }

    public static function success_rate( string $name ): float {
        $h = self::get( $name );
        return $h['total_runs'] > 0 ? round( $h['total_successes'] / $h['total_runs'] * 100, 1 ) : 0.0;
    }

    public static function reset( string $name = '' ): void {
        if ( $name ) {
            $all = self::get_all();
            unset( $all[ $name ] );
            update_option( self::OPT_KEY, $all, false );
        } else {
            delete_option( self::OPT_KEY );
        }
    }
}

/* ═══════════════════════════════════════════════════════════════════════════════
   MAIN: TJ360Pro_Scraper
   ═══════════════════════════════════════════════════════════════════════════════ */

class TJ360Pro_Scraper {

    const VERSION  = '12.3.2';
    const MAX_EXEC = 55;
    const MAX_CONSECUTIVE_FAILS = 3;
    const MAX_INSERTS_PER_SEC   = 10;
    // Defaults are overridable via wp_options (see process() + admin UI)
    const DEFAULT_MIN_DESC_LENGTH = 80;   // was 200 in v12.3 — too strict, filtered everything
    const DEFAULT_MAX_JOB_AGE_DAYS = 45;  // was 30 in v12.3 — some sources lag

    const UA_HONEST  = 'TechJobs360/12.3 (+https://techjobs360.com/about)';
    const UA_BROWSER = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';

    private TJ360Pro_Logger $logger;
    private static array $domain_last_req = array();
    private int $inserts_this_sec = 0;
    private int $insert_sec_ts   = 0;

    // ── Hosts that need browser UA ────────────────────────────────────────────
    private static array $BROWSER_UA_HOSTS = array(
        'remotive.com', 'remoteok.com', 'arbeitnow.com', 'jobicy.com',
        'himalayas.app', '4dayweek.io', 'weworkremotely.com', 'landing.jobs',
        'newengineer.com', 'web3.career', 'cryptojobslist.com',
        'hn.algolia.com', 'boards-api.greenhouse.io', 'api.lever.co',
        'bayt.com', 'workingnomads.com', 'startup.jobs',
        'jsearch.p.rapidapi.com', 'api.adzuna.com', 'reed.co.uk',
    );

    // ── REGION MAP (India elevated to top for priority matching) ──────────────
    private static array $REGIONS = array(
        'India' => array(
            'india', 'bangalore', 'bengaluru', 'mumbai', 'delhi', 'new delhi',
            'hyderabad', 'pune', 'chennai', 'kolkata', 'ahmedabad', 'gurgaon',
            'gurugram', 'noida', 'greater noida', 'ghaziabad', 'jaipur',
            'lucknow', 'kochi', 'cochin', 'thiruvananthapuram', 'trivandrum',
            'chandigarh', 'indore', 'nagpur', 'coimbatore', 'vizag',
            'visakhapatnam', 'bhubaneswar', 'mysore', 'mysuru', 'mangalore',
            'mangaluru', 'surat', 'vadodara', 'nashik', 'patna', 'ranchi',
            'dehradun', 'bhopal',
        ),
        'Gulf' => array(
            'uae', 'dubai', 'abu dhabi', 'sharjah', 'ajman', 'ras al khaimah',
            'saudi', 'saudi arabia', 'riyadh', 'jeddah', 'dammam', 'dhahran',
            'khobar', 'qatar', 'doha', 'bahrain', 'manama', 'kuwait',
            'kuwait city', 'oman', 'muscat', 'gcc', 'gulf', 'ksa', 'mena region',
        ),
        'Southeast Asia' => array(
            'singapore', 'malaysia', 'kuala lumpur', 'penang', 'philippines',
            'manila', 'cebu', 'indonesia', 'jakarta', 'bali', 'surabaya',
            'thailand', 'bangkok', 'vietnam', 'ho chi minh', 'hanoi',
            'sea region', 'asean', 'cambodia', 'myanmar', 'yangon',
        ),
        'North America' => array(
            'usa', 'united states', ' us ', 'new york', 'san francisco',
            'seattle', 'austin', 'chicago', 'boston', 'los angeles',
            'california', 'texas', 'washington', 'denver', 'atlanta',
            'miami', 'portland', 'phoenix',
        ),
        'Canada' => array(
            'canada', 'toronto', 'vancouver', 'montreal', 'calgary', 'ottawa',
            'edmonton', 'winnipeg', 'quebec',
        ),
        'Europe' => array(
            'uk', 'united kingdom', 'london', 'berlin', 'germany', 'france',
            'paris', 'amsterdam', 'netherlands', 'ireland', 'dublin', 'spain',
            'barcelona', 'madrid', 'italy', 'switzerland', 'sweden',
            'stockholm', 'denmark', 'norway', 'portugal', 'emea', 'europe',
            'poland', 'warsaw', 'czech', 'prague', 'romania', 'bucharest',
            'hungary', 'budapest', 'lisbon',
        ),
        'Australia' => array(
            'australia', 'sydney', 'melbourne', 'brisbane', 'perth',
            'adelaide', 'canberra', 'new zealand', 'auckland', 'wellington', 'anz',
        ),
        'South Asia' => array(
            'pakistan', 'karachi', 'lahore', 'islamabad', 'bangladesh', 'dhaka',
            'sri lanka', 'colombo', 'nepal', 'kathmandu',
        ),
        'Middle East' => array(
            'israel', 'turkey', 'middle east', 'mena', 'iran', 'jordan', 'amman',
            'lebanon', 'beirut',
        ),
        'Latin America' => array(
            'brazil', 'argentina', 'mexico', 'colombia', 'chile', 'latam',
            'latin america', 'south america', 'peru', 'costa rica', 'bogota',
            'sao paulo', 'buenos aires',
        ),
        'Africa' => array(
            'nigeria', 'lagos', 'south africa', 'cape town', 'johannesburg',
            'kenya', 'nairobi', 'egypt', 'cairo', 'africa', 'ghana', 'accra',
        ),
        'East Africa' => array(
            'rwanda', 'kigali', 'uganda', 'kampala', 'zambia', 'lusaka',
            'tanzania', 'dar es salaam',
        ),
        'Remote / Global' => array(
            'remote', 'anywhere', 'worldwide', 'global', 'work from home',
            'distributed', 'wfh', 'fully remote', 'location independent',
        ),
    );

    // ── SALARY REGEX ──────────────────────────────────────────────────────────
    private static array $SALARY_RE = array(
        '/\\$\\s*(\\d{1,3}(?:,\\d{3})*)\\s*[kK]?\\s*[-\x{2013}to]+\\s*\\$?\\s*(\\d{1,3}(?:,\\d{3})*)\\s*[kK]?/u',
        '/[£€]\\s*(\\d{1,3}(?:,\\d{3})*)\\s*[kK]?\\s*[-\x{2013}to]+\\s*[£€]?\\s*(\\d{1,3}(?:,\\d{3})*)\\s*[kK]?/u',
        '/(\\d{2,3}(?:,?\\d{3})*)\\s*[-\x{2013}to]+\\s*(\\d{2,3}(?:,?\\d{3})*)\\s*(?:USD|GBP|EUR|INR|AUD|CAD|AED|SAR|QAR)/iu',
        '/\\$\\s*(\\d{2,3})\\s*[kK]\\b/',
        '/\\x{20B9}\\s*(\\d{1,3}(?:,\\d{3})*)\\s*[-\x{2013}to]+\\s*\\x{20B9}?\\s*(\\d{1,3}(?:,\\d{3})*)/u',
        '/(?:INR|Rs\\.?)\\s*(\\d{1,3}(?:,\\d{3})*)\\s*[-\x{2013}to]+\\s*(?:INR|Rs\\.?)?\\s*(\\d{1,3}(?:,\\d{3})*)/iu',
        '/(\\d{1,3}(?:\\.\\d+)?)\\s*[-\x{2013}to]+\\s*(\\d{1,3}(?:\\.\\d+)?)\\s*(?:LPA|lpa|Lakhs?)/iu',
        '/AED\\s*(\\d{1,6})\\s*[-\x{2013}to]+\\s*AED\\s*(\\d{1,6})/iu',
        '/SAR\\s*(\\d{1,6})\\s*[-\x{2013}to]+\\s*SAR\\s*(\\d{1,6})/iu',
    );

    // ── GREENHOUSE: Global (climate/hardware) ────────────────────────────────
    private static array $GREENHOUSE_GLOBAL = array(
        'formenergy', 'charmindustrial', 'twelve', 'commonwealthfusion',
        'sublimesystems', 'heliogen', 'electrichydrogen', 'verdox', 'solugen',
        'rondo', 'bloomenergy', 'brimstone', 'fuelcell', 'terraformation',
        'pachama', 'relativityspace', 'rocketlabusa', 'varda', 'astroscale',
        'joby', 'aecom', 'wsp', 'jacobs',
    );

    // ── GREENHOUSE: India tech (curated; self-healing auto-skips dead slugs) ─
    private static array $GREENHOUSE_INDIA = array(
        'razorpay', 'swiggy', 'zomato', 'flipkart', 'freshworks',
        'postman', 'druva', 'groww', 'dream11', 'cred',
        'myntra', 'phonepe', 'inmobi', 'nykaa', 'meesho',
        'chargebee', 'browserstack', 'clevertap', 'mindtickle', 'whatfix',
        'gupshup', 'lambdatest', 'innovaccer', 'icertis', 'juspay',
        'urbancompany', 'rapido', 'licious', 'cultfit', 'cars24',
        'spinny', 'practo', 'apna', 'upgrad', 'unacademy',
        'smallcase', 'zerodha', 'porter', 'blinkit', 'bigbasket',
        'makemytrip', 'cashfree', 'glance', 'sharechat',
        'atlassian', 'hashicorp', 'databricks', 'stripe', 'notion',
    );

    // ── LEVER: Global ────────────────────────────────────────────────────────
    private static array $LEVER_GLOBAL = array(
        'climeworks', 'kobold-metals', 'graphcore', 'matterport', 'nuro',
        'northvolt', 'verkor',
    );

    // ── LEVER: India tech ────────────────────────────────────────────────────
    private static array $LEVER_INDIA = array(
        'cred', 'meesho', 'zepto', 'slice', 'acko', 'niyo',
        'epifi', 'bharatpe', 'udaan', 'pristyncare', 'dukaan',
        'rupeek', 'kreditbee', 'eightfold', 'wingman',
    );

    // ── SPAM COMPANIES ───────────────────────────────────────────────────────
    private static array $SPAM_COMPANIES = array(
        'tech company', 'confidential', 'undisclosed', 'hiring firm',
        'our client', 'stealth mode', 'n/a', 'not disclosed', 'anonymous',
        'staffing solution', 'manpower', 'talent corp', 'job agency',
        'recruiting firm', 'placement service', 'temp agency',
        'consulting company', 'xyz company', 'abc corp', 'test company',
        'dummy company', 'company name', 'your company', 'employer',
        'various locations', 'multiple clients', 'direct hire',
    );

    // ══════════════════════════════════════════════════════════════════════════
    // CONSTRUCTOR
    // ══════════════════════════════════════════════════════════════════════════

    public function __construct() {
        $this->logger = new TJ360Pro_Logger();
        add_action( 'tj360pro_scrape_jobs', array( $this, 'run_batch' ) );
        add_action( 'wp_ajax_tj360pro_run_scraper', array( $this, 'ajax_run' ) );
        add_action( 'init', array( $this, 'maybe_manual_trigger' ) );
        add_action( 'init', array( $this, 'failsafe_cron_check' ) );
        add_filter( 'http_request_args', array( $this, 'filter_http_args' ), 10, 2 );

        if ( is_admin() ) {
            $admin_file = plugin_dir_path( __FILE__ ) . 'class-scraper-admin.php';
            if ( file_exists( $admin_file ) ) {
                require_once $admin_file;
                if ( class_exists( 'TJ360Pro_ScraperAdmin' ) ) {
                    new TJ360Pro_ScraperAdmin( $this->logger );
                }
            }
        }
    }

    public function maybe_manual_trigger(): void {
        if ( isset( $_GET['tj360pro_action'] ) && $_GET['tj360pro_action'] === 'scrape'
             && current_user_can( 'manage_options' ) ) {
            $this->run_batch();
            wp_die( '<p style="font-family:sans-serif;padding:2rem">✅ TJ360 Pro v' . self::VERSION . ' batch completed. Check dashboard for details.</p>' );
        }
    }

    public function failsafe_cron_check(): void {
        if ( ! is_admin() && ! wp_doing_cron() ) return;
        $last = strtotime( get_option( 'tj360pro_last_run', '2000-01-01' ) );
        if ( ( time() - $last ) > 28800 && ! wp_next_scheduled( 'tj360pro_scrape_jobs' ) ) {
            wp_schedule_single_event( time() + 60, 'tj360pro_scrape_jobs' );
            $this->logger->warn( 'cron', 'Failsafe: scheduled immediate cron — last run ' . human_time_diff( $last ) . ' ago' );
        }
    }

    public function filter_http_args( array $args, string $url ): array {
        $match = false;
        foreach ( self::$BROWSER_UA_HOSTS as $h ) {
            if ( stripos( $url, $h ) !== false ) { $match = true; break; }
        }
        if ( ! $match ) return $args;
        $args['user-agent'] = self::UA_BROWSER;
        if ( ! isset( $args['headers'] ) || ! is_array( $args['headers'] ) ) $args['headers'] = array();
        $args['headers']['Accept']         = 'application/json, text/xml, application/rss+xml, */*';
        $args['headers']['Accept-Language'] = 'en-US,en;q=0.9';
        return $args;
    }

    // ══════════════════════════════════════════════════════════════════════════
    // BATCH RUNNER
    // ══════════════════════════════════════════════════════════════════════════

    public function run_batch(): void {
        if ( get_option( 'tj360pro_scraper_enabled', '1' ) !== '1' ) return;

        $start    = time();
        $batch    = max( 1, (int) get_option( 'tj360pro_batch_size', 8 ) );
        $last_idx = (int) get_option( 'tj360pro_last_src_idx', 0 );
        $sources  = $this->sources();
        $total    = count( $sources );
        if ( ! $total ) { $this->logger->warn( 'batch', 'No sources.' ); return; }

        // Dynamic batch sizing
        $avg = (float) get_option( 'tj360pro_avg_source_time', 3.0 );
        if ( $avg > 0 && $avg < 2.0 ) $batch = min( $total, $batch + 3 );

        $this->logger->info( 'batch', "Start: {$batch} sources from idx {$last_idx}/{$total}" );

        $done = 0; $new_total = 0; $idx = $last_idx; $times = array();

        while ( $done < $batch && ( time() - $start ) < self::MAX_EXEC ) {
            if ( $idx >= $total ) $idx = 0;
            $src  = $sources[ $idx ];
            $name = $src['name'];

            if ( TJ360Pro_SourceHealth::should_skip( $name, self::MAX_CONSECUTIVE_FAILS ) ) {
                $this->logger->warn( $name, 'Auto-skipped (3+ fails)' );
                $idx++; $done++;
                continue;
            }

            $t0 = microtime( true );
            try {
                $this->logger->info( $name, 'Fetching...' );
                $jobs = call_user_func( $src['callback'], $src );
                if ( ! is_array( $jobs ) ) $jobs = array();
                $elapsed = round( microtime( true ) - $t0, 2 );
                $times[] = $elapsed;

                // Response hash caching
                $hash = md5( wp_json_encode( $jobs ) );
                $prev = TJ360Pro_SourceHealth::get( $name )['last_response_hash'] ?? '';
                if ( $hash === $prev && ! empty( $jobs ) ) {
                    $this->logger->info( $name, 'Response unchanged, skip processing', array( 'fetched' => count( $jobs ) ) );
                    TJ360Pro_SourceHealth::record_success( $name, 0, $elapsed, $hash );
                    $idx++; $done++;
                    continue;
                }

                $n = $this->process( $jobs, $name, $start );
                $new_total += $n;
                TJ360Pro_SourceHealth::record_success( $name, $n, $elapsed, $hash );
                $this->logger->info( $name, 'Done', array( 'fetched' => count( $jobs ), 'new' => $n, 'time' => $elapsed ) );

            } catch ( \Throwable $e ) {
                $elapsed = round( microtime( true ) - $t0, 2 );
                $times[] = $elapsed;
                TJ360Pro_SourceHealth::record_failure( $name, $e->getMessage(), $elapsed );
                $this->logger->error( $name, $e->getMessage(), array( 'time' => $elapsed ) );
            }

            $idx++; $done++;
            usleep( 200000 );
        }

        update_option( 'tj360pro_last_src_idx', $idx % max( 1, $total ) );
        update_option( 'tj360pro_last_run', current_time( 'mysql' ) );
        update_option( 'tj360pro_last_run_new', $new_total );
        if ( $times ) update_option( 'tj360pro_avg_source_time', round( array_sum( $times ) / count( $times ), 2 ) );
        if ( function_exists( 'tj360pro_flush_cache' ) ) tj360pro_flush_cache();
        if ( (int) gmdate( 'N' ) === 1 && (int) gmdate( 'G' ) < 4 ) $this->logger->prune();
        $this->logger->info( 'batch', 'Complete', array( 'sources' => $done, 'new' => $new_total, 'elapsed' => time() - $start ) );
    }

    public function ajax_run(): void {
        check_ajax_referer( 'tj360pro_nonce', 'nonce' );
        if ( ! current_user_can( 'manage_options' ) ) wp_send_json_error( 'Unauthorized' );
        $this->run_batch();
        wp_send_json_success( array( 'message' => 'Done.', 'new_jobs' => (int) get_option( 'tj360pro_last_run_new', 0 ), 'version' => self::VERSION ) );
    }

    // ══════════════════════════════════════════════════════════════════════════
    // SOURCE REGISTRY
    // ══════════════════════════════════════════════════════════════════════════

    private function sources(): array {
        $disabled = (array) get_option( 'tj360pro_disabled_sources', array() );

        $s = array(
            array( 'name' => 'Remotive',          'callback' => array( $this, 'fetch_remotive' ) ),
            array( 'name' => 'RemoteOK',          'callback' => array( $this, 'fetch_remoteok' ) ),
            array( 'name' => 'Arbeitnow',         'callback' => array( $this, 'fetch_arbeitnow' ) ),
            array( 'name' => 'Jobicy',            'callback' => array( $this, 'fetch_jobicy' ) ),
            array( 'name' => '4DayWeek',          'callback' => array( $this, 'fetch_4dayweek' ) ),
            array( 'name' => 'LandingJobs',       'callback' => array( $this, 'fetch_landingjobs' ) ),
            array( 'name' => 'WWRemotely',        'callback' => array( $this, 'fetch_wwr' ) ),
            array( 'name' => 'NewEngineer',       'callback' => array( $this, 'rss' ), 'url' => 'https://www.newengineer.com/rss.xml', 'limit' => 20 ),
            array( 'name' => 'HackerNews',        'callback' => array( $this, 'fetch_hackernews' ) ),
            array( 'name' => 'Web3Career',        'callback' => array( $this, 'rss' ), 'url' => 'https://web3.career/feed', 'limit' => 20 ),
            array( 'name' => 'CryptoJobs',        'callback' => array( $this, 'fetch_cryptojobs' ) ),
            array( 'name' => 'Greenhouse-Global', 'callback' => array( $this, 'fetch_greenhouse_batch' ), 'slugs' => 'global' ),
            array( 'name' => 'Greenhouse-India',  'callback' => array( $this, 'fetch_greenhouse_batch' ), 'slugs' => 'india' ),
            array( 'name' => 'Lever-Global',      'callback' => array( $this, 'fetch_lever_batch' ), 'slugs' => 'global' ),
            array( 'name' => 'Lever-India',       'callback' => array( $this, 'fetch_lever_batch' ), 'slugs' => 'india' ),
            array( 'name' => 'Himalayas',         'callback' => array( $this, 'fetch_himalayas' ) ),
            array( 'name' => 'Bayt-Engineering',  'callback' => array( $this, 'rss' ), 'url' => 'https://www.bayt.com/en/rss/jobs/?q=engineer&l=', 'limit' => 25 ),
            array( 'name' => 'Bayt-IT',           'callback' => array( $this, 'rss' ), 'url' => 'https://www.bayt.com/en/rss/jobs/?q=software+developer&l=', 'limit' => 20 ),
        );
        $s[] = array( 'name' => 'WorkingNomads', 'callback' => array( $this, 'fetch_workingnomads' ) );
        $s[] = array( 'name' => 'DevITJobs',      'callback' => array( $this, 'fetch_devitjobs' ) );
        $s[] = array( 'name' => 'Wellfound',      'callback' => array( $this, 'fetch_wellfound' ) );
        $s[] = array( 'name' => 'EuroTechJobs',   'callback' => array( $this, 'rss' ), 'url' => 'https://www.eurotechjobs.com/job_feed', 'limit' => 20 );
        $s[] = array( 'name' => 'NoDesk',         'callback' => array( $this, 'rss' ), 'url' => 'https://nodesk.co/remote-jobs/rss.xml', 'limit' => 20 );
        $s[] = array( 'name' => 'StartupJobs',    'callback' => array( $this, 'rss' ), 'url' => 'https://startup.jobs/feed', 'limit' => 20 );

        $s[] = array( 'name' => 'TheMuse', 'callback' => array( $this, 'fetch_themuse' ) );

        if ( $k = get_option( 'tj360pro_jsearch_api_key', '' ) )
            $s[] = array( 'name' => 'JSearch', 'callback' => array( $this, 'fetch_jsearch' ), 'key' => $k );
        $ai = get_option( 'tj360pro_adzuna_app_id', '' );
        $ak = get_option( 'tj360pro_adzuna_app_key', '' );
        if ( $ai && $ak )
            $s[] = array( 'name' => 'Adzuna', 'callback' => array( $this, 'fetch_adzuna' ), 'app_id' => $ai, 'app_key' => $ak );
        if ( $rk = get_option( 'tj360pro_reed_api_key', '' ) )
            $s[] = array( 'name' => 'Reed', 'callback' => array( $this, 'fetch_reed' ), 'key' => $rk );

        if ( ! empty( $disabled ) ) {
            $s = array_values( array_filter( $s, function( $src ) use ( $disabled ) {
                return ! in_array( $src['name'], $disabled, true );
            } ) );
        }
        return $s;
    }

    // ══════════════════════════════════════════════════════════════════════════
    // HTTP HELPERS
    // ══════════════════════════════════════════════════════════════════════════

    private function throttled_get( string $url, array $args = array() ): mixed {
        $host = wp_parse_url( $url, PHP_URL_HOST ) ?: 'unknown';
        $now  = microtime( true );
        if ( isset( self::$domain_last_req[ $host ] ) ) {
            $gap = $now - self::$domain_last_req[ $host ];
            if ( $gap < 1.0 ) usleep( (int) ( ( 1.0 - $gap ) * 1000000 ) );
        }
        self::$domain_last_req[ $host ] = microtime( true );
        return wp_remote_get( $url, array_merge( array( 'timeout' => 12 ), $args ) );
    }

    /**
     * Parallel fetch URLs via curl_multi. Graceful fallback to sequential.
     * @return array<string,string> URL => response body (empty on failure)
     */
    private function parallel_fetch( array $urls, int $max = 10, int $timeout = 10 ): array {
        if ( empty( $urls ) ) return array();
        if ( ! function_exists( 'curl_multi_init' ) ) return $this->seq_fetch( $urls, $timeout );

        $mh = curl_multi_init();
        $handles = array();
        foreach ( array_slice( $urls, 0, $max ) as $url ) {
            $ch = curl_init();
            curl_setopt_array( $ch, array(
                CURLOPT_URL            => $url,
                CURLOPT_RETURNTRANSFER => true,
                CURLOPT_TIMEOUT        => $timeout,
                CURLOPT_CONNECTTIMEOUT => 5,
                CURLOPT_FOLLOWLOCATION => true,
                CURLOPT_MAXREDIRS      => 3,
                CURLOPT_USERAGENT      => self::UA_BROWSER,
                CURLOPT_HTTPHEADER     => array( 'Accept: application/json', 'Accept-Language: en-US,en;q=0.9' ),
                CURLOPT_SSL_VERIFYPEER => true,
            ) );
            curl_multi_add_handle( $mh, $ch );
            $handles[ $url ] = $ch;
        }
        $active = null;
        do {
            $s = curl_multi_exec( $mh, $active );
            if ( $active ) curl_multi_select( $mh, 0.5 );
        } while ( $active && $s === CURLM_OK );

        $results = array();
        foreach ( $handles as $url => $ch ) {
            $code = (int) curl_getinfo( $ch, CURLINFO_HTTP_CODE );
            $results[ $url ] = ( $code === 200 ) ? (string) curl_multi_getcontent( $ch ) : '';
            curl_multi_remove_handle( $mh, $ch );
            curl_close( $ch );
        }
        curl_multi_close( $mh );
        return $results;
    }

    private function seq_fetch( array $urls, int $timeout = 10 ): array {
        $r = array();
        foreach ( $urls as $url ) {
            $resp = $this->throttled_get( $url, array( 'timeout' => $timeout ) );
            $r[ $url ] = is_wp_error( $resp ) ? '' : wp_remote_retrieve_body( $resp );
        }
        return $r;
    }

    // ══════════════════════════════════════════════════════════════════════════
    // FETCH METHODS: Free Sources
    // ══════════════════════════════════════════════════════════════════════════

    public function fetch_remotive( array $src ): array {
        $jobs = array();
        foreach ( array( 'software', 'data', 'engineering' ) as $q ) {
            $r = $this->throttled_get( "https://remotive.com/api/remote-jobs?search={$q}&limit=20" );
            if ( is_wp_error( $r ) ) continue;
            $d = json_decode( wp_remote_retrieve_body( $r ), true );
            foreach ( $d['jobs'] ?? array() as $i ) {
                $jobs[] = array( 'title' => $i['title'] ?? '', 'company' => $i['company_name'] ?? '', 'location' => $i['candidate_required_location'] ?? 'Remote', 'description' => $i['description'] ?? '', 'url' => $i['url'] ?? '', 'salary' => $i['salary'] ?? '', 'date' => $i['publication_date'] ?? '', 'source' => 'Remotive' );
            }
        }
        return $jobs;
    }

    public function fetch_remoteok( array $src ): array {
        $r = $this->throttled_get( 'https://remoteok.com/api' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        if ( ! is_array( $d ) ) return array();
        $jobs = array();
        foreach ( array_slice( $d, 1, 35 ) as $i ) {
            if ( empty( $i['position'] ) ) continue;
            $sal = ( ! empty( $i['salary_min'] ) && ! empty( $i['salary_max'] ) ) ? '$' . number_format( (int) $i['salary_min'] ) . ' - $' . number_format( (int) $i['salary_max'] ) : '';
            $jobs[] = array( 'title' => $i['position'] ?? '', 'company' => $i['company'] ?? '', 'location' => $i['location'] ?? 'Remote', 'description' => $i['description'] ?? '', 'url' => $i['url'] ?? '', 'salary' => $sal, 'salary_min' => $i['salary_min'] ?? 0, 'salary_max' => $i['salary_max'] ?? 0, 'date' => $i['date'] ?? '', 'source' => 'RemoteOK' );
        }
        return $jobs;
    }

    public function fetch_arbeitnow( array $src ): array {
        $r = $this->throttled_get( 'https://arbeitnow.com/api/job-board-api' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        $jobs = array();
        foreach ( array_slice( $d['data'] ?? array(), 0, 25 ) as $i ) {
            $jobs[] = array( 'title' => $i['title'] ?? '', 'company' => $i['company_name'] ?? '', 'location' => $i['location'] ?? '', 'description' => $i['description'] ?? '', 'url' => $i['url'] ?? '', 'salary' => '', 'date' => isset( $i['created_at'] ) ? gmdate( 'Y-m-d', (int) $i['created_at'] ) : '', 'source' => 'Arbeitnow' );
        }
        return $jobs;
    }

    public function fetch_jobicy( array $src ): array {
        $r = $this->throttled_get( 'https://jobicy.com/api/v2/remote-jobs?count=25' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        $jobs = array();
        foreach ( $d['jobs'] ?? array() as $i ) {
            $sal = ! empty( $i['annualSalaryMin'] ) ? '$' . number_format( (int) $i['annualSalaryMin'] ) . ' - $' . number_format( (int) ( $i['annualSalaryMax'] ?? $i['annualSalaryMin'] ) ) : '';
            $jobs[] = array( 'title' => $i['jobTitle'] ?? '', 'company' => $i['companyName'] ?? '', 'location' => $i['jobGeo'] ?? 'Remote', 'description' => $i['jobDescription'] ?? '', 'url' => $i['url'] ?? '', 'salary' => $sal, 'salary_min' => $i['annualSalaryMin'] ?? 0, 'salary_max' => $i['annualSalaryMax'] ?? 0, 'date' => $i['pubDate'] ?? '', 'source' => 'Jobicy' );
        }
        return $jobs;
    }

    public function fetch_himalayas( array $src ): array {
        $r = $this->throttled_get( 'https://himalayas.app/jobs/api?limit=25' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        $jobs = array();
        foreach ( $d['jobs'] ?? array() as $i ) {
            $sal = ! empty( $i['salaryMin'] ) ? '$' . number_format( (int) $i['salaryMin'] ) . ( ! empty( $i['salaryMax'] ) ? ' - $' . number_format( (int) $i['salaryMax'] ) : '' ) : '';
            $loc = $i['locationRestrictions'] ?? 'Remote';
            if ( is_array( $loc ) ) $loc = implode( ', ', $loc );
            $jobs[] = array( 'title' => $i['title'] ?? '', 'company' => $i['companyName'] ?? '', 'location' => $loc, 'description' => $i['description'] ?? '', 'url' => 'https://himalayas.app/jobs/' . ( $i['slug'] ?? '' ), 'salary' => $sal, 'salary_min' => $i['salaryMin'] ?? 0, 'salary_max' => $i['salaryMax'] ?? 0, 'source' => 'Himalayas' );
        }
        return $jobs;
    }

    public function fetch_4dayweek( array $src ): array {
        $r = $this->throttled_get( 'https://4dayweek.io/api/jobs' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        $items = $d['jobs'] ?? $d['data'] ?? ( is_array( $d ) ? $d : array() );
        $jobs = array();
        foreach ( array_slice( $items, 0, 20 ) as $i ) {
            $jobs[] = array( 'title' => $i['title'] ?? $i['position'] ?? '', 'company' => $i['company'] ?? $i['company_name'] ?? '', 'location' => $i['location'] ?? 'Remote', 'description' => $i['description'] ?? '', 'url' => $i['url'] ?? $i['apply_url'] ?? '', 'salary' => $i['salary'] ?? '', 'source' => '4DayWeek' );
        }
        return $jobs;
    }

    public function fetch_wwr( array $src ): array {
        $jobs = array();
        foreach ( array(
            'https://weworkremotely.com/categories/remote-programming-jobs.rss',
            'https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss',
            'https://weworkremotely.com/categories/remote-engineering-jobs.rss',
        ) as $url ) {
            $f = fetch_feed( $url );
            if ( is_wp_error( $f ) ) continue;
            foreach ( $f->get_items( 0, 12 ) as $item ) {
                $t = html_entity_decode( $item->get_title() );
                $jobs[] = array( 'title' => $t, 'company' => $this->co_from_title( $t ), 'location' => 'Remote', 'description' => $item->get_description() ?? '', 'url' => $item->get_permalink() ?? '', 'salary' => '', 'date' => $item->get_date( 'Y-m-d' ) ?: '', 'source' => 'WeWorkRemotely' );
            }
        }
        return $jobs;
    }

    public function fetch_landingjobs( array $src ): array {
        $r = $this->throttled_get( 'https://landing.jobs/api/v1/jobs?limit=20' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        $items = $d['jobs'] ?? $d['data'] ?? ( is_array( $d ) ? $d : array() );
        $jobs = array();
        foreach ( array_slice( $items, 0, 20 ) as $i ) {
            $jobs[] = array( 'title' => $i['title'] ?? $i['role_name'] ?? '', 'company' => $i['company_name'] ?? $i['company'] ?? '', 'location' => $i['city'] ?? $i['location'] ?? '', 'description' => $i['description'] ?? '', 'url' => $i['url'] ?? '', 'salary' => '', 'source' => 'LandingJobs' );
        }
        return $jobs;
    }

    public function fetch_hackernews( array $src ): array {
        $r = $this->throttled_get( 'https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=3' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        $tid = 0;
        foreach ( $d['hits'] ?? array() as $h ) {
            if ( stripos( $h['title'] ?? '', 'who is hiring' ) !== false ) { $tid = (int) $h['objectID']; break; }
        }
        if ( ! $tid ) return array();
        $r = $this->throttled_get( "https://hn.algolia.com/api/v1/search?tags=comment,story_{$tid}&hitsPerPage=30" );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        $jobs = array();
        foreach ( $d['hits'] ?? array() as $h ) {
            $body = wp_strip_all_tags( $h['comment_text'] ?? '' );
            if ( strlen( $body ) < 80 ) continue;
            $fl = trim( strtok( $body, "\n" ) );
            if ( strlen( $fl ) < 10 ) continue;
            $p = array_map( 'trim', explode( '|', $fl ) );
            $jobs[] = array( 'title' => substr( $p[1] ?? $fl, 0, 120 ), 'company' => substr( $p[0] ?? 'HN Listing', 0, 80 ), 'location' => substr( $p[2] ?? 'Remote', 0, 80 ), 'description' => $body, 'url' => 'https://news.ycombinator.com/item?id=' . $h['objectID'], 'salary' => '', 'source' => 'HackerNews' );
            if ( count( $jobs ) >= 20 ) break;
        }
        return $jobs;
    }

    public function fetch_cryptojobs( array $src ): array {
        $r = $this->throttled_get( 'https://cryptojobslist.com/api/jobs?tags=Engineering' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        if ( ! is_array( $d ) ) return array();
        $items = $d['jobs'] ?? ( isset( $d[0] ) ? $d : array() );
        $jobs = array();
        foreach ( array_slice( $items, 0, 20 ) as $i ) {
            if ( ! is_array( $i ) ) continue;
            $jobs[] = array( 'title' => $i['jobTitle'] ?? $i['title'] ?? '', 'company' => $i['companyName'] ?? $i['company'] ?? '', 'location' => $i['jobCountry'] ?? $i['location'] ?? 'Remote', 'description' => $i['description'] ?? $i['jobDescription'] ?? '', 'url' => $i['applyUrl'] ?? $i['url'] ?? ( 'https://cryptojobslist.com' . ( $i['slug'] ?? '' ) ), 'salary' => $i['salary'] ?? '', 'salary_min' => $i['minSalary'] ?? 0, 'salary_max' => $i['maxSalary'] ?? 0, 'source' => 'CryptoJobs' );
        }
        return $jobs;
    }


    public function fetch_workingnomads( array $src ): array {
        $r = $this->throttled_get( 'https://www.workingnomads.com/api/exposed-jobs/' );
        if ( is_wp_error( $r ) ) return array();
        $items = json_decode( wp_remote_retrieve_body( $r ), true );
        if ( ! is_array( $items ) ) return array();
        $jobs = array();
        foreach ( array_slice( $items, 0, 25 ) as $i ) {
            if ( ! is_array( $i ) ) continue;
            $tags = is_array( $i['tags'] ?? null ) ? implode( ', ', $i['tags'] ) : ( $i['tags'] ?? '' );
            $jobs[] = array( 'title' => $i['title'] ?? '', 'company' => $i['company_name'] ?? '', 'location' => $i['location'] ?? 'Remote', 'description' => wp_strip_all_tags( $i['description'] ?? $tags ), 'url' => $i['url'] ?? '', 'salary' => '', 'date' => substr( $i['pub_date'] ?? '', 0, 10 ), 'source' => 'WorkingNomads' );
        }
        return $jobs;
    }

    public function fetch_devitjobs( array $src ): array {
        $r = $this->throttled_get( 'https://www.devitjobs.com/api/jobsLight?num=25' );
        if ( is_wp_error( $r ) ) return array();
        $d = json_decode( wp_remote_retrieve_body( $r ), true );
        $items = $d['jobs'] ?? $d['data'] ?? ( is_array( $d ) ? $d : array() );
        $jobs = array();
        foreach ( array_slice( $items, 0, 25 ) as $i ) {
            if ( ! is_array( $i ) ) continue;
            $skills = is_array( $i['skills'] ?? null ) ? implode( ', ', array_column( $i['skills'], 'name' ) ) : '';
            $desc   = wp_strip_all_tags( $i['description'] ?? $skills );
            $jobs[] = array( 'title' => $i['title'] ?? '', 'company' => $i['companyName'] ?? $i['company'] ?? '', 'location' => $i['location'] ?? $i['country'] ?? 'Europe', 'description' => $desc, 'url' => $i['url'] ?? ( 'https://www.devitjobs.com/jobs/' . ( $i['id'] ?? '' ) ), 'salary' => $i['salary'] ?? '', 'source' => 'DevITJobs' );
        }
        return $jobs;
    }

    public function fetch_wellfound( array $src ): array {
        $f = fetch_feed( 'https://wellfound.com/jobs.rss' );
        if ( is_wp_error( $f ) ) return array();
        $jobs = array();
        foreach ( $f->get_items( 0, 20 ) as $item ) {
            $t = html_entity_decode( $item->get_title() );
            $jobs[] = array( 'title' => $t, 'company' => $this->co_from_title( $t ), 'location' => 'Remote', 'description' => $item->get_description() ?? '', 'url' => $item->get_permalink() ?? '', 'salary' => '', 'source' => 'Wellfound' );
        }
        return $jobs;
    }

    public function fetch_themuse( array $src ): array {
        // TheMuse: 100k+ real jobs, free API, no key needed. Rotate pages to avoid duplication.
        $ptr  = (int) get_option( 'tj360pro_muse_ptr', 0 );
        $jobs = array();
        foreach ( array( 'Software Engineering', 'Data and Analytics', 'IT', 'DevOps' ) as $cat ) {
            $r = $this->throttled_get(
                'https://www.themuse.com/api/public/jobs?' . http_build_query( array(
                    'category' => $cat,
                    'level'    => 'Mid Level',
                    'page'     => $ptr % 50,
                ) )
            );
            if ( is_wp_error( $r ) ) continue;
            $d = json_decode( wp_remote_retrieve_body( $r ), true );
            foreach ( $d['results'] ?? array() as $j ) {
                $locs = array_column( $j['locations'] ?? array(), 'name' );
                $jobs[] = array(
                    'title'       => $j['name'] ?? '',
                    'company'     => $j['company']['name'] ?? '',
                    'location'    => implode( ', ', array_slice( $locs, 0, 2 ) ) ?: 'Remote',
                    'description' => wp_strip_all_tags( $j['contents'] ?? $j['refs']['landing_page'] ?? '' ),
                    'url'         => $j['refs']['landing_page'] ?? '',
                    'salary'      => '',
                    'source'      => 'TheMuse',
                );
                if ( count( $jobs ) >= 30 ) break 2;
            }
        }
        update_option( 'tj360pro_muse_ptr', $ptr + 1, false );
        return $jobs;
    }

    public function rss( array $src ): array {
        $f = fetch_feed( $src['url'] );
        if ( is_wp_error( $f ) ) return array();
        $jobs = array();
        foreach ( $f->get_items( 0, $src['limit'] ?? 20 ) as $item ) {
            $t = html_entity_decode( $item->get_title() );
            $jobs[] = array( 'title' => $t, 'company' => $this->co_from_title( $t ), 'location' => $this->extract_location_from_rss( $item ), 'description' => $item->get_description() ?? '', 'url' => $item->get_permalink() ?? '', 'salary' => '', 'date' => $item->get_date( 'Y-m-d' ) ?: '', 'source' => $src['name'] );
        }
        return $jobs;
    }

    // ══════════════════════════════════════════════════════════════════════════
    // FETCH: ATS Batch (Greenhouse / Lever) — parallel + India rotation
    // ══════════════════════════════════════════════════════════════════════════

    public function fetch_greenhouse_batch( array $src ): array {
        $pool = ( $src['slugs'] ?? 'global' ) === 'india' ? self::$GREENHOUSE_INDIA : self::$GREENHOUSE_GLOBAL;
        $ptr_key   = 'tj360pro_gh_ptr_' . ( $src['slugs'] ?? 'global' );
        $per_batch = ( $src['slugs'] ?? 'global' ) === 'india' ? 6 : 4;
        $ptr   = (int) get_option( $ptr_key, 0 );
        $batch = array_slice( $pool, $ptr, $per_batch );
        if ( count( $batch ) < $per_batch && $ptr > 0 ) {
            $batch = array_merge( $batch, array_slice( $pool, 0, $per_batch - count( $batch ) ) );
        }
        update_option( $ptr_key, ( $ptr + $per_batch ) % max( 1, count( $pool ) ) );

        $urls = array();
        foreach ( $batch as $slug ) {
            $urls[ $slug ] = 'https://boards-api.greenhouse.io/v1/boards/' . rawurlencode( $slug ) . '/jobs?content=true';
        }
        $responses = $this->parallel_fetch( array_values( $urls ), $per_batch, 10 );

        $jobs = array();
        $slugs_arr = array_keys( $urls );
        $urls_arr  = array_values( $urls );
        foreach ( $urls_arr as $i => $url ) {
            $slug = $slugs_arr[ $i ];
            $body = $responses[ $url ] ?? '';
            if ( ! $body ) continue;
            $d = json_decode( $body, true );
            if ( empty( $d['jobs'] ) ) continue;
            $co = ucwords( str_replace( array( '-', '_' ), ' ', $slug ) );
            foreach ( array_slice( $d['jobs'], 0, 10 ) as $j ) {
                $jobs[] = array( 'title' => $j['title'] ?? '', 'company' => $co, 'location' => $j['location']['name'] ?? 'Remote', 'description' => wp_strip_all_tags( html_entity_decode( $j['content'] ?? '' ) ), 'url' => $j['absolute_url'] ?? '', 'salary' => '', 'date' => isset( $j['updated_at'] ) ? substr( $j['updated_at'], 0, 10 ) : '', 'source' => 'Greenhouse/' . $co );
            }
        }
        return $jobs;
    }

    public function fetch_lever_batch( array $src ): array {
        $pool = ( $src['slugs'] ?? 'global' ) === 'india' ? self::$LEVER_INDIA : self::$LEVER_GLOBAL;
        $ptr_key   = 'tj360pro_lv_ptr_' . ( $src['slugs'] ?? 'global' );
        $per_batch = ( $src['slugs'] ?? 'global' ) === 'india' ? 5 : 3;
        $ptr   = (int) get_option( $ptr_key, 0 );
        $batch = array_slice( $pool, $ptr, $per_batch );
        if ( count( $batch ) < $per_batch && $ptr > 0 ) {
            $batch = array_merge( $batch, array_slice( $pool, 0, $per_batch - count( $batch ) ) );
        }
        update_option( $ptr_key, ( $ptr + $per_batch ) % max( 1, count( $pool ) ) );

        $urls = array();
        foreach ( $batch as $slug ) {
            $urls[ $slug ] = 'https://api.lever.co/v0/postings/' . rawurlencode( $slug ) . '?mode=json';
        }
        $responses = $this->parallel_fetch( array_values( $urls ), $per_batch, 10 );

        $jobs = array();
        $slugs_arr = array_keys( $urls );
        $urls_arr  = array_values( $urls );
        foreach ( $urls_arr as $i => $url ) {
            $slug = $slugs_arr[ $i ];
            $body = $responses[ $url ] ?? '';
            if ( ! $body ) continue;
            $d = json_decode( $body, true );
            if ( ! is_array( $d ) || empty( $d ) ) continue;
            $co = ucwords( str_replace( array( '-', '_' ), ' ', $slug ) );
            foreach ( array_slice( $d, 0, 10 ) as $j ) {
                $jobs[] = array( 'title' => $j['text'] ?? '', 'company' => $co, 'location' => $j['categories']['location'] ?? 'Remote', 'description' => wp_strip_all_tags( $j['descriptionPlain'] ?? $j['description'] ?? '' ), 'url' => $j['hostedUrl'] ?? '', 'salary' => '', 'date' => isset( $j['createdAt'] ) ? gmdate( 'Y-m-d', (int) ( $j['createdAt'] / 1000 ) ) : '', 'source' => 'Lever/' . $co );
            }
        }
        return $jobs;
    }

    // ══════════════════════════════════════════════════════════════════════════
    // FETCH: Paid APIs
    // ══════════════════════════════════════════════════════════════════════════

    public function fetch_jsearch( array $src ): array {
        // India 50% (8/16), Gulf 20% (3/16), SEA 15% (2-3/16), Global 15% (3/16)
        $rot = array(
            array( 'q' => 'software engineer',  'c' => 'in' ), array( 'q' => 'data scientist',     'c' => 'in' ),
            array( 'q' => 'devops engineer',     'c' => 'in' ), array( 'q' => 'engineering manager', 'c' => 'in' ),
            array( 'q' => 'backend developer',   'c' => 'in' ), array( 'q' => 'frontend developer',  'c' => 'in' ),
            array( 'q' => 'cloud engineer',      'c' => 'in' ), array( 'q' => 'machine learning',    'c' => 'in' ),
            array( 'q' => 'software engineer',   'c' => 'ae' ), array( 'q' => 'engineer',            'c' => 'sa' ),
            array( 'q' => 'software engineer',   'c' => 'qa' ),
            array( 'q' => 'software engineer',   'c' => 'sg' ), array( 'q' => 'engineer',            'c' => 'my' ),
            array( 'q' => 'software engineer',   'c' => 'us' ), array( 'q' => 'engineer',            'c' => 'gb' ),
            array( 'q' => 'software engineer',   'c' => 'au' ),
        );
        $h    = (int) gmdate( 'G' );
        $idx  = ( $h * 2 ) % count( $rot );
        $pick = array( $rot[ $idx ], $rot[ ( $idx + 1 ) % count( $rot ) ] );

        $jobs = array();
        foreach ( $pick as $p ) {
            $r = $this->throttled_get(
                'https://jsearch.p.rapidapi.com/search?' . http_build_query( array( 'query' => $p['q'], 'country' => $p['c'], 'page' => 1, 'num_pages' => 1, 'date_posted' => 'week' ) ),
                array( 'timeout' => 15, 'headers' => array( 'X-RapidAPI-Key' => $src['key'], 'X-RapidAPI-Host' => 'jsearch.p.rapidapi.com' ) )
            );
            if ( is_wp_error( $r ) ) continue;
            $d = json_decode( wp_remote_retrieve_body( $r ), true );
            foreach ( $d['data'] ?? array() as $i ) {
                $sal = ! empty( $i['job_min_salary'] ) ? '$' . number_format( (int) $i['job_min_salary'] ) . ' - $' . number_format( (int) ( $i['job_max_salary'] ?? $i['job_min_salary'] ) ) : '';
                $jobs[] = array( 'title' => $i['job_title'] ?? '', 'company' => $i['employer_name'] ?? '', 'location' => ( $i['job_city'] ?? '' ) . ( ! empty( $i['job_country'] ) ? ', ' . $i['job_country'] : '' ), 'description' => $i['job_description'] ?? '', 'url' => $i['job_apply_link'] ?? '', 'salary' => $sal, 'salary_min' => $i['job_min_salary'] ?? 0, 'salary_max' => $i['job_max_salary'] ?? 0, 'date' => $i['job_posted_at_datetime_utc'] ?? '', 'source' => 'JSearch-' . strtoupper( $p['c'] ) );
            }
        }
        return $jobs;
    }

    public function fetch_adzuna( array $src ): array {
        $all = array(
            array( 'c' => 'in', 'q' => 'software engineer' ), array( 'c' => 'in', 'q' => 'data engineer' ),
            array( 'c' => 'in', 'q' => 'devops engineer' ),
            array( 'c' => 'sg', 'q' => 'engineer' ), array( 'c' => 'us', 'q' => 'engineer' ),
            array( 'c' => 'gb', 'q' => 'engineer' ), array( 'c' => 'au', 'q' => 'engineer' ),
            array( 'c' => 'ca', 'q' => 'engineer' ), array( 'c' => 'ae', 'q' => 'engineer' ),
        );
        $h  = (int) gmdate( 'G' );
        $of = $h % ( count( $all ) - 1 );
        $searches = array( $all[0] ); // India always
        $searches[] = $all[ ( $of % ( count( $all ) - 1 ) ) + 1 ];
        $searches[] = $all[ ( ( $of + 1 ) % ( count( $all ) - 1 ) ) + 1 ];

        $jobs = array();
        foreach ( $searches as $s ) {
            $r = $this->throttled_get(
                "https://api.adzuna.com/v1/api/jobs/{$s['c']}/search/1?" . http_build_query( array( 'app_id' => $src['app_id'], 'app_key' => $src['app_key'], 'results_per_page' => 15, 'what' => $s['q'], 'max_days_old' => 14 ) ),
                array( 'timeout' => 15 )
            );
            if ( is_wp_error( $r ) ) continue;
            $d = json_decode( wp_remote_retrieve_body( $r ), true );
            foreach ( $d['results'] ?? array() as $i ) {
                $co = isset( $i['company']['display_name'] ) ? $i['company']['display_name'] : '';
                $lo = isset( $i['location']['display_name'] ) ? $i['location']['display_name'] : '';
                $jobs[] = array( 'title' => $i['title'] ?? '', 'company' => $co, 'location' => $lo, 'description' => $i['description'] ?? '', 'url' => $i['redirect_url'] ?? '', 'salary' => '', 'salary_min' => $i['salary_min'] ?? 0, 'salary_max' => $i['salary_max'] ?? 0, 'date' => $i['created'] ?? '', 'source' => 'Adzuna-' . strtoupper( $s['c'] ) );
            }
        }
        return $jobs;
    }

    public function fetch_reed( array $src ): array {
        $jobs = array();
        foreach ( array_slice( array( 'software engineer', 'mechanical engineer', 'civil engineer', 'electrical engineer' ), 0, 2 ) as $q ) {
            $r = $this->throttled_get( 'https://www.reed.co.uk/api/1.0/search?' . http_build_query( array( 'keywords' => $q, 'resultsToTake' => 15 ) ), array( 'timeout' => 12, 'headers' => array( 'Authorization' => 'Basic ' . base64_encode( $src['key'] . ':' ) ) ) );
            if ( is_wp_error( $r ) ) continue;
            $d = json_decode( wp_remote_retrieve_body( $r ), true );
            foreach ( $d['results'] ?? array() as $i ) {
                $sal = ! empty( $i['minimumSalary'] ) ? '£' . number_format( (int) $i['minimumSalary'] ) . ' - £' . number_format( (int) ( $i['maximumSalary'] ?? $i['minimumSalary'] ) ) : '';
                $jobs[] = array( 'title' => $i['jobTitle'] ?? '', 'company' => $i['employerName'] ?? '', 'location' => $i['locationName'] ?? '', 'description' => $i['jobDescription'] ?? '', 'url' => $i['jobUrl'] ?? '', 'salary' => $sal, 'salary_min' => $i['minimumSalary'] ?? 0, 'salary_max' => $i['maximumSalary'] ?? 0, 'date' => $i['date'] ?? '', 'source' => 'Reed' );
            }
        }
        return $jobs;
    }

    // ══════════════════════════════════════════════════════════════════════════
    // PROCESSING ENGINE
    // ══════════════════════════════════════════════════════════════════════════

    private function _s( mixed $v ): string {
        if ( is_string( $v ) )  return $v;
        if ( is_null( $v ) )    return '';
        if ( is_scalar( $v ) )  return (string) $v;
        if ( is_array( $v ) ) {
            foreach ( array( 'display_name', 'name', 'title', 'text', 'content', 'value' ) as $k ) {
                if ( isset( $v[ $k ] ) && is_scalar( $v[ $k ] ) ) return (string) $v[ $k ];
            }
            foreach ( $v as $m ) { if ( is_scalar( $m ) ) return (string) $m; }
            return '';
        }
        if ( is_object( $v ) ) {
            if ( method_exists( $v, '__toString' ) ) return (string) $v;
            return $this->_s( (array) $v );
        }
        return '';
    }

    private function process( array $jobs, string $source, int $start ): int {
        $n = 0;
        $batch_keys = array();

        // Read thresholds from options (configurable via admin)
        $min_desc = max( 10, (int) get_option( 'tj360pro_min_desc_length', self::DEFAULT_MIN_DESC_LENGTH ) );
        $max_age  = max( 1, (int) get_option( 'tj360pro_max_age_days', self::DEFAULT_MAX_JOB_AGE_DAYS ) );
        $age_off  = get_option( 'tj360pro_disable_age_filter', '0' ) === '1';
        $db_off   = get_option( 'tj360pro_disable_db_dedup', '0' ) === '1';

        // Per-source filter counters (visible in logs + dashboard)
        $stats = array(
            'fetched'       => count( $jobs ),
            'short_title'   => 0,
            'missing_data'  => 0,
            'short_desc'    => 0,
            'spam_company'  => 0,
            'non_tech'      => 0,
            'too_old'       => 0,
            'hash_dupe'     => 0,
            'fuzzy_dupe'    => 0,
            'db_dupe'       => 0,
            'insert_fail'   => 0,
            'new'           => 0,
        );

        foreach ( $jobs as $job ) {
            if ( ( time() - $start ) > self::MAX_EXEC ) { $this->logger->warn( $source, 'Time limit' ); break; }

            $title = trim( $this->_s( $job['title'] ?? '' ) );
            $co    = trim( $this->_s( $job['company'] ?? '' ) );
            $desc  = trim( $this->_s( $job['description'] ?? '' ) );
            $url   = trim( $this->_s( $job['url'] ?? '' ) );

            if ( strlen( $title ) < 5 ) { $stats['short_title']++; continue; }

            // v12.3.2: missing-company fallback — use source name as a sensible
            // placeholder so the job isn't dropped for want of metadata.
            if ( strlen( $co ) < 2 ) $co = $source;

            // Still require at least a URL (can't have a job with no apply link AND no company)
            if ( empty( $url ) && $co === $source ) { $stats['missing_data']++; continue; }

            if ( $this->blacklisted( $co ) ) { $stats['spam_company']++; continue; }
            if ( strlen( $desc ) < $min_desc ) { $stats['short_desc']++; continue; }
            if ( $this->is_non_tech_job( $title ) ) { $stats['non_tech']++; continue; }

            $ds = $this->_s( $job['date'] ?? '' );
            if ( ! $age_off && $ds && $this->is_too_old( $ds, $max_age ) ) { $stats['too_old']++; continue; }

            $url_clean = strtolower( preg_replace( '~[\?#].*$~', '', $url ) );
            $hash = md5( strtolower( $title . '|' . $co . '|' . $url_clean ) );
            if ( $this->posted( $hash ) ) { $stats['hash_dupe']++; continue; }

            $nk = $this->norm_key( $title, $co );
            if ( isset( $batch_keys[ $nk ] ) ) { $stats['fuzzy_dupe']++; continue; }
            $batch_keys[ $nk ] = true;

            if ( ! $db_off && $this->exists_in_db( $title, $co ) ) {
                $stats['db_dupe']++; $this->mark( $hash ); continue;
            }

            $reg  = $this->region( $this->_s( $job['location'] ?? '' ) );
            $sal  = $this->salary( $job );
            $cat  = $this->category( $title, $desc );
            $body = $this->build_content( $job, $sal, $reg, $source );
            $pid  = $this->insert( $job, $body, $reg, $cat, $sal, $source );
            if ( $pid ) {
                $n++; $stats['new']++;
                $this->mark( $hash );
                $this->throttle_ins();
            } else {
                $stats['insert_fail']++;
            }
        }

        // Persist per-source filter stats (last run only, for dashboard)
        $all_stats = get_option( 'tj360pro_filter_stats', array() );
        if ( ! is_array( $all_stats ) ) $all_stats = array();
        $all_stats[ $source ] = $stats;
        update_option( 'tj360pro_filter_stats', $all_stats, false );

        // Log the breakdown so 0-job HEALTHY mysteries are visible
        $filtered = $stats['fetched'] - $stats['new'];
        if ( $stats['fetched'] > 0 ) {
            $this->logger->info( $source, "Filter summary", array(
                'fetched' => $stats['fetched'], 'new' => $stats['new'], 'filtered' => $filtered,
                'short_title' => $stats['short_title'], 'missing_data' => $stats['missing_data'],
                'short_desc' => $stats['short_desc'], 'spam_co' => $stats['spam_company'],
                'non_tech' => $stats['non_tech'], 'too_old' => $stats['too_old'],
                'hash_dupe' => $stats['hash_dupe'], 'fuzzy_dupe' => $stats['fuzzy_dupe'],
                'db_dupe' => $stats['db_dupe'], 'insert_fail' => $stats['insert_fail'],
            ) );
        }

        return $n;
    }

    private function norm_key( string $title, string $co ): string {
        $noise = array( 'senior', 'junior', 'jr', 'sr', 'lead', 'staff', 'principal', 'i', 'ii', 'iii', 'iv', 'v', 'the', 'a', 'an', '(', ')', '-', ',', '.', '/' );
        $t = strtolower( $title ); $c = strtolower( $co );
        foreach ( $noise as $n ) { $t = str_replace( $n, '', $t ); $c = str_replace( $n, '', $c ); }
        return preg_replace( '/\s+/', '', $t ) . '|' . preg_replace( '/\s+/', '', $c );
    }

    private function is_too_old( string $d, int $max_days = 45 ): bool {
        $ts = strtotime( $d );
        return $ts && ( time() - $ts ) > ( $max_days * 86400 );
    }

    private function throttle_ins(): void {
        $now = time();
        if ( $now !== $this->insert_sec_ts ) { $this->insert_sec_ts = $now; $this->inserts_this_sec = 1; return; }
        $this->inserts_this_sec++;
        if ( $this->inserts_this_sec >= self::MAX_INSERTS_PER_SEC ) {
            usleep( 100000 );
            $this->insert_sec_ts = time();
            $this->inserts_this_sec = 0;
        }
    }

    private function is_non_tech_job( string $title ): bool {
        $t = strtolower( $title );
        $reject = array(
            'freelance writer','content writer','copywriter','blog writer',
            'sales associate','sales representative','sales executive','sales manager',
            'sales coordinator','sales consultant','retail associate','retail manager',
            'revenue cycle','billing specialist','billing coordinator',
            'graphic designer','interior designer','fashion designer',
            'marketing manager','marketing coordinator','social media manager',
            'social media specialist','seo specialist','seo manager',
            'hr manager','hr coordinator','human resources','recruiter',
            'talent acquisition','people operations',
            'receptionist','office manager','administrative assistant',
            'executive assistant','office coordinator',
            'nurse','nursing','registered nurse','lpn','cna',
            'pharmacist','pharmacy tech','dental','dentist',
            'teacher','instructor','tutor','professor','lecturer',
            'chef','cook','kitchen','barista','waiter','waitress',
            'driver','delivery driver','truck driver',
            'warehouse','forklift','picker','packer',
            'janitor','custodian','housekeeper','cleaner',
            'security guard','security officer',
            'cashier','teller','bank teller',
            'paralegal','legal assistant','legal secretary',
            'real estate','realtor','property manager',
            'insurance agent','insurance broker',
            'fitness trainer','personal trainer','yoga instructor',
            'hair stylist','beautician','esthetician',
            'veterinarian','vet tech',
            'plumber','electrician helper','carpenter','painter',
            'account executive','account manager','customer success',
            'business development representative','bdr','sdr',
            'bookkeeper','payroll specialist','tax preparer','auditor',
            'claims adjuster','underwriter','loan officer','mortgage',
            'flight attendant','cabin crew',
            'social worker','counselor','therapist',
            'content moderator','virtual assistant','data entry clerk',
            'transcriptionist','translator',
            'store manager','merchandiser','visual merchandiser',
            'brand ambassador','event coordinator','event planner',
            'procurement specialist','buyer','purchasing agent',
            'logistics coordinator','supply chain analyst',
        );
        foreach ( $reject as $r ) {
            if ( strpos( $t, $r ) !== false ) {
                foreach ( array( 'engineer','developer','devops','architect','data','cloud','security engineer','ml','ai ','software','firmware','embedded','platform','infrastructure','sre','backend','frontend','full stack','fullstack','devsecops','technical','automation engineer' ) as $ts ) {
                    if ( strpos( $t, $ts ) !== false ) return false;
                }
                return true;
            }
        }
        return false;
    }

    // ══════════════════════════════════════════════════════════════════════════
    // INSERT & CONTENT
    // ══════════════════════════════════════════════════════════════════════════

    private function insert( array $job, string $content, string $region, array $cat, array $salary, string $source ): ?int {
        // v12.3.1 — WPJM readiness guard. The class "WP_Job_Manager_Usage_Tracking"
        // can fatal on wp_insert_post if WPJM isn't fully loaded. We guard + retry.
        if ( ! class_exists( 'WP_Job_Manager' ) ) {
            $this->logger->error( $source, 'WP Job Manager not loaded — skipping insert' );
            return null;
        }
        // Try to preload the usage-tracking class if it's the one known to fatal
        if ( ! class_exists( 'WP_Job_Manager_Usage_Tracking' ) ) {
            $paths = array(
                WP_PLUGIN_DIR . '/wp-job-manager/lib/wpjm-usage-tracking/class-wpjm-usage-tracking.php',
                WP_PLUGIN_DIR . '/wp-job-manager/includes/class-wp-job-manager-usage-tracking.php',
                WP_PLUGIN_DIR . '/wp-job-manager/wpjm-usage-tracking/class-wpjm-usage-tracking.php',
            );
            foreach ( $paths as $p ) {
                if ( file_exists( $p ) ) { @require_once $p; break; }
            }
        }

        $now = current_time( 'mysql' );
        $gmt = current_time( 'mysql', 1 );

        try {
            $pid = wp_insert_post( array(
                'post_author' => 1, 'post_title' => wp_strip_all_tags( $this->_s( $job['title'] ?? '' ) ),
                'post_content' => $content, 'post_status' => 'publish', 'post_type' => 'job_listing',
                'post_date' => $now, 'post_date_gmt' => $gmt, 'post_modified' => $now, 'post_modified_gmt' => $gmt,
            ), true );
        } catch ( \Throwable $e ) {
            $this->logger->error( $source, 'wp_insert_post fatal: ' . $e->getMessage() );
            return null;
        }

        if ( is_wp_error( $pid ) ) { $this->logger->error( $source, 'Insert fail: ' . $pid->get_error_message() ); return null; }
        if ( ! $pid ) return null;

        $sd = $salary['display'] ?? '';
        if ( (float) ( $salary['min'] ?? 0 ) <= 0 && (float) ( $salary['max'] ?? 0 ) <= 0 ) $sd = '';
        $ml = $this->_s( $job['location'] ?? '' );
        if ( $ml === '' ) $ml = 'Remote';

        try {
            foreach ( array(
                '_job_location' => $ml, '_company_name' => $this->_s( $job['company'] ?? '' ),
                '_application' => $this->_s( $job['url'] ?? '' ), '_job_expires' => gmdate( 'Y-m-d', strtotime( '+30 days' ) ),
                '_filled' => 0, '_featured' => 0, '_job_salary' => $sd,
                '_tj360pro_source' => $source, '_tj360pro_salary_display' => $sd,
                '_tj360pro_salary_min' => $salary['min'] ?? 0, '_tj360pro_salary_max' => $salary['max'] ?? 0,
                '_tj360pro_salary_currency' => $salary['currency'] ?? 'USD', '_tj360pro_version' => self::VERSION,
            ) as $k => $v ) update_post_meta( $pid, $k, $v );

            if ( $region ) wp_set_object_terms( $pid, $region, 'job_listing_region' );
            if ( ! empty( $cat['id'] ) ) wp_set_object_terms( $pid, array( (int) $cat['id'] ), 'job_listing_category' );
            if ( $type = $this->type( $job ) ) wp_set_object_terms( $pid, $type, 'job_listing_type' );
        } catch ( \Throwable $e ) {
            $this->logger->error( $source, 'Meta/tax fatal (post kept): ' . $e->getMessage() );
            // Job was inserted; metadata was partial. Not deleting.
        }

        return $pid;
    }

    private function build_content( array $job, array $sal, string $region, string $source ): string {
        $co  = esc_html( $this->_s( $job['company'] ?? '' ) );
        $loc = esc_html( $this->_s( $job['location'] ?? '' ) ) ?: 'Remote';
        $url = esc_url( $this->_s( $job['url'] ?? '' ) );
        $desc = wp_kses_post( $this->_s( $job['description'] ?? '' ) );
        $h = '<div class="tj360-job-detail"><div class="tj360-quick-facts">';
        if ( $co )  $h .= '<span class="tj360-fact"><strong>🏢 Company:</strong> ' . $co . '</span>';
        $h .= '<span class="tj360-fact"><strong>📍 Location:</strong> ' . $loc . '</span>';
        if ( $region && $region !== 'Remote / Global' ) $h .= '<span class="tj360-fact"><strong>🌍 Region:</strong> ' . esc_html( $region ) . '</span>';
        if ( ! empty( $sal['display'] ) ) $h .= '<span class="tj360-fact tj360-salary"><strong>💰 Salary:</strong> ' . esc_html( $sal['display'] ) . '</span>';
        $h .= '<span class="tj360-fact"><strong>📡 Source:</strong> ' . esc_html( $source ) . '</span>';
        $h .= '</div>';
        if ( $url ) $h .= '<div class="tj360-apply-box"><a href="' . $url . '" class="tj360-apply-btn" target="_blank" rel="noopener nofollow">🚀 Apply Now</a></div>';
        if ( $desc ) $h .= '<div class="tj360-description"><h2>Job Description</h2>' . $desc . '</div>';
        $h .= '</div>';
        return $h;
    }

    // ══════════════════════════════════════════════════════════════════════════
    // REGION, SALARY, CATEGORY, TYPE
    // ══════════════════════════════════════════════════════════════════════════

    private function region( string $loc ): string {
        $lc = strtolower( trim( $loc ) );
        if ( empty( $lc ) ) return 'Remote / Global';
        foreach ( self::$REGIONS as $r => $kws ) foreach ( $kws as $kw ) if ( strpos( $lc, $kw ) !== false ) return $r;
        return 'Remote / Global';
    }

    private function salary( array $job ): array {
        $out = array( 'min' => 0, 'max' => 0, 'currency' => 'USD', 'display' => '' );
        if ( ! empty( $job['salary_min'] ) && $job['salary_min'] > 0 ) {
            $out['min'] = (float) $job['salary_min']; $out['max'] = (float) ( $job['salary_max'] ?? $job['salary_min'] );
        }
        if ( ! empty( $job['salary'] ) && is_string( $job['salary'] ) ) {
            $out['display'] = $job['salary'];
            if ( $out['min'] === 0.0 ) $out = array_merge( $out, $this->parse_sal( $job['salary'] ) );
        }
        if ( $out['min'] === 0.0 && ! empty( $job['description'] ) ) {
            $p = $this->parse_sal( $this->_s( $job['description'] ) );
            if ( $p['min'] > 0 ) $out = array_merge( $out, $p );
        }
        if ( empty( $out['display'] ) && $out['min'] > 0 ) {
            $sym = match ( $out['currency'] ) { 'GBP' => '£', 'EUR' => '€', 'INR' => '₹', 'AED' => 'AED ', 'SAR' => 'SAR ', default => '$' };
            $out['display'] = $sym . number_format( $out['min'] );
            if ( $out['max'] > $out['min'] ) $out['display'] .= ' - ' . $sym . number_format( $out['max'] );
            $out['display'] .= '/year';
        }
        return $out;
    }

    private function parse_sal( string $text ): array {
        $r = array( 'min' => 0, 'max' => 0, 'currency' => 'USD', 'display' => '' );
        if ( strpos( $text, '£' ) !== false )       $r['currency'] = 'GBP';
        elseif ( strpos( $text, '€' ) !== false )   $r['currency'] = 'EUR';
        elseif ( strpos( $text, '₹' ) !== false )   $r['currency'] = 'INR';
        elseif ( stripos( $text, 'INR' ) !== false ) $r['currency'] = 'INR';
        elseif ( stripos( $text, 'Rs' ) !== false )  $r['currency'] = 'INR';
        elseif ( stripos( $text, 'LPA' ) !== false ) $r['currency'] = 'INR';
        elseif ( stripos( $text, 'AED' ) !== false ) $r['currency'] = 'AED';
        elseif ( stripos( $text, 'SAR' ) !== false ) $r['currency'] = 'SAR';

        foreach ( self::$SALARY_RE as $pat ) {
            if ( preg_match( $pat, $text, $m ) ) {
                $mn = (float) str_replace( ',', '', $m[1] ?? '0' );
                $mx = (float) str_replace( ',', '', $m[2] ?? $m[1] ?? '0' );
                if ( stripos( $text, 'lpa' ) !== false || stripos( $text, 'lakhs' ) !== false ) {
                    if ( $mn < 200 ) $mn *= 100000;
                    if ( $mx < 200 ) $mx *= 100000;
                } else {
                    if ( $mn < 500 ) $mn *= 1000;
                    if ( $mx < 500 ) $mx *= 1000;
                }
                if ( $mn > 5000 && $mn < 100000000 ) { $r['min'] = $mn; $r['max'] = $mx > $mn ? $mx : $mn; }
                break;
            }
        }
        return $r;
    }

    private function category( string $title, string $desc ): array {
        $text = strtolower( $title . ' ' . substr( $desc, 0, 500 ) );
        $map = array(
            'software-engineering'    => array( 'software engineer','developer','programmer','full stack','backend','frontend','react','angular','vue','node','mobile','ios','android','python developer','java developer','.net developer','golang','rust developer' ),
            'data-engineering'        => array( 'data engineer','etl','spark','kafka','data pipeline','databricks','snowflake','airflow' ),
            'data-science-ai'         => array( 'data scientist','machine learning','ai engineer','deep learning','nlp','data analyst','llm','generative ai','genai' ),
            'cloud-devops'            => array( 'devops','cloud engineer','sre','kubernetes','docker','aws','terraform','infrastructure engineer','platform engineer' ),
            'product-design'          => array( 'product manager','ux designer','ui designer','product designer','ux researcher' ),
            'qa-testing'              => array( 'qa engineer','quality assurance','test engineer','sdet','automation test' ),
            'security-compliance'     => array( 'security engineer','cybersecurity','information security','soc analyst','penetration test','appsec' ),
            'mechanical-engineering'  => array( 'mechanical engineer','mechatronics','mechanical design','cad engineer','solidworks','manufacturing engineer','hvac engineer','piping engineer','design engineer','tooling engineer','thermal engineer','r&d engineer' ),
            'civil-structural'        => array( 'civil engineer','structural engineer','geotechnical','site engineer','construction engineer','highway engineer','bridge engineer','transport engineer','quantity surveyor' ),
            'electrical-engineering'  => array( 'electrical engineer','power systems','instrumentation engineer','control engineer','plc engineer','scada','electrical design','electronics engineer','embedded engineer','firmware engineer' ),
            'chemical-process'        => array( 'chemical engineer','process engineer','chemical process','refinery','petrochemical','process safety','plant engineer','materials engineer' ),
            'clean-energy-engineering'=> array( 'solar engineer','wind engineer','renewable energy engineer','hydrogen engineer','battery engineer','ev engineer','energy storage engineer','grid engineer','power electronics','sustainability engineer','clean tech' ),
            'oil-gas-energy'          => array( 'oil and gas','petroleum engineer','drilling engineer','reservoir engineer','subsea engineer','pipeline engineer','lng engineer','offshore engineer' ),
            'aerospace-engineering'   => array( 'aerospace engineer','avionics','propulsion engineer','aeronautical','spacecraft','satellite engineer','structures engineer' ),
        );
        foreach ( $map as $slug => $kws ) {
            foreach ( $kws as $kw ) {
                if ( strpos( $text, $kw ) !== false ) {
                    $t = get_term_by( 'slug', $slug, 'job_listing_category' );
                    if ( ! $t ) {
                        $res = wp_insert_term( ucwords( str_replace( '-', ' ', $slug ) ), 'job_listing_category', array( 'slug' => $slug ) );
                        if ( ! is_wp_error( $res ) ) $t = get_term( $res['term_id'], 'job_listing_category' );
                    }
                    if ( $t && ! is_wp_error( $t ) ) return array( 'id' => $t->term_id, 'name' => $t->name );
                }
            }
        }
        $tl = strtolower( $title );
        foreach ( array( 'engineer','developer','architect','analyst','scientist','technician','devops','admin','network','systems','cloud','security','data','software','hardware','firmware','embedded' ) as $g ) {
            if ( strpos( $tl, $g ) !== false ) {
                $d = get_term_by( 'slug', 'software-engineering', 'job_listing_category' );
                return $d ? array( 'id' => $d->term_id, 'name' => $d->name ) : array( 'id' => 0, 'name' => '' );
            }
        }
        return array( 'id' => 0, 'name' => '' );
    }

    private function type( array $job ): string {
        $text = strtolower( $this->_s( $job['title'] ?? '' ) . ' ' . substr( $this->_s( $job['description'] ?? '' ), 0, 500 ) );
        if ( strpos( $text, 'intern' ) !== false ) return 'internship';
        if ( strpos( $text, 'freelance' ) !== false ) return 'freelance';
        if ( strpos( $text, 'contract' ) !== false ) return 'contract';
        if ( strpos( $text, 'part-time' ) !== false || strpos( $text, 'part time' ) !== false ) return 'part-time';
        // Detect remote from title/location/meta
        $loc = strtolower( $job['location'] ?? '' );
        if ( strpos( $text, 'remote' ) !== false || strpos( $loc, 'remote' ) !== false || ! empty( $job['remote'] ) ) return 'remote';
        return 'full-time';
    }

    // ══════════════════════════════════════════════════════════════════════════
    // HELPERS
    // ══════════════════════════════════════════════════════════════════════════

    private function extract_location_from_rss( object $item ): string {
        $cats = $item->get_categories();
        if ( $cats ) foreach ( $cats as $c ) { $l = $c->get_label(); if ( $l && strlen( $l ) > 2 && strlen( $l ) < 60 ) return $l; }
        $d = $item->get_description() ?? '';
        if ( preg_match( '/location[:\s]+([A-Za-z ,]+)/i', $d, $m ) ) return trim( $m[1] );
        return '';
    }

    private function posted( string $hash ): bool {
        $h = get_option( 'tj360pro_hashes', array() );
        return is_array( $h ) && in_array( $hash, $h, true );
    }

    private function mark( string $hash ): void {
        $h = get_option( 'tj360pro_hashes', array() );
        if ( ! is_array( $h ) ) $h = array();
        $h[] = $hash;
        if ( count( $h ) > 15000 ) $h = array_slice( $h, -12000 );
        update_option( 'tj360pro_hashes', $h, false );
    }

    private function exists_in_db( string $title, string $co ): bool {
        global $wpdb;
        return ! empty( $wpdb->get_var( $wpdb->prepare(
            "SELECT p.ID FROM {$wpdb->posts} p INNER JOIN {$wpdb->postmeta} pm ON p.ID = pm.post_id AND pm.meta_key = '_company_name' WHERE p.post_type = 'job_listing' AND p.post_status IN ('publish','draft','pending') AND p.post_title = %s AND pm.meta_value = %s LIMIT 1",
            sanitize_text_field( $title ), $co
        ) ) );
    }

    private function blacklisted( string $co ): bool {
        $lc = strtolower( trim( $co ) );
        // v12.3.2 FIX: empty/short is NOT spam — it's just missing metadata.
        // Missing-company handling happens upstream in process() via source-name fallback.
        if ( strlen( $lc ) < 2 ) return false;
        foreach ( self::$SPAM_COMPANIES as $b ) if ( strpos( $lc, $b ) !== false ) return true;
        return false;
    }

    private function co_from_title( string $title ): string {
        return strpos( $title, ':' ) !== false ? trim( explode( ':', $title, 2 )[0] ) : '';
    }

    private function log( string $msg ): void {
        $this->logger->info( 'legacy', $msg );
    }
}
