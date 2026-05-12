<?php
/**
 * Plugin Name: TechJobs360 Auto Indexer
 * Description: Automatically submits new/updated job listings to Google Indexing API and Bing Webmaster Tools. Includes a settings page to paste your Google service-account JSON.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'TJ360_AI_VERSION', '1.0.0' );
define( 'TJ360_AI_OPTION',  'tj360_auto_indexer' );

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
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}

	$opts      = get_option( TJ360_AI_OPTION, [] );
	$saved     = false;
	$test_msg  = '';

	// ── Save settings ──────────────────────────────────────────────────────────
	if ( isset( $_POST['tj360_ai_save'] ) && check_admin_referer( 'tj360_ai_settings' ) ) {
		$opts['enabled']         = ! empty( $_POST['tj360_ai_enabled'] );
		$opts['sa_json']         = sanitize_textarea_field( $_POST['tj360_ai_sa_json'] ?? '' );
		$opts['bing_api_key']    = sanitize_text_field( $_POST['tj360_ai_bing_key'] ?? '' );
		$opts['index_on_update'] = ! empty( $_POST['tj360_ai_on_update'] );
		update_option( TJ360_AI_OPTION, $opts );
		$saved = true;
	}

	// ── Bulk submit all published jobs ─────────────────────────────────────────
	if ( isset( $_POST['tj360_ai_bulk'] ) && check_admin_referer( 'tj360_ai_settings' ) ) {
		$result   = tj360_ai_bulk_submit();
		$test_msg = $result;
	}

	// ── Test credentials ───────────────────────────────────────────────────────
	if ( isset( $_POST['tj360_ai_test'] ) && check_admin_referer( 'tj360_ai_settings' ) ) {
		$test_msg = tj360_ai_test_credentials( $opts['sa_json'] ?? '' );
	}

	$opts = get_option( TJ360_AI_OPTION, [] );
	?>
	<div class="wrap">
		<h1>TechJobs360 Auto Indexer</h1>
		<p>Automatically submits job listing URLs to <strong>Google Indexing API</strong> and <strong>Bing Webmaster Tools</strong> whenever a job is published or updated.</p>

		<?php if ( $saved ) : ?>
			<div class="notice notice-success is-dismissible"><p>Settings saved!</p></div>
		<?php endif; ?>
		<?php if ( $test_msg ) : ?>
			<div class="notice notice-info is-dismissible"><pre style="white-space:pre-wrap"><?php echo esc_html( $test_msg ); ?></pre></div>
		<?php endif; ?>

		<form method="post">
			<?php wp_nonce_field( 'tj360_ai_settings' ); ?>

			<table class="form-table" role="presentation">
				<tr>
					<th scope="row">Enable Auto Indexing</th>
					<td>
						<label>
							<input type="checkbox" name="tj360_ai_enabled" value="1" <?php checked( ! empty( $opts['enabled'] ) ); ?>>
							Submit new jobs to Google &amp; Bing automatically on publish
						</label>
					</td>
				</tr>

				<tr>
					<th scope="row">Also submit on update</th>
					<td>
						<label>
							<input type="checkbox" name="tj360_ai_on_update" value="1" <?php checked( ! empty( $opts['index_on_update'] ) ); ?>>
							Re-submit URL every time a published job is updated
						</label>
					</td>
				</tr>

				<tr>
					<th scope="row">Google Service Account JSON</th>
					<td>
						<textarea name="tj360_ai_sa_json" rows="12" cols="70" style="font-family:monospace;font-size:12px;"><?php echo esc_textarea( $opts['sa_json'] ?? '' ); ?></textarea>
						<p class="description">
							Paste the full content of your <code>service-account.json</code> file here.<br>
							Setup: <a href="https://console.cloud.google.com/" target="_blank">Google Cloud Console</a> → Enable "Web Search Indexing API" → Create Service Account → Download JSON.<br>
							Then add the service account email to <a href="https://search.google.com/search-console" target="_blank">Search Console</a> → Settings → Users and permissions → Add user (Owner).
						</p>
					</td>
				</tr>

				<tr>
					<th scope="row">Bing Webmaster API Key <span style="font-weight:normal">(optional)</span></th>
					<td>
						<input type="text" name="tj360_ai_bing_key" value="<?php echo esc_attr( $opts['bing_api_key'] ?? '' ); ?>" class="regular-text">
						<p class="description">
							Get from <a href="https://www.bing.com/webmasters/" target="_blank">Bing Webmaster Tools</a> → Settings → API Access → API Key.
						</p>
					</td>
				</tr>
			</table>

			<p class="submit">
				<input type="submit" name="tj360_ai_save" class="button-primary" value="Save Settings">
				&nbsp;
				<input type="submit" name="tj360_ai_test" class="button-secondary" value="Test Google Credentials">
				&nbsp;
				<input type="submit" name="tj360_ai_bulk" class="button-secondary" value="Submit ALL Published Jobs Now (bulk)">
			</p>
		</form>

		<hr>
		<h2>Submission Log (last 20)</h2>
		<?php
		$log = get_option( 'tj360_ai_log', [] );
		if ( empty( $log ) ) {
			echo '<p>No submissions yet.</p>';
		} else {
			echo '<table class="widefat striped"><thead><tr><th>Time</th><th>URL</th><th>Google</th><th>Bing</th></tr></thead><tbody>';
			foreach ( array_reverse( array_slice( $log, -20 ) ) as $entry ) {
				echo '<tr>';
				echo '<td>' . esc_html( gmdate( 'Y-m-d H:i', $entry['time'] ) ) . '</td>';
				echo '<td style="word-break:break-all">' . esc_html( $entry['url'] ) . '</td>';
				echo '<td>' . esc_html( $entry['google'] ) . '</td>';
				echo '<td>' . esc_html( $entry['bing'] ) . '</td>';
				echo '</tr>';
			}
			echo '</tbody></table>';
		}
		?>
	</div>
	<?php
}


// ──────────────────────────────────────────────────────────────────────────────
// CORE — Submit URL to Google Indexing API
// ──────────────────────────────────────────────────────────────────────────────

function tj360_ai_google_token( $sa_json_string ) {
	if ( empty( $sa_json_string ) ) {
		return new WP_Error( 'no_json', 'Service account JSON is empty.' );
	}

	$sa = json_decode( $sa_json_string, true );
	if ( ! $sa || empty( $sa['private_key'] ) || empty( $sa['client_email'] ) ) {
		return new WP_Error( 'bad_json', 'Invalid service account JSON.' );
	}

	// Build JWT header.payload
	$header  = base64_encode( json_encode( [ 'alg' => 'RS256', 'typ' => 'JWT' ] ) );
	$now     = time();
	$claims  = [
		'iss'   => $sa['client_email'],
		'scope' => 'https://www.googleapis.com/auth/indexing',
		'aud'   => 'https://oauth2.googleapis.com/token',
		'iat'   => $now,
		'exp'   => $now + 3600,
	];
	$payload = base64_encode( json_encode( $claims ) );
	$input   = $header . '.' . $payload;

	// Sign with private key
	$key = openssl_pkey_get_private( $sa['private_key'] );
	if ( ! $key ) {
		return new WP_Error( 'key_error', 'Could not load private key from service account JSON.' );
	}

	$signature = '';
	if ( ! openssl_sign( $input, $signature, $key, 'sha256WithRSAEncryption' ) ) {
		return new WP_Error( 'sign_error', 'Failed to sign JWT.' );
	}

	$jwt = $input . '.' . base64_encode( $signature );

	// Exchange JWT for access token
	$resp = wp_remote_post( 'https://oauth2.googleapis.com/token', [
		'timeout' => 15,
		'body'    => [
			'grant_type' => 'urn:ietf:params:oauth:grant-type:jwt-bearer',
			'assertion'  => $jwt,
		],
	] );

	if ( is_wp_error( $resp ) ) {
		return $resp;
	}

	$body = json_decode( wp_remote_retrieve_body( $resp ), true );
	if ( empty( $body['access_token'] ) ) {
		$err = $body['error_description'] ?? $body['error'] ?? 'Unknown error';
		return new WP_Error( 'token_error', 'Google token error: ' . $err );
	}

	return $body['access_token'];
}

function tj360_ai_submit_to_google( $url, $token ) {
	$resp = wp_remote_post(
		'https://indexing.googleapis.com/v3/urlNotifications:publish',
		[
			'timeout' => 15,
			'headers' => [
				'Authorization' => 'Bearer ' . $token,
				'Content-Type'  => 'application/json',
			],
			'body' => wp_json_encode( [
				'url'  => $url,
				'type' => 'URL_UPDATED',
			] ),
		]
	);

	if ( is_wp_error( $resp ) ) {
		return 'WP Error: ' . $resp->get_error_message();
	}

	$code = wp_remote_retrieve_response_code( $resp );
	return $code === 200 ? 'OK 200' : 'HTTP ' . $code . ': ' . wp_remote_retrieve_body( $resp );
}


// ──────────────────────────────────────────────────────────────────────────────
// CORE — Submit URL to Bing Webmaster Tools
// ──────────────────────────────────────────────────────────────────────────────

function tj360_ai_submit_to_bing( $url, $api_key ) {
	if ( empty( $api_key ) ) {
		return 'skipped (no key)';
	}

	$site = get_site_url();
	$resp = wp_remote_post(
		'https://ssl.bing.com/webmaster/api.svc/json/SubmitUrl?apikey=' . rawurlencode( $api_key ),
		[
			'timeout' => 15,
			'headers' => [ 'Content-Type' => 'application/json; charset=utf-8' ],
			'body'    => wp_json_encode( [ 'siteUrl' => $site, 'url' => $url ] ),
		]
	);

	if ( is_wp_error( $resp ) ) {
		return 'WP Error: ' . $resp->get_error_message();
	}

	$code = wp_remote_retrieve_response_code( $resp );
	return $code === 200 ? 'OK 200' : 'HTTP ' . $code;
}


// ──────────────────────────────────────────────────────────────────────────────
// CORE — Main submission entry point
// ──────────────────────────────────────────────────────────────────────────────

function tj360_ai_submit_url( $url ) {
	$opts    = get_option( TJ360_AI_OPTION, [] );
	$sa_json = $opts['sa_json'] ?? '';
	$bing_key = $opts['bing_api_key'] ?? '';

	$g_result = 'disabled';
	$b_result = 'disabled';

	if ( ! empty( $sa_json ) ) {
		$token = tj360_ai_google_token( $sa_json );
		if ( is_wp_error( $token ) ) {
			$g_result = 'Error: ' . $token->get_error_message();
		} else {
			$g_result = tj360_ai_submit_to_google( $url, $token );
		}
	}

	$b_result = tj360_ai_submit_to_bing( $url, $bing_key );

	// Append to log
	$log   = get_option( 'tj360_ai_log', [] );
	$log[] = [
		'time'   => time(),
		'url'    => $url,
		'google' => $g_result,
		'bing'   => $b_result,
	];
	// Keep last 500 entries
	if ( count( $log ) > 500 ) {
		$log = array_slice( $log, -500 );
	}
	update_option( 'tj360_ai_log', $log );

	return "Google: {$g_result} | Bing: {$b_result}";
}


// ──────────────────────────────────────────────────────────────────────────────
// HOOK — Auto-submit when a job is published or updated
// ──────────────────────────────────────────────────────────────────────────────

add_action( 'transition_post_status', function ( $new, $old, $post ) {
	$opts = get_option( TJ360_AI_OPTION, [] );
	if ( empty( $opts['enabled'] ) ) return;
	if ( $post->post_type !== 'job_listing' ) return;

	$just_published  = ( $new === 'publish' && $old !== 'publish' );
	$updated         = ( $new === 'publish' && $old === 'publish' && ! empty( $opts['index_on_update'] ) );

	if ( $just_published || $updated ) {
		// Run async so publish response is not delayed
		wp_schedule_single_event( time(), 'tj360_ai_async_submit', [ get_permalink( $post->ID ) ] );
	}
}, 10, 3 );

add_action( 'tj360_ai_async_submit', 'tj360_ai_submit_url' );


// ──────────────────────────────────────────────────────────────────────────────
// TEST — validate credentials return readable message
// ──────────────────────────────────────────────────────────────────────────────

function tj360_ai_test_credentials( $sa_json ) {
	if ( empty( $sa_json ) ) {
		return "❌ No service account JSON saved yet.\n\nPaste your service-account.json content in the field above.";
	}

	$token = tj360_ai_google_token( $sa_json );
	if ( is_wp_error( $token ) ) {
		return '❌ Google Auth Error: ' . $token->get_error_message()
			. "\n\nMake sure:\n"
			. "1. You pasted the full JSON from Google Cloud Console\n"
			. "2. The Indexing API is enabled for the project\n"
			. "3. The service account email is added to Search Console as Owner";
	}

	return "✅ Google credentials are valid!\n\nAccess token obtained successfully.\n"
		. "Next step: add the service account email to Search Console → Settings → Users and permissions.";
}


// ──────────────────────────────────────────────────────────────────────────────
// BULK — submit all published jobs
// ──────────────────────────────────────────────────────────────────────────────

function tj360_ai_bulk_submit() {
	$opts    = get_option( TJ360_AI_OPTION, [] );
	$sa_json = $opts['sa_json'] ?? '';
	$bing_key = $opts['bing_api_key'] ?? '';

	$jobs = get_posts( [
		'post_type'      => 'job_listing',
		'post_status'    => 'publish',
		'posts_per_page' => 200,
		'fields'         => 'ids',
	] );

	if ( empty( $jobs ) ) {
		return "No published job listings found.";
	}

	$lines   = [ "Submitting " . count( $jobs ) . " job URLs...\n" ];
	$token   = null;

	if ( ! empty( $sa_json ) ) {
		$token = tj360_ai_google_token( $sa_json );
		if ( is_wp_error( $token ) ) {
			$lines[] = '❌ Google Auth Error: ' . $token->get_error_message();
			$token   = null;
		}
	}

	$log = get_option( 'tj360_ai_log', [] );
	$ok  = 0;
	$ko  = 0;

	foreach ( $jobs as $id ) {
		$url = get_permalink( $id );
		$g   = 'disabled';
		$b   = 'disabled';

		if ( $token ) {
			$g = tj360_ai_submit_to_google( $url, $token );
		}
		$b = tj360_ai_submit_to_bing( $url, $bing_key );

		$log[] = [ 'time' => time(), 'url' => $url, 'google' => $g, 'bing' => $b ];

		if ( strpos( $g, 'OK' ) !== false || strpos( $b, 'OK' ) !== false ) {
			$ok++;
		} else {
			$ko++;
		}

		// Google Indexing API: 200 req/day quota — add small delay between requests
		usleep( 300000 ); // 0.3 s
	}

	if ( count( $log ) > 500 ) {
		$log = array_slice( $log, -500 );
	}
	update_option( 'tj360_ai_log', $log );

	$lines[] = "✅ Submitted: {$ok}";
	$lines[] = ( $ko > 0 ? "⚠️  Errors: {$ko}" : '' );
	$lines[] = "Google daily quota: 200 requests. If you have >200 jobs run again tomorrow.";

	return implode( "\n", array_filter( $lines ) );
}


// ──────────────────────────────────────────────────────────────────────────────
// CRON — submit sitemap to Google & Bing daily
// ──────────────────────────────────────────────────────────────────────────────

add_filter( 'cron_schedules', function ( $schedules ) {
	$schedules['tj360_daily'] = [
		'interval' => DAY_IN_SECONDS,
		'display'  => 'Once Daily (TechJobs360)',
	];
	return $schedules;
} );

if ( ! wp_next_scheduled( 'tj360_ai_daily_sitemap_ping' ) ) {
	wp_schedule_event( time(), 'tj360_daily', 'tj360_ai_daily_sitemap_ping' );
}

add_action( 'tj360_ai_daily_sitemap_ping', function () {
	$sitemap = rawurlencode( get_site_url() . '/sitemap.xml' );
	wp_remote_get( 'https://www.google.com/ping?sitemap=' . $sitemap, [ 'timeout' => 5, 'blocking' => false ] );
	wp_remote_get( 'https://www.bing.com/ping?sitemap=' . $sitemap,   [ 'timeout' => 5, 'blocking' => false ] );
} );


// ──────────────────────────────────────────────────────────────────────────────
// ACTIVATE / DEACTIVATE hooks
// ──────────────────────────────────────────────────────────────────────────────

register_activation_hook( __FILE__, function () {
	if ( ! wp_next_scheduled( 'tj360_ai_daily_sitemap_ping' ) ) {
		wp_schedule_event( time(), 'tj360_daily', 'tj360_ai_daily_sitemap_ping' );
	}
} );

register_deactivation_hook( __FILE__, function () {
	wp_clear_scheduled_hook( 'tj360_ai_daily_sitemap_ping' );
	wp_clear_scheduled_hook( 'tj360_ai_async_submit' );
} );
