/**
 * TJ360 - job share cards (Arun approved 7 Dec 2026).
 *
 * FS Poster used to upload each job's featured image, often a ~150px company logo that
 * LinkedIn stretches into a blurry square. This draws a sharp 1200x627 card per job
 * (logo at its real size, title, company, city, TechJobs360 bar) and swaps it into
 * FS Poster's upload list for job listings only. Featured images on the site are untouched.
 *
 * Switch: option tj360_share_cards_live (1 = FS Poster uses the cards). Preview for admins:
 * GET /wp-json/tj360/v1/share-card?id=<job id>&force=1. Undo: set the option to 0 or deactivate.
 */
if ( ! defined( 'TJ360_SC_REV' ) ) { define( 'TJ360_SC_REV', 'v1' ); }

if ( ! function_exists( 'tj360_sc_font' ) ) {
    function tj360_sc_font( $bold ) {
        $c = $bold
            ? array( '/usr/share/fonts/urw-base35/NimbusSans-Bold.otf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/google-droid/DroidSans-Bold.ttf' )
            : array( '/usr/share/fonts/urw-base35/NimbusSans-Regular.otf', '/usr/share/fonts/dejavu/DejaVuSans.ttf', '/usr/share/fonts/google-droid/DroidSans.ttf' );
        foreach ( $c as $f ) { if ( is_readable( $f ) ) { return $f; } }
        return '';
    }
    function tj360_sc_hex( $im, $hex ) {
        $hex = ltrim( $hex, '#' );
        return imagecolorallocate( $im, hexdec( substr( $hex, 0, 2 ) ), hexdec( substr( $hex, 2, 2 ) ), hexdec( substr( $hex, 4, 2 ) ) );
    }
    function tj360_sc_rrect( $im, $x1, $y1, $x2, $y2, $r, $col ) {
        imagefilledrectangle( $im, $x1 + $r, $y1, $x2 - $r, $y2, $col );
        imagefilledrectangle( $im, $x1, $y1 + $r, $x2, $y2 - $r, $col );
        foreach ( array( array( $x1 + $r, $y1 + $r ), array( $x2 - $r, $y1 + $r ), array( $x1 + $r, $y2 - $r ), array( $x2 - $r, $y2 - $r ) ) as $c ) {
            imagefilledellipse( $im, $c[0], $c[1], 2 * $r, 2 * $r, $col );
        }
    }
    function tj360_sc_w( $size, $font, $text ) {
        $b = imagettfbbox( $size, 0, $font, $text );
        return $b ? abs( $b[2] - $b[0] ) : 0;
    }
    /** Words into at most $max lines of $width px; the last line ends in an ellipsis if cut. */
    function tj360_sc_wrap( $text, $size, $font, $width, $max ) {
        $words = preg_split( '~\s+~u', trim( $text ) );
        $lines = array(); $cur = '';
        foreach ( $words as $w ) {
            $try = '' === $cur ? $w : $cur . ' ' . $w;
            if ( tj360_sc_w( $size, $font, $try ) <= $width ) { $cur = $try; continue; }
            if ( '' !== $cur ) { $lines[] = $cur; }
            $cur = $w;
            if ( count( $lines ) === $max ) { break; }
        }
        if ( count( $lines ) < $max && '' !== $cur ) { $lines[] = $cur; $cur = ''; }
        if ( '' !== $cur || count( $lines ) > $max ) {
            $lines = array_slice( $lines, 0, $max );
            $last = $lines[ $max - 1 ];
            while ( '' !== $last && tj360_sc_w( $size, $font, $last . '…' ) > $width ) { $last = preg_replace( '~\s*\S+$~u', '', $last ); }
            $lines[ $max - 1 ] = rtrim( $last, ' ,.-–' ) . '…';
        }
        return $lines;
    }
    function tj360_sc_load( $path ) {
        if ( ! $path || ! is_readable( $path ) ) { return null; }
        $info = @getimagesize( $path );
        if ( ! $info ) { return null; }
        switch ( $info[2] ) {
            case IMAGETYPE_PNG:  $im = @imagecreatefrompng( $path ); break;
            case IMAGETYPE_JPEG: $im = @imagecreatefromjpeg( $path ); break;
            case IMAGETYPE_WEBP: $im = function_exists( 'imagecreatefromwebp' ) ? @imagecreatefromwebp( $path ) : null; break;
            case IMAGETYPE_GIF:  $im = @imagecreatefromgif( $path ); break;
            default: $im = null;
        }
        return $im ?: null;
    }
    /** The company's sharp logo: the site's 256px tj360-logo tile, else a featured image >= 120px. */
    function tj360_sc_logo( $post_id, $company ) {
        $key = preg_replace( '~[^a-z0-9]~', '', strtolower( (string) $company ) );
        if ( $key ) {
            $a = get_posts( array( 'post_type' => 'attachment', 'name' => 'tj360-logo-' . $key, 'numberposts' => 1, 'post_status' => 'inherit', 'fields' => 'ids' ) );
            if ( $a ) { $im = tj360_sc_load( get_attached_file( $a[0] ) ); if ( $im ) { return $im; } }
        }
        $fid = get_post_thumbnail_id( $post_id );
        if ( $fid ) {
            $im = tj360_sc_load( get_attached_file( $fid ) );
            if ( $im && min( imagesx( $im ), imagesy( $im ) ) >= 120 && imagesx( $im ) / max( 1, imagesy( $im ) ) < 2.2 ) { return $im; }
            if ( $im ) { imagedestroy( $im ); }
        }
        return null;
    }
    function tj360_sc_initials( $company ) {
        $w = preg_split( '~[\s\-&.,]+~u', trim( (string) $company ), -1, PREG_SPLIT_NO_EMPTY );
        $w = array_values( array_filter( $w, function ( $x ) { return ! preg_match( '~^(the|of|and|inc|ltd|llc|pvt|limited|private|india|group)$~i', $x ); } ) );
        if ( ! $w ) { return 'TJ'; }
        return strtoupper( 1 === count( $w ) ? mb_substr( $w[0], 0, 2 ) : mb_substr( $w[0], 0, 1 ) . mb_substr( $w[1], 0, 1 ) );
    }

    /** Draws (or reuses) the card for one job. Returns array( path, url, width, height ) or null. */
    function tj360_share_card( $post_id, $force = false ) {
        $post = get_post( $post_id );
        if ( ! $post || 'job_listing' !== $post->post_type || ! function_exists( 'imagettftext' ) ) { return null; }
        $up   = wp_upload_dir();
        $dir  = trailingslashit( $up['basedir'] ) . 'tj360-share';
        $name = 'job-' . (int) $post_id . '-' . TJ360_SC_REV . '.png';
        $path = $dir . '/' . $name;
        $url  = trailingslashit( $up['baseurl'] ) . 'tj360-share/' . $name;
        if ( ! $force && is_readable( $path ) ) { return array( 'path' => $path, 'url' => $url, 'width' => 1200, 'height' => 627 ); }
        if ( ! wp_mkdir_p( $dir ) ) { return null; }
        $B = tj360_sc_font( true ); $R = tj360_sc_font( false );
        if ( ! $B || ! $R ) { return null; }

        $company  = trim( (string) get_post_meta( $post_id, '_company_name', true ) );
        $location = trim( (string) get_post_meta( $post_id, '_job_location', true ) );
        $title    = html_entity_decode( get_the_title( $post_id ), ENT_QUOTES, 'UTF-8' );
        if ( $company ) { $title = preg_replace( '~\s+at\s+' . preg_quote( $company, '~' ) . '\s*$~iu', '', $title ); }
        $title = trim( preg_replace( array( '~\s+,~u', '~\s{2,}~u' ), array( ',', ' ' ), $title ) );

        $W = 1200; $H = 627;
        $im = imagecreatetruecolor( $W, $H );
        imagealphablending( $im, true );
        imagefill( $im, 0, 0, tj360_sc_hex( $im, '#F4F6F8' ) );
        $white = tj360_sc_hex( $im, '#FFFFFF' ); $ink = tj360_sc_hex( $im, '#0F172A' );
        $mid   = tj360_sc_hex( $im, '#334155' ); $soft = tj360_sc_hex( $im, '#64748B' );
        $green = tj360_sc_hex( $im, '#16A34A' ); $deep = tj360_sc_hex( $im, '#14532D' ); $line = tj360_sc_hex( $im, '#E2E8F0' );
        tj360_sc_rrect( $im, 40, 40, $W - 40, $H - 110, 28, $white );

        // Logo tile: the logo is only ever scaled DOWN, so it stays sharp.
        tj360_sc_rrect( $im, 87, 107, 333, 353, 22, $line );
        tj360_sc_rrect( $im, 90, 110, 330, 350, 20, $white );
        $logo = tj360_sc_logo( $post_id, $company );
        if ( $logo ) {
            $lw = imagesx( $logo ); $lh = imagesy( $logo );
            $s  = min( 1, 200 / max( $lw, $lh ) );
            $dw = (int) round( $lw * $s ); $dh = (int) round( $lh * $s );
            imagecopyresampled( $im, $logo, 210 - (int) ( $dw / 2 ), 230 - (int) ( $dh / 2 ), 0, 0, $dw, $dh, $lw, $lh );
            imagedestroy( $logo );
        } else {
            tj360_sc_rrect( $im, 110, 130, 310, 330, 18, $deep );
            $ini = tj360_sc_initials( $company ); $fs = 64;
            imagettftext( $im, $fs, 0, 210 - (int) ( tj360_sc_w( $fs, $B, $ini ) / 2 ), 230 + (int) ( $fs * 0.5 ), $white, $B, $ini );
        }

        // Text column.
        $x = 370; $tw = 760;
        imagettftext( $im, 16, 0, $x, 135, $green, $B, 'NOW HIRING' );
        // GD sizes are points (1pt = 1.33px); lines get 1.65x the point size.
        $size = 32; $lines = tj360_sc_wrap( $title, $size, $B, $tw, 2 );
        if ( false !== strpos( end( $lines ), '…' ) ) { $size = 26; $lines = tj360_sc_wrap( $title, $size, $B, $tw, 3 ); }
        $y = 150 + (int) ( $size * 1.6 );
        foreach ( $lines as $ln ) { imagettftext( $im, $size, 0, $x, $y, $ink, $B, $ln ); $y += (int) ( $size * 1.65 ); }
        $y += 14;
        if ( $company ) { $c = tj360_sc_wrap( $company, 21, $R, $tw, 1 ); imagettftext( $im, 21, 0, $x, $y, $mid, $R, $c[0] ); $y += 40; }
        if ( $location ) { $l = tj360_sc_wrap( $location, 18, $R, $tw, 1 ); imagettftext( $im, 18, 0, $x, $y, $soft, $R, $l[0] ); }
        $cta = 'Apply free on TechJobs360'; $cw = tj360_sc_w( 16, $B, $cta );
        $py = 440;
        tj360_sc_rrect( $im, $x, $py, $x + $cw + 56, $py + 54, 27, $deep );
        imagettftext( $im, 16, 0, $x + 28, $py + 35, $white, $B, $cta );

        // Brand bar.
        imagefilledrectangle( $im, 0, $H - 90, $W, $H, $ink );
        $icon_id = (int) get_option( 'site_icon' );
        $icon = $icon_id ? tj360_sc_load( get_attached_file( $icon_id ) ) : null;
        if ( $icon ) { imagecopyresampled( $im, $icon, 48, $H - 77, 0, 0, 64, 64, imagesx( $icon ), imagesy( $icon ) ); imagedestroy( $icon ); }
        imagettftext( $im, 18, 0, 130, $H - 36, $white, $R, 'techjobs360.com  ·  New tech & engineering jobs every day' );

        $ok = imagepng( $im, $path, 6 );
        imagedestroy( $im );
        return $ok ? array( 'path' => $path, 'url' => $url, 'width' => $W, 'height' => $H ) : null;
    }

    /** The WordPress post a FS Poster schedule belongs to, or 0. */
    function tj360_sc_post_id( $schedule_obj ) {
        try {
            if ( is_object( $schedule_obj ) && method_exists( $schedule_obj, 'getSchedule' ) ) {
                $s = $schedule_obj->getSchedule();
                foreach ( array( 'wp_post_id', 'post_id' ) as $k ) { if ( is_object( $s ) && ! empty( $s->$k ) ) { return (int) $s->$k; } }
            }
            if ( is_object( $schedule_obj ) && method_exists( $schedule_obj, 'getWPPost' ) ) {
                $p = $schedule_obj->getWPPost(); if ( $p && ! empty( $p->ID ) ) { return (int) $p->ID; }
            }
        } catch ( \Throwable $e ) { return 0; }
        return 0;
    }
}

add_filter( 'fsp_schedule_media_list_to_upload', function ( $list, $schedule_obj = null ) {
    if ( ! get_option( 'tj360_share_cards_live' ) ) { return $list; }
    $pid = tj360_sc_post_id( $schedule_obj );
    if ( ! $pid || 'job_listing' !== get_post_type( $pid ) ) { return $list; }
    try { $card = tj360_share_card( $pid ); } catch ( \Throwable $e ) { $card = null; }
    if ( ! $card ) { return $list; }
    $item = ( is_array( $list ) && isset( $list[0] ) && is_array( $list[0] ) ) ? $list[0] : array();
    $item['type'] = 'image';
    $item['path'] = $card['path'];
    $item['url']  = $card['url'];
    if ( array_key_exists( 'width', $item ) )  { $item['width']  = $card['width']; }
    if ( array_key_exists( 'height', $item ) ) { $item['height'] = $card['height']; }
    return array( $item );
}, 5, 2 );

add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/share-card', array(
        'methods'             => array( 'GET', 'POST' ),
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function ( $req ) {
            if ( null !== $req->get_param( 'live' ) ) { update_option( 'tj360_share_cards_live', $req->get_param( 'live' ) ? 1 : 0, false ); }
            $out = array( 'live' => (int) get_option( 'tj360_share_cards_live' ), 'cards' => array() );
            foreach ( array_filter( array_map( 'intval', explode( ',', (string) $req->get_param( 'id' ) ) ) ) as $id ) {
                $t0 = microtime( true );
                $c  = tj360_share_card( $id, (bool) $req->get_param( 'force' ) );
                $out['cards'][ $id ] = $c ? array( 'url' => $c['url'], 'ms' => (int) ( 1000 * ( microtime( true ) - $t0 ) ) ) : null;
            }
            return $out;
        },
    ) );
} );
