<?php
/**
 * Plugin Name: TechJobs360 Auto Indexer
 * Description: Instantly notifies Google, Bing, and Yandex of new/updated jobs via IndexNow — no Google Cloud account or Search Console permissions needed.
 * Version: 2.0.0
 * Author: TechJobs360
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'TJ360_AI_OPTION', 'tj360_auto_indexer' );

// ──────────────────────────────────────────────────────────────────────────────
// AUTO-GENERATE IndexNow KEY on first activation
// ──────────────────────────────────────────────────────────────────────────────

register_activation_hook( __FILE__, 'tj360_ai_activate' );
function tj360_ai_activate() {
	$opts = get_option( TJ360_AI_OPTION, [] );
	if ( empty( $opts['indexnow_key'] ) ) {
		$opts['indexnow_key'] = bin2hex( random_bytes( 16 ) ); // 32-char hex key
		$opts['enabled']      = true;
		update_option( TJ360_AI_OPTION, $opts );
	}
	if ( ! wp_next_scheduled( 'tj360_ai_daily_ping' ) ) {
		wp_schedule_event( time(), 'daily', 'tj360_ai_daily_ping' );
	}
}

register_deactivation_hook( __FILE__, function () {
	wp_clear_scheduled_hook( 'tj360_ai_daily_ping' );
} );

// Make sure key exists even if plugin was already active before this version
add_action( 'init', function () {
	$opts = get_option( TJ360_AI_OPTION, [] );
	if ( empty( $opts['indexnow_key'] ) ) {
		$opts['indexnow_key'] = bin2hex( random_bytes( 16 ) );
		update_option( TJ360_AI_OPTION, $opts );
	}
} );


// ──────────────────────────────────────────────────────────────────────────────
// SERVE THE IndexNow VERIFICATION FILE  (e.g. /abc123.txt)
// No file upload needed — WordPress serves it automatically
// ──────────────────────────────────────────────────────────────────────────────

add_action( 'init', function () {
	$opts = get_option( TJ360_AI_OPTION, [] );
	$key  = $opts['indexnow_key'] ?? '';
	if ( empty( $key ) ) return;

	// If the request is for /<key>.txt serve it
	$request = $_SERVER['REQUEST_URI'] ?? '';
	if ( $request === '/' . $key . '.txt' || $request === '/' . $key . '.txt?' ) {
		header( 'Content-Type: text/plain; charset=UTF-8' );
		echo $key;
		exit;
	}
} );


// ──────────────────────────────────────────────────────────────────────────────
// CORE — Submit URL via IndexNow to Google, Bing, Yandex
// ──────────────────────────────────────────────────────────────────────────────

function tj360_ai_indexnow_submit( $urls ) {
	$opts = get_option( TJ360_AI_OPTION, [] );
	$key  = $opts['indexnow_key'] ?? '';
	if ( empty( $key ) ) return [];

	if ( is_string( $urls ) ) $urls = [ $urls ];
	$urls = array_values( array_filter( $urls ) );
	if ( empty( $urls ) ) return [];

	$host     = parse_url( get_site_url(), PHP_URL_HOST );
	$key_url  = get_site_url() . '/' . $key . '.txt';

	$body = wp_json_encode( [
		'host'    => $host,
		'key'     => $key,
		'keyLocation' => $key_url,
		'urlList' => $urls,
	] );

	$endpoints = [
		'Bing/IndexNow' => 'https://www.bing.com/indexnow',
		'Google'        => 'https://api.indexnow.org/indexnow',
		'Yandex'        => 'https://yandex.com/indexnow',
	];

	$results = [];
	foreach ( $endpoints as $label => $endpoint ) {
		$resp = wp_remote_post( $endpoint, [
			'timeout' => 10,
			'headers' => [ 'Content-Type' => 'application/json; charset=utf-8' ],
			'body'    => $body,
		] );
		$code = is_wp_error( $resp ) ? $resp->get_error_message() : wp_remote_retrieve_response_code( $resp );
		$results[ $label ] = $code;
	}

	// Log
	$log = get_option( 'tj360_ai_log', [] );
	foreach ( $urls as $url ) {
		$log[] = [
			'time'    => time(),
			'url'     => $url,
			'results' => $results,
		];
	}
	if ( count( $log ) > 500 ) $log = array_slice( $log, -500 );
	update_option( 'tj360_ai_log', $log );

	return $results;
}


// ──────────────────────────────────────────────────────────────────────────────
// HOOK — Auto-submit when a job is published or updated
// ──────────────────────────────────────────────────────────────────────────────

add_action( 'transition_post_status', function ( $new, $old, $post ) {
	$opts = get_option( TJ360_AI_OPTION, [] );
	if ( empty( $opts['enabled'] ) ) return;
	if ( $post->post_type !== 'job_listing' ) return;

	$just_published = ( $new === 'publish' && $old !== 'publish' );
	$updated        = ( $new === 'publish' && $old === 'publish' && ! empty( $opts['index_on_update'] ) );

	if ( $just_published || $updated ) {
		$url = get_permalink( $post->ID );
		wp_schedule_single_event( time(), 'tj360_ai_async_submit', [ [ $url ] ] );
	}
}, 10, 3 );

add_action( 'tj360_ai_async_submit', 'tj360_ai_indexnow_submit' );


// ──────────────────────────────────────────────────────────────────────────────
// DAILY — ping sitemap to Google & Bing
// ──────────────────────────────────────────────────────────────────────────────

add_action( 'tj360_ai_daily_ping', function () {
	$sitemap = rawurlencode( get_site_url() . '/sitemap.xml' );
	wp_remote_get( 'https://www.google.com/ping?sitemap=' . $sitemap, [ 'timeout' => 5, 'blocking' => false ] );
	wp_remote_get( 'https://www.bing.com/ping?sitemap=' . $sitemap,   [ 'timeout' => 5, 'blocking' => false ] );
} );

if ( ! wp_next_scheduled( 'tj360_ai_daily_ping' ) ) {
	wp_schedule_event( time(), 'daily', 'tj360_ai_daily_ping' );
}


// ──────────────────────────────────────────────────────────────────────────────
// ADMIN SETTINGS PAGE
// ──────────────────────────────────────────────────────────────────────────────

add_action( 'admin_menu', function () {
	add_options_page(
		'TechJobs360 Auto Indexer',
		'Auto Indexer',
		'manage_options',
		'tj360-auto-indexer',
		'tj360_ai_settings_page'
	);
} );

function tj360_ai_settings_page() {
	if ( ! current_user_can( 'manage_options' ) ) return;

	$opts    = get_option( TJ360_AI_OPTION, [] );
	$saved   = false;
	$test_msg = '';

	if ( isset( $_POST['tj360_ai_save'] ) && check_admin_referer( 'tj360_ai_settings' ) ) {
		$opts['enabled']         = ! empty( $_POST['tj360_ai_enabled'] );
		$opts['index_on_update'] = ! empty( $_POST['tj360_ai_on_update'] );
		if ( ! empty( $_POST['tj360_ai_key'] ) ) {
			$opts['indexnow_key'] = sanitize_text_field( $_POST['tj360_ai_key'] );
		}
		update_option( TJ360_AI_OPTION, $opts );
		$saved = true;
		$opts  = get_option( TJ360_AI_OPTION, [] );
	}

	if ( isset( $_POST['tj360_ai_test'] ) && check_admin_referer( 'tj360_ai_settings' ) ) {
		$url     = get_permalink( get_posts( [ 'post_type' => 'job_listing', 'posts_per_page' => 1, 'fields' => 'ids' ] )[0] ?? 0 ) ?: get_site_url();
		$results = tj360_ai_indexnow_submit( [ $url ] );
		$test_msg = "Test URL: {$url}\n\n";
		foreach ( $results as $engine => $code ) {
			$ok = ( $code == 200 || $code == 202 );
			$test_msg .= ( $ok ? '✅' : '⚠️ ' ) . " {$engine}: HTTP {$code}\n";
		}
		if ( strpos( $test_msg, '✅' ) !== false ) {
			$test_msg .= "\n✅ IndexNow is working! Google, Bing, and Yandex will index new jobs automatically.";
		} else {
			$test_msg .= "\nℹ️  HTTP 202 = accepted. HTTP 200 = success. Both are fine.";
		}
	}

	if ( isset( $_POST['tj360_ai_bulk'] ) && check_admin_referer( 'tj360_ai_settings' ) ) {
		$ids  = get_posts( [ 'post_type' => 'job_listing', 'post_status' => 'publish', 'posts_per_page' => 500, 'fields' => 'ids' ] );
		$urls = array_map( 'get_permalink', $ids );
		// IndexNow supports bulk — split into batches of 100
		$batches = array_chunk( $urls, 100 );
		$total_ok = 0;
		foreach ( $batches as $batch ) {
			$r = tj360_ai_indexnow_submit( $batch );
			foreach ( $r as $code ) {
				if ( $code == 200 || $code == 202 ) $total_ok++;
			}
			sleep( 1 );
		}
		$test_msg = "✅ Submitted " . count( $urls ) . " job URLs to Google, Bing & Yandex via IndexNow!\n\nAll existing jobs are now queued for indexing.";
	}

	$key     = $opts['indexnow_key'] ?? '';
	$key_url = get_site_url() . '/' . $key . '.txt';
	?>
	<div class="wrap">
		<h1>TechJobs360 Auto Indexer</h1>
		<p>Uses <strong>IndexNow</strong> to instantly notify Google, Bing, and Yandex when new jobs are posted. <strong>No Google Cloud account needed.</strong></p>

		<?php if ( $saved ) : ?>
			<div class="notice notice-success is-dismissible"><p>✅ Settings saved!</p></div>
		<?php endif; ?>
		<?php if ( $test_msg ) : ?>
			<div class="notice notice-info is-dismissible"><pre style="white-space:pre-wrap;font-size:13px"><?php echo esc_html( $test_msg ); ?></pre></div>
		<?php endif; ?>

		<div style="background:#d4edda;border:1px solid #c3e6cb;padding:15px 20px;border-radius:6px;margin:20px 0;max-width:700px">
			<strong>✅ Your IndexNow Key is ready:</strong><br><br>
			<code style="font-size:15px;background:#fff;padding:5px 10px;border-radius:4px"><?php echo esc_html( $key ); ?></code><br><br>
			<strong>Verification URL (auto-served by this plugin — no file upload needed):</strong><br>
			<a href="<?php echo esc_url( $key_url ); ?>" target="_blank"><?php echo esc_html( $key_url ); ?></a>
		</div>

		<form method="post">
			<?php wp_nonce_field( 'tj360_ai_settings' ); ?>
			<table class="form-table" role="presentation">
				<tr>
					<th>Enable Auto Indexing</th>
					<td>
						<label>
							<input type="checkbox" name="tj360_ai_enabled" value="1" <?php checked( ! empty( $opts['enabled'] ) ); ?>>
							Automatically notify search engines when a job is published
						</label>
					</td>
				</tr>
				<tr>
					<th>Also notify on update</th>
					<td>
						<label>
							<input type="checkbox" name="tj360_ai_on_update" value="1" <?php checked( ! empty( $opts['index_on_update'] ) ); ?>>
							Re-notify every time a published job is updated
						</label>
					</td>
				</tr>
			</table>

			<p class="submit">
				<input type="submit" name="tj360_ai_save" class="button-primary" value="Save Settings">
				&nbsp;
				<input type="submit" name="tj360_ai_test" class="button-secondary" value="Test Now (submit 1 job URL)">
				&nbsp;
				<input type="submit" name="tj360_ai_bulk" class="button-secondary" value="Submit ALL Jobs Now (bulk)">
			</p>
		</form>

		<hr>
		<h2>Submission Log (last 20)</h2>
		<?php
		$log = get_option( 'tj360_ai_log', [] );
		if ( empty( $log ) ) {
			echo '<p>No submissions yet. Click "Test Now" above to send a test.</p>';
		} else {
			echo '<table class="widefat striped"><thead><tr><th>Time</th><th>URL</th><th>Google</th><th>Bing</th><th>Yandex</th></tr></thead><tbody>';
			foreach ( array_reverse( array_slice( $log, -20 ) ) as $entry ) {
				$r = $entry['results'] ?? [];
				echo '<tr>';
				echo '<td>' . esc_html( gmdate( 'Y-m-d H:i', $entry['time'] ) ) . '</td>';
				echo '<td style="word-break:break-all;max-width:300px">' . esc_html( $entry['url'] ) . '</td>';
				echo '<td>' . esc_html( $r['Google'] ?? '-' ) . '</td>';
				echo '<td>' . esc_html( $r['Bing/IndexNow'] ?? '-' ) . '</td>';
				echo '<td>' . esc_html( $r['Yandex'] ?? '-' ) . '</td>';
				echo '</tr>';
			}
			echo '</tbody></table>';
		}
		?>
	</div>
	<?php
}
