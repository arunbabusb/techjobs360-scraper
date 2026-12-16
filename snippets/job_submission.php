<?php
/**
 * TJ360 - employer job submission checks
 *
 * Arun asked (16 Dec 2026) for free self-service job posting, live only once a job meets the
 * quality bar and comes from a real company. Free options only: WP Job Manager's own form.
 *
 * - Employers post without making an account; every new job waits as "pending" for review.
 * - Adds a required "Your work email" field.
 * - Spam guard: a hidden honeypot field and a minimum fill time (no CAPTCHA keys needed).
 * - Runs the checks below on each new job and saves the results on the job (_tj360_checks).
 * - Emails the site admin with the job, the checks and a link to review it.
 * - Auto-publish of jobs that pass every check is OFF until the option tj360_job_autopublish is "1".
 *
 * Undo: switch this snippet off.
 */

if ( ! defined( 'ABSPATH' ) ) { return; }

// Every submission waits for review, and employers don't need an account.
add_filter( 'pre_option_job_manager_submission_requires_approval', function () { return '1'; } );
add_filter( 'pre_option_job_manager_user_requires_account', function () { return '0'; } );
add_filter( 'pre_option_job_manager_user_can_edit_pending_submissions', function () { return '0'; } );
add_filter( 'pre_option_job_manager_submit_job_form_page_id', function ( $v ) {
	$p = get_page_by_path( 'submit-a-job' );
	return $p ? (string) $p->ID : $v;
} );

// The form's Terms link pointed at a page that no longer exists: use the site's Terms of Service.
add_filter( 'pre_option_job_manager_terms_and_conditions_page_id', function ( $v ) {
	$p = get_page_by_path( 'terms-of-service' );
	return $p ? (string) $p->ID : $v;
} );

// Work email field.
add_filter( 'submit_job_form_fields', function ( $fields ) {
	$fields['company']['contact_email'] = array(
		'label'       => 'Your work email',
		'type'        => 'text',
		'required'    => true,
		'placeholder' => 'you@yourcompany.com',
		'description' => 'Use your company email. We use it only to check the job and to reach you about it.',
		'priority'    => 0.5,
	);
	if ( isset( $fields['company']['company_website'] ) ) {
		$fields['company']['company_website']['required']    = true;
		$fields['company']['company_website']['placeholder'] = 'https://yourcompany.com';
	}
	return $fields;
} );

// Honeypot and fill-time fields.
add_action( 'submit_job_form_company_fields_end', function () {
	echo '<div style="position:absolute;left:-9999px;top:auto;width:1px;height:1px;overflow:hidden" aria-hidden="true">'
		. '<label>Leave this empty <input type="text" name="tj360_hp" value="" tabindex="-1" autocomplete="off"></label></div>'
		. '<input type="hidden" name="tj360_t" value="' . esc_attr( time() ) . '">';
} );

function tj360_sub_host( $url ) {
	$h = strtolower( (string) wp_parse_url( trim( (string) $url ), PHP_URL_HOST ) );
	return preg_replace( '/^www\./', '', $h );
}

function tj360_sub_base( $host ) {
	$parts = array_values( array_filter( explode( '.', strtolower( (string) $host ) ) ) );
	$n     = count( $parts );
	if ( $n <= 2 ) { return implode( '.', $parts ); }
	// co.in, com.au, co.uk and the like keep three parts.
	if ( in_array( $parts[ $n - 2 ], array( 'co', 'com', 'org', 'net', 'ac', 'gov', 'edu' ), true ) && strlen( $parts[ $n - 1 ] ) === 2 ) {
		return implode( '.', array_slice( $parts, -3 ) );
	}
	return implode( '.', array_slice( $parts, -2 ) );
}

add_filter( 'submit_job_form_validate_fields', function ( $valid, $fields, $values ) {
	if ( is_wp_error( $valid ) ) { return $valid; }
	if ( ! empty( $_POST['tj360_hp'] ) ) {
		return new WP_Error( 'tj360_spam', 'Sorry, this submission could not be accepted.' );
	}
	$t = isset( $_POST['tj360_t'] ) ? (int) $_POST['tj360_t'] : 0;
	if ( isset( $_POST['tj360_t'] ) && ( ! $t || time() - $t < 8 ) ) {
		return new WP_Error( 'tj360_spam', 'That was very quick. Please check the details and submit again.' );
	}
	$email = isset( $values['company']['contact_email'] ) ? trim( (string) $values['company']['contact_email'] ) : '';
	if ( $email && ! is_email( $email ) ) {
		return new WP_Error( 'tj360_email', 'Please enter a valid work email.' );
	}
	return $valid;
}, 20, 3 );

function tj360_sub_checks( $job_id ) {
	$free_mail = array( 'gmail.com', 'googlemail.com', 'yahoo.com', 'yahoo.co.in', 'ymail.com', 'outlook.com', 'hotmail.com', 'live.com', 'msn.com',
		'rediffmail.com', 'icloud.com', 'me.com', 'aol.com', 'proton.me', 'protonmail.com', 'yandex.com', 'mail.com', 'gmx.com', 'zohomail.in', 'zohomail.com' );
	$ats = array( 'greenhouse.io', 'lever.co', 'myworkdayjobs.com', 'workday.com', 'smartrecruiters.com', 'ashbyhq.com', 'workable.com', 'icims.com',
		'taleo.net', 'successfactors.com', 'successfactors.eu', 'bamboohr.com', 'recruitee.com', 'zohorecruit.com', 'zohorecruit.in', 'freshteam.com',
		'keka.com', 'darwinbox.in', 'darwinbox.com', 'jobvite.com', 'breezy.hr', 'teamtailor.com', 'personio.de', 'personio.com', 'oraclecloud.com', 'eightfold.ai' );
	$scam  = '/(registration|processing|training|security)\s+(fee|deposit)|pay\s+(to|before)\s+(apply|join)|refundable deposit|whats\s*app\s+only|telegram\s+only|'
		. 'earn\s+(rs\.?|₹|inr|\$)\s*[\d,]+\s+(per|a)\s+(day|hour)|data\s+entry\s+from\s+home|typing\s+job|crypto|forex|investment\s+opportunity|no\s+interview/i';
	$tech  = '/engineer|developer|software|programm|data|analyst|machine learning|\bml\b|\bai\b|cloud|devops|\bsre\b|security|cyber|network|\bqa\b|test|'
		. 'automation|product|design|\bui\b|\bux\b|frontend|front-end|backend|back-end|full.?stack|android|\bios\b|mobile|architect|database|technical|embedded|firmware|hardware|electrical|mechanical|scientist/i';

	$p       = get_post( $job_id );
	$email   = (string) get_post_meta( $job_id, '_contact_email', true );
	$site    = (string) get_post_meta( $job_id, '_company_website', true );
	$apply   = trim( (string) get_post_meta( $job_id, '_application', true ) );
	$company = trim( (string) get_post_meta( $job_id, '_company_name', true ) );
	$e_dom   = strtolower( (string) substr( strrchr( $email, '@' ), 1 ) );
	$s_base  = tj360_sub_base( tj360_sub_host( $site ) );
	$desc    = trim( wp_strip_all_tags( $p ? $p->post_content : '' ) );
	$c       = array();

	$c['company_name'] = array( 'ok' => strlen( $company ) >= 2, 'why' => 'Company name given' );
	$c['work_email']   = array( 'ok' => $e_dom && ! in_array( $e_dom, $free_mail, true ), 'why' => 'Work email, not Gmail, Yahoo or similar' );
	$c['email_site']   = array( 'ok' => $e_dom && $s_base && tj360_sub_base( $e_dom ) === $s_base, 'why' => 'Email matches the company website' );
	$live = false;
	if ( $s_base ) {
		$r    = wp_remote_head( esc_url_raw( $site ), array( 'timeout' => 8, 'redirection' => 3 ) );
		$code = is_wp_error( $r ) ? 0 : (int) wp_remote_retrieve_response_code( $r );
		if ( 405 === $code || 403 === $code ) {
			$r    = wp_remote_get( esc_url_raw( $site ), array( 'timeout' => 8, 'redirection' => 3, 'limit_response_size' => 20000 ) );
			$code = is_wp_error( $r ) ? 0 : (int) wp_remote_retrieve_response_code( $r );
		}
		$live = $code >= 200 && $code < 400;
	}
	$c['site_live'] = array( 'ok' => $live, 'why' => 'Company website opens' );
	if ( is_email( $apply ) ) {
		$a_ok = $s_base && tj360_sub_base( strtolower( (string) substr( strrchr( $apply, '@' ), 1 ) ) ) === $s_base;
	} else {
		$a_base = tj360_sub_base( tj360_sub_host( $apply ) );
		$a_ok   = $a_base && ( $a_base === $s_base || in_array( $a_base, $ats, true ) );
	}
	$c['apply_link'] = array( 'ok' => (bool) $a_ok, 'why' => 'Apply link is on the company site or a known hiring system' );
	$c['description'] = array( 'ok' => strlen( $desc ) >= 600, 'why' => 'Description has enough detail (600+ characters)' );
	$c['tech_role']   = array( 'ok' => (bool) preg_match( $tech, ( $p ? $p->post_title : '' ) . ' ' . $desc ), 'why' => 'Tech or engineering role' );
	$c['no_scam']     = array( 'ok' => ! preg_match( $scam, ( $p ? $p->post_title : '' ) . ' ' . $desc . ' ' . $apply ), 'why' => 'No fees, deposits or other scam signs' );
	return $c;
}

add_action( 'job_manager_update_job_data', function ( $job_id, $values ) {
	if ( is_admin() || get_post_meta( $job_id, '_tj360_checks', true ) ) { return; }
	$checks = tj360_sub_checks( $job_id );
	$failed = array();
	foreach ( $checks as $k => $x ) { if ( ! $x['ok'] ) { $failed[] = $x['why']; } }
	update_post_meta( $job_id, '_tj360_checks', wp_json_encode( $checks ) );
	update_post_meta( $job_id, '_tj360_checks_passed', $failed ? '0' : '1' );
	update_post_meta( $job_id, '_tj360_submitted', '1' );
	update_post_meta( $job_id, '_featured', 0 );
}, 20, 2 );

// When the employer confirms on the preview step, the job becomes pending: tell the admin,
// and publish it only if auto-publish is on and every check passed.
add_action( 'transition_post_status', function ( $new, $old, $post ) {
	if ( 'job_listing' !== $post->post_type || 'pending' !== $new || 'pending' === $old ) { return; }
	if ( ! get_post_meta( $post->ID, '_tj360_submitted', true ) ) { return; }
	$checks = json_decode( (string) get_post_meta( $post->ID, '_tj360_checks', true ), true );
	if ( ! is_array( $checks ) ) { return; }
	$passed = '1' === get_post_meta( $post->ID, '_tj360_checks_passed', true );
	$lines  = array();
	foreach ( $checks as $x ) { $lines[] = ( $x['ok'] ? 'PASS  ' : 'FAIL  ' ) . $x['why']; }
	$auto   = '1' === get_option( 'tj360_job_autopublish', '0' );
	$status = ( $auto && $passed ) ? 'published automatically' : 'waiting for your review';
	$body   = "New job from the Post a Job form: " . $status . "\n\n"
		. get_the_title( $post ) . ' at ' . get_post_meta( $post->ID, '_company_name', true ) . "\n"
		. 'Work email: ' . get_post_meta( $post->ID, '_contact_email', true ) . "\n"
		. 'Website: ' . get_post_meta( $post->ID, '_company_website', true ) . "\n"
		. 'Apply: ' . get_post_meta( $post->ID, '_application', true ) . "\n\n"
		. "Checks:\n" . implode( "\n", $lines ) . "\n\n"
		. 'Review it: ' . admin_url( 'post.php?post=' . $post->ID . '&action=edit' ) . "\n";
	wp_mail( get_option( 'admin_email' ), 'New job to review: ' . get_the_title( $post ), $body );
	if ( $auto && $passed ) {
		wp_update_post( array( 'ID' => $post->ID, 'post_status' => 'publish' ) );
	}
}, 20, 3 );

// Show the checks on the job's edit screen in the dashboard.
add_action( 'add_meta_boxes_job_listing', function ( $post ) {
	if ( ! get_post_meta( $post->ID, '_tj360_checks', true ) ) { return; }
	add_meta_box( 'tj360_checks', 'Submission checks', function ( $post ) {
		$checks = json_decode( (string) get_post_meta( $post->ID, '_tj360_checks', true ), true );
		echo '<p><strong>Work email:</strong> ' . esc_html( get_post_meta( $post->ID, '_contact_email', true ) ) . '</p><ul>';
		foreach ( (array) $checks as $x ) {
			echo '<li style="color:' . ( $x['ok'] ? '#0f5132' : '#b42318' ) . '">' . ( $x['ok'] ? '✓ ' : '✗ ' ) . esc_html( $x['why'] ) . '</li>';
		}
		echo '</ul>';
	}, 'job_listing', 'side', 'high' );
} );
