<?php
/**
 * TJ360 - Razorpay paid job plans
 *
 * Arun asked (16 Dec 2026) for Razorpay payments for paid job posts, with USD for employers
 * outside India. Launch prices he chose: Featured ₹499 / US$9 (30 days), Hiring pack
 * ₹1,199 / US$24 (3 featured jobs, 30 days each). Free stays free.
 *
 * Free, no plugin: Razorpay Payment Links API + a webhook back to the site.
 * - Arun types his own keys at Settings > TJ360 Razorpay (never in chat). Use TEST keys first.
 * - The plan picker shows on the Submit a Job form only when "Turn on paid plans" is ticked there.
 * - After a paid job is submitted, the employer goes to Razorpay's own checkout.
 * - When Razorpay reports the link paid (webhook, signature checked), the job is featured for
 *   30 days. It goes live by itself only if it passed every submission check; otherwise it waits
 *   for Arun with a note that it is paid.
 * - A Hiring pack payment leaves 2 more featured posts for the same email domain, used on its
 *   next jobs within 90 days.
 * - A daily job ends featuring when the 30 days are up.
 *
 * Needs the snippet "TJ360 - employer job submission checks". Undo: switch this snippet off.
 */

if ( ! defined( 'ABSPATH' ) ) { return; }

function tj360_rzp_plans() {
	return array(
		'featured' => array( 'label' => 'Featured post', 'INR' => 49900, 'USD' => 900, 'posts' => 1 ),
		'pack'     => array( 'label' => 'Hiring pack (3 featured jobs)', 'INR' => 119900, 'USD' => 2400, 'posts' => 3 ),
	);
}

function tj360_rzp_ready() {
	return get_option( 'tj360_rzp_key_id' ) && get_option( 'tj360_rzp_key_secret' ) && get_option( 'tj360_rzp_webhook_secret' );
}

function tj360_rzp_on() {
	return tj360_rzp_ready() && '1' === get_option( 'tj360_rzp_enabled', '0' );
}

function tj360_rzp_domain( $email ) {
	return strtolower( (string) substr( strrchr( (string) $email, '@' ), 1 ) );
}

function tj360_rzp_credits( $domain ) {
	$all = get_option( 'tj360_rzp_credits', array() );
	$c   = isset( $all[ $domain ] ) ? $all[ $domain ] : array( 'n' => 0, 'until' => 0 );
	return ( $c['until'] > time() ) ? (int) $c['n'] : 0;
}

/* ---------- Settings page (Arun types the keys himself) ---------- */

add_action( 'admin_menu', function () {
	add_options_page( 'TJ360 Razorpay', 'TJ360 Razorpay', 'manage_options', 'tj360-razorpay', 'tj360_rzp_settings_page' );
} );

function tj360_rzp_settings_page() {
	if ( ! current_user_can( 'manage_options' ) ) { return; }
	if ( isset( $_POST['tj360_rzp_save'] ) && check_admin_referer( 'tj360_rzp' ) ) {
		update_option( 'tj360_rzp_key_id', sanitize_text_field( wp_unslash( $_POST['key_id'] ?? '' ) ), false );
		if ( ! empty( $_POST['key_secret'] ) ) {
			update_option( 'tj360_rzp_key_secret', sanitize_text_field( wp_unslash( $_POST['key_secret'] ) ), false );
		}
		if ( ! empty( $_POST['webhook_secret'] ) ) {
			update_option( 'tj360_rzp_webhook_secret', sanitize_text_field( wp_unslash( $_POST['webhook_secret'] ) ), false );
		}
		update_option( 'tj360_rzp_enabled', empty( $_POST['enabled'] ) ? '0' : '1', false );
		echo '<div class="notice notice-success"><p>Saved.</p></div>';
	}
	$kid  = (string) get_option( 'tj360_rzp_key_id' );
	$mode = 0 === strpos( $kid, 'rzp_live_' ) ? 'LIVE' : ( 0 === strpos( $kid, 'rzp_test_' ) ? 'TEST' : 'not set' );
	echo '<div class="wrap"><h1>TJ360 Razorpay</h1>';
	echo '<p>Mode from your Key ID: <strong>' . esc_html( $mode ) . '</strong>. Use test keys first, then switch to live keys once a test payment works.</p>';
	echo '<p>Webhook URL to add in Razorpay (Accounts &amp; Settings &gt; Webhooks), event <code>payment_link.paid</code>:<br><code>' . esc_html( rest_url( 'tj360/v1/razorpay' ) ) . '</code></p>';
	echo '<form method="post">';
	wp_nonce_field( 'tj360_rzp' );
	echo '<table class="form-table"><tr><th>Key ID</th><td><input type="text" name="key_id" value="' . esc_attr( $kid ) . '" class="regular-text" autocomplete="off"></td></tr>';
	echo '<tr><th>Key Secret</th><td><input type="password" name="key_secret" value="" class="regular-text" autocomplete="new-password" placeholder="' . ( get_option( 'tj360_rzp_key_secret' ) ? 'saved (type to replace)' : '' ) . '"></td></tr>';
	echo '<tr><th>Webhook Secret</th><td><input type="password" name="webhook_secret" value="" class="regular-text" autocomplete="new-password" placeholder="' . ( get_option( 'tj360_rzp_webhook_secret' ) ? 'saved (type to replace)' : '' ) . '"></td></tr>';
	echo '<tr><th>Turn on paid plans</th><td><label><input type="checkbox" name="enabled" value="1" ' . checked( '1', get_option( 'tj360_rzp_enabled', '0' ), false ) . '> Show Featured and Hiring pack on the Submit a Job form</label></td></tr></table>';
	echo '<p><button class="button button-primary" name="tj360_rzp_save" value="1">Save</button></p></form></div>';
}

/* ---------- Plan picker on the form ---------- */

add_filter( 'submit_job_form_fields', function ( $fields ) {
	if ( ! tj360_rzp_on() ) { return $fields; }
	$fields['job']['tj360_plan'] = array(
		'label'    => 'Plan',
		'type'     => 'select',
		'required' => true,
		'options'  => array(
			'free'     => 'Free listing (₹0)',
			'featured' => 'Featured post, 30 days (₹499 or US$9)',
			'pack'     => 'Hiring pack, 3 featured jobs (₹1,199 or US$24)',
		),
		'default'  => 'free',
		'priority' => 0.2,
	);
	$fields['job']['tj360_currency'] = array(
		'label'       => 'Pay in',
		'type'        => 'select',
		'required'    => false,
		'options'     => array( 'INR' => 'Indian rupees (UPI, cards, net banking)', 'USD' => 'US dollars (international cards)' ),
		'default'     => 'INR',
		'description' => 'Only for a paid plan.',
		'priority'    => 0.3,
	);
	return $fields;
}, 30 );

/* ---------- After the employer confirms: free credit, or send to Razorpay ---------- */

add_action( 'job_manager_job_submitted', function ( $job_id ) {
	if ( ! tj360_rzp_on() ) { return; }
	$plan  = (string) get_post_meta( $job_id, '_tj360_plan', true );
	$plans = tj360_rzp_plans();
	if ( ! isset( $plans[ $plan ] ) ) { return; }
	$email  = (string) get_post_meta( $job_id, '_contact_email', true );
	$domain = tj360_rzp_domain( $email );

	// A Hiring pack bought earlier by the same company covers this job.
	if ( $domain && tj360_rzp_credits( $domain ) > 0 ) {
		$all = get_option( 'tj360_rzp_credits', array() );
		$all[ $domain ]['n'] = (int) $all[ $domain ]['n'] - 1;
		update_option( 'tj360_rzp_credits', $all, false );
		tj360_rzp_mark_paid( $job_id, 'pack credit', '' );
		return;
	}

	$cur    = 'USD' === get_post_meta( $job_id, '_tj360_currency', true ) ? 'USD' : 'INR';
	$amount = $plans[ $plan ][ $cur ];
	$body   = array(
		'amount'          => $amount,
		'currency'        => $cur,
		'description'     => 'TechJobs360 ' . $plans[ $plan ]['label'] . ': ' . get_the_title( $job_id ),
		'reference_id'    => 'tj360-job-' . $job_id . '-' . time(),
		'customer'        => array( 'email' => $email, 'name' => (string) get_post_meta( $job_id, '_company_name', true ) ),
		'notify'          => array( 'email' => true ),
		'callback_url'    => add_query_arg( array( 'tj360_paid' => $job_id ), home_url( '/post-a-job/' ) ),
		'callback_method' => 'get',
		'notes'           => array( 'job_id' => (string) $job_id, 'plan' => $plan ),
	);
	$r = wp_remote_post( 'https://api.razorpay.com/v1/payment_links', array(
		'timeout' => 20,
		'headers' => array(
			'Authorization' => 'Basic ' . base64_encode( get_option( 'tj360_rzp_key_id' ) . ':' . get_option( 'tj360_rzp_key_secret' ) ),
			'Content-Type'  => 'application/json',
		),
		'body'    => wp_json_encode( $body ),
	) );
	$res = is_wp_error( $r ) ? array() : json_decode( wp_remote_retrieve_body( $r ), true );
	if ( empty( $res['short_url'] ) ) {
		update_post_meta( $job_id, '_tj360_pay_error', is_wp_error( $r ) ? $r->get_error_message() : substr( wp_remote_retrieve_body( $r ), 0, 300 ) );
		wp_mail( get_option( 'admin_email' ), 'Payment link failed for job ' . $job_id, 'Razorpay did not return a payment link for "' . get_the_title( $job_id ) . '". The job is waiting for review.' );
		return;
	}
	update_post_meta( $job_id, '_tj360_pay_link', $res['id'] );
	update_post_meta( $job_id, '_tj360_pay_url', esc_url_raw( $res['short_url'] ) );
	update_post_meta( $job_id, '_tj360_pay_amount', $cur . ' ' . number_format( $amount / 100, 2 ) );
	wp_redirect( esc_url_raw( $res['short_url'] ) );
	exit;
}, 30 );

// Message after Razorpay sends the employer back.
add_filter( 'the_content', function ( $c ) {
	if ( empty( $_GET['tj360_paid'] ) || ! is_page( 'post-a-job' ) ) { return $c; }
	return '<div style="max-width:960px;margin:0 auto 24px;padding:16px 20px;border:1px solid #b6d4f5;background:#e8f3ff;border-radius:12px;color:#0f172a">'
		. 'Thank you. Once Razorpay confirms your payment, your job is featured for 30 days. We check every job before it goes live, and we email you if anything needs fixing.</div>' . $c;
}, 5 );

/* ---------- Webhook ---------- */

add_action( 'rest_api_init', function () {
	register_rest_route( 'tj360/v1', '/razorpay', array(
		'methods'             => 'POST',
		'permission_callback' => '__return_true',
		'callback'            => 'tj360_rzp_webhook',
	) );
} );

function tj360_rzp_webhook( WP_REST_Request $req ) {
	$secret = (string) get_option( 'tj360_rzp_webhook_secret' );
	$raw    = $req->get_body();
	$sig    = (string) $req->get_header( 'x_razorpay_signature' );
	if ( ! $secret || ! $sig || ! hash_equals( hash_hmac( 'sha256', $raw, $secret ), $sig ) ) {
		return new WP_REST_Response( array( 'ok' => false ), 401 );
	}
	$ev = json_decode( $raw, true );
	if ( ( $ev['event'] ?? '' ) !== 'payment_link.paid' ) {
		return new WP_REST_Response( array( 'ok' => true, 'ignored' => true ), 200 );
	}
	$link   = $ev['payload']['payment_link']['entity'] ?? array();
	$job_id = (int) ( $link['notes']['job_id'] ?? 0 );
	if ( ! $job_id || get_post_type( $job_id ) !== 'job_listing' || get_post_meta( $job_id, '_tj360_pay_link', true ) !== ( $link['id'] ?? '' ) ) {
		return new WP_REST_Response( array( 'ok' => false, 'why' => 'unknown link' ), 200 );
	}
	if ( get_post_meta( $job_id, '_tj360_paid', true ) ) {
		return new WP_REST_Response( array( 'ok' => true, 'already' => true ), 200 );
	}
	$pay_id = (string) ( $ev['payload']['payment']['entity']['id'] ?? '' );
	tj360_rzp_mark_paid( $job_id, 'Razorpay ' . get_post_meta( $job_id, '_tj360_pay_amount', true ), $pay_id );
	if ( 'pack' === ( $link['notes']['plan'] ?? '' ) ) {
		$domain = tj360_rzp_domain( get_post_meta( $job_id, '_contact_email', true ) );
		if ( $domain ) {
			$all            = get_option( 'tj360_rzp_credits', array() );
			$all[ $domain ] = array( 'n' => 2, 'until' => time() + 90 * DAY_IN_SECONDS );
			update_option( 'tj360_rzp_credits', $all, false );
		}
	}
	return new WP_REST_Response( array( 'ok' => true ), 200 );
}

function tj360_rzp_mark_paid( $job_id, $how, $pay_id ) {
	update_post_meta( $job_id, '_tj360_paid', $how );
	if ( $pay_id ) { update_post_meta( $job_id, '_tj360_pay_id', $pay_id ); }
	update_post_meta( $job_id, '_featured', 1 );
	update_post_meta( $job_id, '_tj360_featured_until', time() + 30 * DAY_IN_SECONDS );
	wp_update_post( array( 'ID' => $job_id, 'menu_order' => -1 ) );
	$passed = '1' === get_post_meta( $job_id, '_tj360_checks_passed', true );
	if ( $passed && 'publish' !== get_post_status( $job_id ) ) {
		wp_update_post( array( 'ID' => $job_id, 'post_status' => 'publish' ) );
	}
	wp_mail( get_option( 'admin_email' ), 'Paid job: ' . get_the_title( $job_id ),
		'Paid (' . $how . '): "' . get_the_title( $job_id ) . '" is featured for 30 days. '
		. ( $passed ? 'It passed every check and is now live.' : 'It did not pass every check, so it is waiting for your review.' )
		. "\n\nReview it: " . admin_url( 'post.php?post=' . $job_id . '&action=edit' ) );
}

/* ---------- End featuring after 30 days ---------- */

add_action( 'init', function () {
	if ( ! wp_next_scheduled( 'tj360_rzp_unfeature' ) ) {
		wp_schedule_event( time() + HOUR_IN_SECONDS, 'daily', 'tj360_rzp_unfeature' );
	}
} );

add_action( 'tj360_rzp_unfeature', function () {
	$q = get_posts( array(
		'post_type'   => 'job_listing',
		'post_status' => 'any',
		'numberposts' => 50,
		'fields'      => 'ids',
		'meta_query'  => array( array( 'key' => '_tj360_featured_until', 'value' => time(), 'compare' => '<', 'type' => 'NUMERIC' ) ),
	) );
	foreach ( $q as $id ) {
		update_post_meta( $id, '_featured', 0 );
		delete_post_meta( $id, '_tj360_featured_until' );
		wp_update_post( array( 'ID' => $id, 'menu_order' => 0 ) );
	}
} );

// Show payment status in the job's Submission checks box.
add_action( 'add_meta_boxes_job_listing', function ( $post ) {
	$paid = get_post_meta( $post->ID, '_tj360_paid', true );
	$plan = get_post_meta( $post->ID, '_tj360_plan', true );
	if ( ! $plan || 'free' === $plan ) { return; }
	add_meta_box( 'tj360_payment', 'Payment', function ( $post ) use ( $paid, $plan ) {
		$until = (int) get_post_meta( $post->ID, '_tj360_featured_until', true );
		echo '<p><strong>Plan:</strong> ' . esc_html( $plan ) . '</p>';
		echo '<p><strong>Paid:</strong> ' . esc_html( $paid ? $paid : 'not yet' ) . '</p>';
		if ( $until ) { echo '<p><strong>Featured until:</strong> ' . esc_html( wp_date( 'j M Y', $until ) ) . '</p>'; }
		$err = get_post_meta( $post->ID, '_tj360_pay_error', true );
		if ( $err ) { echo '<p style="color:#b42318">Payment link error: ' . esc_html( $err ) . '</p>'; }
	}, 'job_listing', 'side', 'high' );
} );
