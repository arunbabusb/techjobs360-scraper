<?php
/**
 * TJ360 Mail Fix
 * cPanel hosting's PHP mail() is broken ("Could not instantiate mail function").
 * Force WordPress to send via the server's local SMTP daemon (typically Exim
 * on cPanel), which sends FROM the local box without auth.
 */
if (!defined('ABSPATH')) exit;

add_action('phpmailer_init', function ($mailer) {
    // Use the local SMTP server. cPanel ships with Exim listening on 25/26.
    $mailer->isSMTP();
    $mailer->Host       = 'localhost';
    $mailer->Port       = 25;
    $mailer->SMTPAuth   = false;
    $mailer->SMTPAutoTLS = false;
    $mailer->SMTPSecure = '';
    $mailer->Timeout    = 10;
    // From address must be a real, deliverable domain or the mail will be
    // bounced as spoofed. Use the techjobs360.com domain itself.
    if (empty($mailer->From) || strpos($mailer->From, 'wordpress@') === 0) {
        $mailer->setFrom('alerts@techjobs360.com', 'TechJobs360 Job Alerts');
    }
    // Reasonable encoding/charset defaults
    $mailer->CharSet = 'UTF-8';
    $mailer->Encoding = '8bit';
});

// Also default the From for any code path that doesn't override
add_filter('wp_mail_from', function ($from) {
    return 'alerts@techjobs360.com';
}, 5);
add_filter('wp_mail_from_name', function ($name) {
    return 'TechJobs360 Job Alerts';
}, 5);
