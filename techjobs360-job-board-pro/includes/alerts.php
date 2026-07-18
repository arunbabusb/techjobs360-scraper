<?php
/**
 * Email job alerts: [tj360_job_alerts] renders a subscribe form (keyword +
 * optional category). Subscribers are stored as a private CPT; a daily cron
 * emails each subscriber the new jobs matching their query, with a signed
 * one-click unsubscribe link. No accounts, no third-party service.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'init', function () {
	if ( ! tj360p_on( 'enable_alerts' ) ) {
		return;
	}
	register_post_type( 'tj360_subscriber', array(
		'public'       => false,
		'show_ui'      => true,
		'show_in_menu' => 'edit.php?post_type=job_listing',
		'label'        => __( 'Job Alert Subscribers', 'tj360p' ),
		'supports'     => array( 'title' ),
		'map_meta_cap' => true,
		'capability_type' => 'post',
	) );
	add_shortcode( 'tj360_job_alerts', 'tj360p_sc_alerts_form' );
	add_action( 'admin_post_nopriv_tj360_subscribe', 'tj360p_handle_subscribe' );
	add_action( 'admin_post_tj360_subscribe', 'tj360p_handle_subscribe' );
	add_action( 'admin_post_nopriv_tj360_unsubscribe', 'tj360p_handle_unsubscribe' );
	add_action( 'admin_post_tj360_unsubscribe', 'tj360p_handle_unsubscribe' );
	add_action( 'admin_post_nopriv_tj360_confirm', 'tj360p_handle_confirm' );
	add_action( 'admin_post_tj360_confirm', 'tj360p_handle_confirm' );
	add_action( 'tj360p_daily_digest', 'tj360p_send_digest' );
} );

function tj360p_alerts_schedule() {
	if ( ! wp_next_scheduled( 'tj360p_daily_digest' ) ) {
		$hour = (int) tj360p_opt( 'digest_hour' );
		$next = strtotime( sprintf( 'today %02d:00', $hour ) );
		if ( $next <= time() ) {
			$next = strtotime( sprintf( 'tomorrow %02d:00', $hour ) );
		}
		wp_schedule_event( $next, 'daily', 'tj360p_daily_digest' );
	}
}
add_action( 'init', 'tj360p_alerts_schedule' );

function tj360p_sc_alerts_form() {
	$cats   = tj360p_get_categories( 20 );
	$notice = '';
	if ( isset( $_GET['tj360-alert'] ) ) { // phpcs:ignore WordPress.Security.NonceVerification.Recommended
		$state = sanitize_key( wp_unslash( $_GET['tj360-alert'] ) ); // phpcs:ignore WordPress.Security.NonceVerification.Recommended
		if ( 'ok' === $state ) {
			$notice = '<p class="tj360-alerts__notice tj360-alerts__notice--ok" role="status">' . esc_html__( '📬 Almost done — check your inbox and click the confirmation link to activate your alert.', 'tj360p' ) . '</p>';
		} elseif ( 'confirmed' === $state ) {
			$notice = '<p class="tj360-alerts__notice tj360-alerts__notice--ok" role="status">' . esc_html__( '✅ Alert confirmed! New matching jobs will land in your inbox once a day.', 'tj360p' ) . '</p>';
		} elseif ( 'bye' === $state ) {
			$notice = '<p class="tj360-alerts__notice" role="status">' . esc_html__( 'You have been unsubscribed.', 'tj360p' ) . '</p>';
		} elseif ( 'err' === $state ) {
			$notice = '<p class="tj360-alerts__notice tj360-alerts__notice--err" role="alert">' . esc_html__( 'Please enter a valid email address.', 'tj360p' ) . '</p>';
		}
	}
	ob_start();
	?>
	<div class="tj360-alerts">
		<h3 class="tj360-alerts__title">🔔 <?php esc_html_e( 'Never miss a matching job', 'tj360p' ); ?></h3>
		<p class="tj360-alerts__sub"><?php esc_html_e( 'Get a daily email with new jobs for your keyword or category. Unsubscribe anytime with one click.', 'tj360p' ); ?></p>
		<?php echo $notice; // phpcs:ignore WordPress.Security.EscapeOutput ?>
		<form class="tj360-alerts__form" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>" method="post">
			<input type="hidden" name="action" value="tj360_subscribe">
			<?php wp_nonce_field( 'tj360_subscribe', 'tj360_nonce' ); ?>
			<input type="hidden" name="redirect" value="<?php echo esc_url( get_permalink() ); ?>">
			<label><span class="screen-reader-text"><?php esc_html_e( 'Email', 'tj360p' ); ?></span>
				<input type="email" name="email" required placeholder="<?php esc_attr_e( 'you@example.com', 'tj360p' ); ?>"></label>
			<label><span class="screen-reader-text"><?php esc_html_e( 'Keyword', 'tj360p' ); ?></span>
				<input type="text" name="keyword" placeholder="<?php esc_attr_e( 'Keyword (e.g. React, DevOps) — optional', 'tj360p' ); ?>"></label>
			<label><span class="screen-reader-text"><?php esc_html_e( 'Category', 'tj360p' ); ?></span>
				<select name="category">
					<option value=""><?php esc_html_e( 'Any category', 'tj360p' ); ?></option>
					<?php foreach ( $cats as $c ) : ?>
						<option value="<?php echo esc_attr( $c['slug'] ); ?>"><?php echo esc_html( $c['name'] ); ?></option>
					<?php endforeach; ?>
				</select></label>
			<button type="submit" class="tj-btn"><?php esc_html_e( 'Create alert', 'tj360p' ); ?></button>
		</form>
	</div>
	<?php
	return ob_get_clean();
}

function tj360p_handle_subscribe() {
	check_admin_referer( 'tj360_subscribe', 'tj360_nonce' );
	$redirect = isset( $_POST['redirect'] ) ? esc_url_raw( wp_unslash( $_POST['redirect'] ) ) : home_url( '/' );
	$email    = isset( $_POST['email'] ) ? sanitize_email( wp_unslash( $_POST['email'] ) ) : '';
	if ( ! is_email( $email ) ) {
		wp_safe_redirect( add_query_arg( 'tj360-alert', 'err', $redirect ) );
		exit;
	}
	$keyword  = isset( $_POST['keyword'] ) ? sanitize_text_field( wp_unslash( $_POST['keyword'] ) ) : '';
	$category = isset( $_POST['category'] ) ? sanitize_title( wp_unslash( $_POST['category'] ) ) : '';

	// Upsert on (email + query) so re-subscribing doesn't duplicate.
	$existing = get_posts( array(
		'post_type'   => 'tj360_subscriber',
		'post_status' => 'private',
		'meta_query'  => array( array( 'key' => '_email', 'value' => $email ) ),
		'fields'      => 'ids',
		'posts_per_page' => 20,
	) );
	$dup = false;
	foreach ( $existing as $sid ) {
		if ( get_post_meta( $sid, '_keyword', true ) === $keyword && get_post_meta( $sid, '_category', true ) === $category ) {
			$dup = true;
			break;
		}
	}
	if ( ! $dup ) {
		$sid = wp_insert_post( array(
			'post_type'   => 'tj360_subscriber',
			'post_status' => 'private',
			'post_title'  => $email . ( $keyword ? ' — ' . $keyword : '' ) . ( $category ? ' [' . $category . ']' : '' ),
		) );
		if ( $sid && ! is_wp_error( $sid ) ) {
			update_post_meta( $sid, '_email', $email );
			update_post_meta( $sid, '_keyword', $keyword );
			update_post_meta( $sid, '_category', $category );
			update_post_meta( $sid, '_last_sent', time() );
			// Double opt-in: the digest only mails confirmed subscribers.
			update_post_meta( $sid, '_confirmed', '0' );
			tj360p_send_confirm_email( $sid );
		}
	}
	wp_safe_redirect( add_query_arg( 'tj360-alert', 'ok', $redirect ) );
	exit;
}

function tj360p_confirm_token( $sid ) {
	return substr( wp_hash( 'tj360-confirm-' . $sid . get_post_meta( $sid, '_email', true ) ), 0, 20 );
}

function tj360p_send_confirm_email( $sid ) {
	$email = get_post_meta( $sid, '_email', true );
	if ( ! is_email( $email ) ) {
		return;
	}
	$confirm = add_query_arg( array(
		'action' => 'tj360_confirm',
		'sid'    => $sid,
		'token'  => tj360p_confirm_token( $sid ),
	), admin_url( 'admin-post.php' ) );
	$body = '<div style="font-family:system-ui,Segoe UI,Roboto,sans-serif;max-width:560px;margin:auto;padding:8px">'
		. '<h2 style="color:#182033">' . esc_html__( 'Confirm your job alert', 'tj360p' ) . '</h2>'
		. '<p style="color:#5e6679">' . esc_html( sprintf( __( 'You (or someone using this address) asked for daily job alerts from %s. Click below to activate — if this wasn\'t you, just ignore this email.', 'tj360p' ), get_bloginfo( 'name' ) ) ) . '</p>'
		. '<p style="margin:22px 0"><a href="' . esc_url( $confirm ) . '" style="background:#654cf6;color:#ffffff;font-weight:700;padding:12px 22px;border-radius:10px;text-decoration:none;display:inline-block">' . esc_html__( 'Confirm my alert', 'tj360p' ) . '</a></p>'
		. '<p style="color:#8a93a6;font-size:12px">' . esc_html( get_bloginfo( 'name' ) ) . '</p>'
		. '</div>';
	$headers = array( 'Content-Type: text/html; charset=UTF-8' );
	$from    = sanitize_email( tj360p_opt( 'alerts_from' ) );
	if ( $from ) {
		$headers[] = 'From: ' . get_bloginfo( 'name' ) . ' <' . $from . '>';
	}
	wp_mail( $email, sprintf( __( 'Confirm your %s job alert', 'tj360p' ), get_bloginfo( 'name' ) ), $body, $headers );
}

function tj360p_handle_confirm() {
	$sid   = isset( $_GET['sid'] ) ? (int) $_GET['sid'] : 0; // phpcs:ignore WordPress.Security.NonceVerification.Recommended
	$token = isset( $_GET['token'] ) ? sanitize_text_field( wp_unslash( $_GET['token'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification.Recommended
	if ( $sid && hash_equals( tj360p_confirm_token( $sid ), $token ) ) {
		update_post_meta( $sid, '_confirmed', '1' );
	}
	wp_safe_redirect( add_query_arg( 'tj360-alert', 'confirmed', home_url( '/job-alerts/' ) ) );
	exit;
}

function tj360p_unsub_token( $sid ) {
	return substr( wp_hash( 'tj360-unsub-' . $sid . get_post_meta( $sid, '_email', true ) ), 0, 20 );
}

function tj360p_handle_unsubscribe() {
	$sid   = isset( $_GET['sid'] ) ? (int) $_GET['sid'] : 0; // phpcs:ignore WordPress.Security.NonceVerification.Recommended
	$token = isset( $_GET['token'] ) ? sanitize_text_field( wp_unslash( $_GET['token'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification.Recommended
	if ( $sid && hash_equals( tj360p_unsub_token( $sid ), $token ) ) {
		wp_delete_post( $sid, true );
	}
	wp_safe_redirect( add_query_arg( 'tj360-alert', 'bye', home_url( '/' ) ) );
	exit;
}

function tj360p_send_digest() {
	$subscribers = get_posts( array(
		'post_type'      => 'tj360_subscriber',
		'post_status'    => 'private',
		'posts_per_page' => -1,
		'fields'         => 'ids',
	) );
	foreach ( $subscribers as $sid ) {
		$email     = get_post_meta( $sid, '_email', true );
		$keyword   = get_post_meta( $sid, '_keyword', true );
		$category  = get_post_meta( $sid, '_category', true );
		$last_sent = (int) get_post_meta( $sid, '_last_sent', true );
		if ( ! is_email( $email ) ) {
			continue;
		}
		// Double opt-in: only confirmed subscribers get the digest. A
		// subscriber with NO _confirmed meta predates this feature — send
		// them a one-time confirmation email instead of the digest, so the
		// list converges to verified addresses without dropping anyone
		// silently.
		$confirmed = get_post_meta( $sid, '_confirmed', true );
		if ( '' === $confirmed ) {
			update_post_meta( $sid, '_confirmed', '0' );
			tj360p_send_confirm_email( $sid );
			continue;
		}
		if ( '1' !== $confirmed ) {
			continue;
		}

		$args = array(
			'posts_per_page' => 10,
			'date_query'     => array( array( 'after' => gmdate( 'Y-m-d H:i:s', $last_sent ?: time() - DAY_IN_SECONDS ), 'column' => 'post_date_gmt' ) ),
		);
		if ( $keyword ) {
			$args['s'] = $keyword;
		}
		if ( $category ) {
			$args['tax_query'] = array( array( 'taxonomy' => TJ360P_TAX_CATEGORY, 'field' => 'slug', 'terms' => $category ) );
		}
		$jobs = tj360p_query_jobs( $args );
		update_post_meta( $sid, '_last_sent', time() );
		if ( ! $jobs ) {
			continue;
		}

		$lines = array();
		foreach ( $jobs as $p ) {
			$d       = tj360p_job_data( $p );
			$lines[] = sprintf(
				'<p style="margin:0 0 14px"><a href="%s" style="font-weight:700;color:#654cf6;text-decoration:none">%s</a><br><span style="color:#5e6679;font-size:13px">%s%s%s</span></p>',
				esc_url( $d['url'] ),
				esc_html( $d['title'] ),
				esc_html( $d['company'] ),
				$d['location'] ? ' · ' . esc_html( $d['location'] ) : '',
				$d['salary'] ? ' · ' . esc_html( $d['salary'] ) : ''
			);
		}
		$unsub = add_query_arg( array( 'action' => 'tj360_unsubscribe', 'sid' => $sid, 'token' => tj360p_unsub_token( $sid ) ), admin_url( 'admin-post.php' ) );
		$body  = '<div style="font-family:system-ui,Segoe UI,Roboto,sans-serif;max-width:560px;margin:auto;padding:8px">'
			. '<h2 style="color:#182033">' . esc_html( sprintf( _n( '%s new job for you', '%s new jobs for you', count( $jobs ), 'tj360p' ), count( $jobs ) ) ) . '</h2>'
			. implode( '', $lines )
			. '<p style="margin-top:22px"><a href="' . esc_url( tj360p_jobs_page_url() ) . '" style="color:#654cf6">Browse all jobs →</a></p>'
			. '<hr style="border:none;border-top:1px solid #e5e8f2;margin:18px 0">'
			. '<p style="color:#8a93a6;font-size:12px">You get this daily alert from ' . esc_html( get_bloginfo( 'name' ) ) . '. <a href="' . esc_url( $unsub ) . '" style="color:#8a93a6">Unsubscribe</a></p>'
			. '</div>';

		$headers = array( 'Content-Type: text/html; charset=UTF-8' );
		$from    = sanitize_email( tj360p_opt( 'alerts_from' ) );
		if ( $from ) {
			$headers[] = 'From: ' . get_bloginfo( 'name' ) . ' <' . $from . '>';
		}
		wp_mail( $email, sprintf( __( '%s — new jobs matching your alert', 'tj360p' ), get_bloginfo( 'name' ) ), $body, $headers );
	}
}
