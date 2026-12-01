/**
 * TJ360 - category job cards (site_ops.py category-cards).
 *
 * Arun approved this layout on 2026-11-16 from a preview. Category archives
 * (/category/... and /job-category/...) print one compact card per job: a
 * company letter tile, title, company and location, labels, the date once,
 * and one "View and apply" button; category filter links on top, numbered
 * pages below, and AdSense units in the list and the side column.
 *
 * Only the archive's main content is replaced. The theme header, footer,
 * wp_head (Rank Math titles, AdSense loader, Analytics) and wp_footer run as
 * before. Undo: deactivate this snippet.
 *
 * TJ360_CARDS_LIVE false = only with ?tj360_preview=1 (for checking).
 */
if ( ! defined( 'TJ360_CARDS_LIVE' ) ) {
    define( 'TJ360_CARDS_LIVE', false );
}

function tj360_cards_applies() {
    if ( is_admin() || is_feed() ) { return false; }
    if ( ! ( is_category() || is_tax( 'job_listing_category' ) ) ) { return false; }
    return TJ360_CARDS_LIVE || isset( $_GET['tj360_preview'] );
}

// The theme prints its own breadcrumb and "Category: ..." header above the content; ours replaces them.
add_filter( 'body_class', function ( $classes ) {
    if ( tj360_cards_applies() ) { $classes[] = 'tj360-cards-page'; }
    return $classes;
} );

/*
 * Real employer logos (real_logos.py). One square image per company, stored in
 * the media library as tj360-logo-<key>; key = the company name in lowercase,
 * letters and digits only. A company without one keeps its letter tile.
 */
function tj360_logo_key( $name ) {
    return preg_replace( '/[^a-z0-9]+/', '', strtolower( html_entity_decode( (string) $name, ENT_QUOTES, 'UTF-8' ) ) );
}

function tj360_logo_map() {
    static $map = null;
    if ( null !== $map ) { return $map; }
    $map = get_transient( 'tj360_logo_map' );
    if ( ! is_array( $map ) ) {
        global $wpdb;
        $rows = $wpdb->get_results( "SELECT ID, post_name FROM {$wpdb->posts} WHERE post_type = 'attachment' AND post_name LIKE 'tj360-logo-%'" );
        $map  = array();
        foreach ( (array) $rows as $r ) { $map[ substr( $r->post_name, 11 ) ] = (int) $r->ID; }
        set_transient( 'tj360_logo_map', $map, HOUR_IN_SECONDS );
    }
    return $map;
}

// A logo uploaded by real_logos.py shows up at once, not when the hourly cache expires.
add_action( 'add_attachment', 'tj360_logo_map_flush' );
add_action( 'edit_attachment', 'tj360_logo_map_flush' );
function tj360_logo_map_flush( $id ) {
    $name = (string) get_post_field( 'post_name', $id );
    if ( 0 === strpos( $name, 'tj360-logo-' ) ) { delete_transient( 'tj360_logo_map' ); }
}

function tj360_real_logo_id( $company ) {
    $key = tj360_logo_key( $company );
    $map = tj360_logo_map();
    return ( '' !== $key && isset( $map[ $key ] ) ) ? $map[ $key ] : 0;
}

/* A featured image that is the company's own logo (imported from LinkedIn), not a generated card. */
function tj360_is_real_logo_file( $attachment_id ) {
    $file = (string) get_post_meta( (int) $attachment_id, '_wp_attached_file', true );
    return (bool) preg_match( '#(^|/)logo-(?!ph-)[a-z0-9-]+\.(jpe?g|webp)$#i', $file );
}

/*
 * Job cards on /jobs/, the homepage and job sidebars print the featured image.
 * For most listings that is the 1200x675 Discover card, which shrinks to a small
 * mark on dark navy. In those lists only, show the company's real logo instead.
 * The job's own page, its og:image, the REST API, feeds and sitemaps keep the
 * Discover card, because Google Discover needs the 1200px image there.
 */
add_filter( 'post_thumbnail_id', function ( $thumbnail_id, $post ) {
    if ( ! $thumbnail_id || is_admin() || is_feed() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) { return $thumbnail_id; }
    if ( get_query_var( 'sitemap' ) || get_query_var( 'xsl' ) ) { return $thumbnail_id; }
    $post = get_post( $post );
    if ( ! $post || 'job_listing' !== $post->post_type ) { return $thumbnail_id; }
    if ( is_singular() && (int) get_queried_object_id() === (int) $post->ID ) { return $thumbnail_id; }
    if ( tj360_is_real_logo_file( $thumbnail_id ) ) { return $thumbnail_id; }
    $logo = tj360_real_logo_id( get_post_meta( $post->ID, '_company_name', true ) );
    return $logo ? $logo : $thumbnail_id;
}, 10, 2 );

function tj360_cards_tile_color( $name ) {
    $colors = array( '#1d4ed8', '#0f766e', '#166534', '#b91c1c', '#7c3aed', '#c2410c', '#0e7490', '#4338ca', '#9d174d', '#3f6212' );
    return $colors[ abs( crc32( strtolower( (string) $name ) ) ) % count( $colors ) ];
}

function tj360_cards_ad( $extra_class = '' ) {
    return '<div class="tj360c-ad ' . esc_attr( $extra_class ) . '"><span class="tj360c-ad-label">Advertisement</span>'
        . '<ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-8459363476525914" data-ad-slot="8878282853"'
        . ' data-ad-format="auto" data-full-width-responsive="true"></ins>'
        . '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>';
}

function tj360_cards_card( $post ) {
    $title_full = html_entity_decode( get_the_title( $post ), ENT_QUOTES, 'UTF-8' );
    $company    = trim( (string) get_post_meta( $post->ID, '_company_name', true ) );
    $role       = $title_full;
    $pos        = strripos( $title_full, ' at ' );
    if ( false !== $pos ) {
        $role = trim( substr( $title_full, 0, $pos ) );
        if ( '' === $company ) { $company = trim( substr( $title_full, $pos + 4 ) ); }
    }
    $is_job   = ( 'job_listing' === $post->post_type ) || ( '' !== $company );
    $location = trim( (string) get_post_meta( $post->ID, '_job_location', true ) );
    if ( ':' === $location ) { $location = ''; }
    // Clearer cards (suggestion 5, 23 Nov 2026): short place, New tag, pay, "2 h ago". Live.
    $plus = ! isset( $_GET['oldlook'] ) && function_exists( 'tj360_short_location' );   // live
    if ( $plus ) { $location = tj360_short_location( $location, '1' === (string) get_post_meta( $post->ID, '_remote_position', true ) ); }
    $remote   = ( false !== stripos( $location . ' ' . $title_full, 'remote' ) ) || is_category( 'remote-tech-jobs' );
    $link     = get_permalink( $post );
    $date     = get_the_date( 'j M Y', $post );
    $label    = '';
    $tax      = ( 'job_listing' === $post->post_type ) ? 'job_listing_category' : 'category';
    $terms    = get_the_terms( $post, $tax );
    $current  = get_queried_object_id();
    if ( is_array( $terms ) ) {
        foreach ( $terms as $t ) {
            if ( (int) $t->term_id !== (int) $current && 'uncategorized' !== $t->slug ) { $label = $t->name; break; }
        }
    }
    $tile_name = $is_job ? $company : $title_full;
    $initial   = strtoupper( function_exists( 'mb_substr' ) ? mb_substr( $tile_name, 0, 1 ) : substr( $tile_name, 0, 1 ) );

    // Real logo first; a job listing's own featured image only when it is a real
    // logo (most are the Discover card, which reads as a dark smudge at 56px).
    $logo    = '';
    $logo_id = $is_job ? tj360_real_logo_id( $company ) : 0;
    if ( ! $logo_id && 'job_listing' === $post->post_type ) {
        $thumb = (int) get_post_meta( $post->ID, '_thumbnail_id', true );
        if ( $thumb && tj360_is_real_logo_file( $thumb ) ) { $logo_id = $thumb; }
    }
    if ( $logo_id ) {
        $logo = (string) wp_get_attachment_image_url( $logo_id, 'thumbnail' );
    }
    $h  = '<article class="tj360c-card">';
    if ( '' !== $logo ) {
        $h .= '<div class="tj360c-tile tj360c-tile-logo"><img src="' . esc_url( $logo ) . '" alt="' . esc_attr( $company ) . ' logo" width="56" height="56" loading="lazy"></div>';
    } else {
        $h .= '<div class="tj360c-tile" aria-hidden="true" style="background:' . esc_attr( tj360_cards_tile_color( $tile_name ) ) . '">' . esc_html( $initial ) . '</div>';
    }
    $h .= '<div class="tj360c-body">';
    $h .= '<h2 class="tj360c-title"><a href="' . esc_url( $link ) . '">' . esc_html( $is_job ? $role : $title_full ) . '</a></h2>';
    if ( $is_job ) {
        $show_loc = ( '' !== $location ) && ! ( $plus && 'Remote' === $location );
        $h .= '<p class="tj360c-meta"><strong>' . esc_html( $company ) . '</strong>' . ( $show_loc ? ' &middot; ' . esc_html( $location ) : '' ) . '</p>';
    }
    $h .= '<div class="tj360c-chips">';
    if ( $plus && $is_job && tj360_is_new( $post ) ) { $h .= '<span class="tj360c-chip tj-new">New</span>'; }
    if ( $is_job && $remote ) { $h .= '<span class="tj360c-chip tj360c-chip-remote">Remote</span>'; }
    if ( $plus && $is_job && ( $tj_pay = tj360_pay_label( $post ) ) ) { $h .= '<span class="tj360c-chip tj-pay">' . esc_html( $tj_pay ) . '</span>'; }
    if ( ! $is_job ) { $h .= '<span class="tj360c-chip">Career guide</span>'; }
    if ( '' !== $label ) { $h .= '<span class="tj360c-chip">' . esc_html( $label ) . '</span>'; }
    $h .= '<span class="tj360c-date">' . ( $plus ? esc_html( tj360_age_label( $post ) ) : 'Posted ' . esc_html( $date ) ) . '</span>';
    $h .= '</div></div>';
    $h .= '<a class="tj360c-btn" href="' . esc_url( $link ) . '">' . ( $is_job ? 'View and apply' : 'Read guide' ) . '</a>';
    $h .= '</article>';
    return $h;
}

function tj360_cards_styles() {
    return '<style id="tj360-cards-css">
.tj360c{font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#0f172a;max-width:1160px;margin:0 auto;padding:28px 16px 56px;box-sizing:border-box;width:100%;clear:both}
.tj360-cards-page #content > header.page-header,.tj360-cards-page .breadcrumb-wrap{display:none!important}
.tj360c *{box-sizing:border-box}
.tj360c .tj360c-tile-logo{background:#fff!important;border:1px solid #e2e8f0;padding:6px}
.tj360c .tj360c-tile-logo img{width:100%!important;height:100%!important;object-fit:contain!important;border-radius:6px;margin:0!important;display:block}
.tj360c .tj360c-crumb{margin:0 0 12px!important;font-size:13px!important;color:#475569!important}
.tj360c .tj360c-crumb a{color:#475569!important;text-decoration:none!important}
.tj360c .tj360c-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:12px;margin:0 0 8px}
.tj360c h1.tj360c-h1{margin:0!important;padding:0!important;font-size:32px!important;line-height:1.2!important;font-weight:700!important;letter-spacing:-.5px;color:#0f172a!important;text-align:left!important}
.tj360c .tj360c-count{font-size:15px;color:#475569}
.tj360c .tj360c-intro,.tj360c .tj360c-intro p{margin:0 0 20px!important;font-size:16px!important;line-height:1.5!important;color:#334155!important;max-width:720px}
.tj360c .tj360c-filters{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 24px}
.tj360c .tj360c-filter{font-size:14px!important;font-weight:500!important;text-decoration:none!important;padding:11px 16px;border-radius:999px;background:#fff;color:#0f172a!important;border:1px solid #cbd5e1;line-height:1.2}
.tj360c .tj360c-filter.is-current{background:#0f172a;color:#fff!important;border-color:#0f172a}
.tj360c .tj360c-layout{display:flex;flex-wrap:wrap;gap:24px;align-items:flex-start}
.tj360c .tj360c-list{flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:14px}
.tj360c .tj360c-side{flex:1 1 280px;max-width:340px;min-width:0;display:flex;flex-direction:column;gap:16px}
.tj360c .tj360c-card{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:18px 20px;display:flex;flex-wrap:wrap;gap:16px;align-items:center;margin:0!important;width:auto!important;float:none!important;position:relative;transition:box-shadow .15s,border-color .15s}
.tj360c .tj360c-card:hover{border-color:#cbd5e1;box-shadow:0 4px 14px rgba(15,23,42,.08)}
.tj360c .tj360c-title a::after{content:"";position:absolute;inset:0;z-index:1}
.tj360c .tj360c-btn{position:relative;z-index:2}
.tj360c .tj360c-tile{width:56px;height:56px;flex:0 0 56px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:700;color:#fff}
.tj360c .tj360c-body{flex:1 1 320px;min-width:0;display:flex;flex-direction:column;gap:6px}
.tj360c h2.tj360c-title{margin:0!important;padding:0!important;font-size:18px!important;font-weight:600!important;line-height:1.3!important;text-align:left!important;border:0!important}
.tj360c h2.tj360c-title a{color:#0f172a!important;text-decoration:none!important}
.tj360c h2.tj360c-title a:hover{color:#1d4ed8!important}
.tj360c .tj360c-meta{margin:0!important;font-size:14px!important;line-height:1.4!important;color:#334155!important}
.tj360c .tj360c-meta strong{font-weight:600!important;color:#0f172a!important}
.tj360c .tj360c-chips{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.tj360c .tj360c-chip{font-size:12px;font-weight:500;color:#334155;background:#f1f5f9;padding:4px 10px;border-radius:999px;line-height:1.3}
.tj360c .tj360c-chip-remote{font-weight:600;color:#166534;background:#dcfce7}
.tj360c .tj360c-date{font-size:12px;color:#475569}
.tj360c .tj360c-btn{background:#1d4ed8;color:#fff!important;text-decoration:none!important;font-size:14px!important;font-weight:600!important;padding:13px 18px;border-radius:8px;white-space:nowrap;line-height:1.2}
.tj360c .tj360c-btn:hover{background:#1e3a8a}
.tj360c .tj360c-box{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:18px 20px;display:flex;flex-direction:column;gap:10px}
.tj360c .tj360c-box h2{margin:0!important;padding:0!important;font-size:15px!important;font-weight:600!important;color:#0f172a!important;text-align:left!important;border:0!important}
.tj360c .tj360c-box a{font-size:14px!important;color:#1d4ed8!important;text-decoration:none!important}
.tj360c .tj360c-box a:hover{text-decoration:underline!important}
.tj360c .tj360c-ad{margin:0;text-align:center;min-width:0}
.tj360c .tj360c-ad-label{display:block;font-size:11px;color:#64748b;margin:0 0 4px;text-transform:uppercase;letter-spacing:.5px}
.tj360c .tj360c-ad:has(ins[data-ad-status="unfilled"]){display:none}
.tj360c .tj360c-pages{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.tj360c .tj360c-pages .page-numbers{min-width:44px;height:44px;padding:0 12px;display:flex;align-items:center;justify-content:center;border-radius:8px;background:#fff;border:1px solid #cbd5e1;color:#0f172a!important;text-decoration:none!important;font-weight:600;font-size:14px}
.tj360c .tj360c-pages .page-numbers.current{background:#1d4ed8;border-color:#1d4ed8;color:#fff!important}
.tj360c .tj360c-empty{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:24px;font-size:15px;color:#334155}
@media (max-width:640px){
.tj360c{padding:18px 14px 40px}
.tj360c h1.tj360c-h1{font-size:26px!important}
.tj360c .tj360c-card{padding:14px;gap:12px;align-items:flex-start}
.tj360c .tj360c-tile{width:48px;height:48px;flex-basis:48px;font-size:18px}
.tj360c .tj360c-body{flex:1 1 0}
.tj360c h2.tj360c-title{font-size:16px!important}
.tj360c .tj360c-btn{flex:1 1 100%;text-align:center}
.tj360c .tj360c-side{max-width:none;flex-basis:100%}
.tj360c .tj360c-filters{flex-wrap:nowrap;overflow-x:auto;padding-bottom:4px}
.tj360c .tj360c-filter{white-space:nowrap}
}
</style>';
}

add_action( 'template_redirect', function () {
    if ( ! tj360_cards_applies() ) { return; }
    global $wp_query;
    $term   = get_queried_object();
    if ( ! $term || empty( $term->taxonomy ) ) { return; }
    $tax    = $term->taxonomy;
    $total  = (int) $wp_query->found_posts;
    $base   = ( 'category' === $tax ) ? 'Jobs' : 'Job categories';

    get_header();
    echo tj360_cards_styles();
    echo '<div class="tj360c google-anno-skip" data-google-anno-skip="true">';
    echo '<p class="tj360c-crumb"><a href="' . esc_url( home_url( '/' ) ) . '">Home</a> &rsaquo; <a href="' . esc_url( home_url( '/jobs/' ) ) . '">' . esc_html( $base ) . '</a> &rsaquo; ' . esc_html( $term->name ) . '</p>';
    echo '<div class="tj360c-head"><h1 class="tj360c-h1">' . esc_html( $term->name ) . '</h1>';
    echo '<span class="tj360c-count">' . esc_html( number_format_i18n( $total ) ) . ( 1 === $total ? ' listing' : ' listings' ) . '</span></div>';
    $desc = term_description( $term );
    if ( $desc && ! is_paged() ) { echo '<div class="tj360c-intro">' . wp_kses_post( $desc ) . '</div>'; }

    // Filter links: the busiest sibling categories of the same kind.
    $siblings = get_terms( array( 'taxonomy' => $tax, 'hide_empty' => true, 'orderby' => 'count', 'order' => 'DESC', 'number' => 8, 'exclude' => array( $term->term_id ) ) );
    echo '<nav class="tj360c-filters" aria-label="Job categories">';
    echo '<a class="tj360c-filter is-current" aria-current="page" href="' . esc_url( get_term_link( $term ) ) . '">' . esc_html( $term->name ) . '</a>';
    // The two remote pages always link to each other: India remote tech jobs and
    // worldwide remote jobs (Mercor and similar), whatever their post counts.
    $shown  = 0;
    $pinned = array();
    if ( 'category' === $tax && in_array( $term->slug, array( 'remote-tech-jobs', 'worldwide-remote-jobs' ), true ) ) {
        $other = get_term_by( 'slug', 'remote-tech-jobs' === $term->slug ? 'worldwide-remote-jobs' : 'remote-tech-jobs', 'category' );
        if ( $other && $other->count > 0 ) {
            echo '<a class="tj360c-filter" href="' . esc_url( get_term_link( $other ) ) . '">' . esc_html( $other->name ) . '</a>';
            $pinned[] = $other->term_id;
            $shown++;
        }
    }
    if ( is_array( $siblings ) ) {
        foreach ( $siblings as $s ) {
            if ( 'uncategorized' === $s->slug || $shown >= 6 || in_array( $s->term_id, $pinned, true ) ) { continue; }
            $url = get_term_link( $s );
            if ( is_wp_error( $url ) ) { continue; }
            echo '<a class="tj360c-filter" href="' . esc_url( $url ) . '">' . esc_html( $s->name ) . '</a>';
            $shown++;
        }
    }
    echo '</nav>';
    do_action( 'tj360c_after_filters', $term ); // company filters, platform strip (remote pages)

    echo '<div class="tj360c-layout"><section class="tj360c-list">';
    if ( have_posts() ) {
        $i = 0;
        while ( have_posts() ) {
            the_post();
            echo tj360_cards_card( get_post() );
            $i++;
            // Ads plan (Arun, 22 Nov 2026): one in-list ad after every 8 jobs
            // instead of after the 4th and 12th. Live.
            $ad_at = isset( $_GET['oldlook'] ) ? array( 4, 12 ) : array( 8, 16 );   // live 23 Nov 2026
            if ( in_array( $i, $ad_at, true ) ) { echo tj360_cards_ad( 'tj360c-ad-inlist' ); }
        }
        $pages = paginate_links( array( 'mid_size' => 1, 'prev_text' => 'Previous', 'next_text' => 'Next', 'type' => 'plain' ) );
        if ( $pages ) { echo '<nav class="tj360c-pages" aria-label="Pages">' . $pages . '</nav>'; }
    } else {
        echo '<div class="tj360c-empty">No open listings in this category right now. <a href="' . esc_url( home_url( '/jobs/' ) ) . '">See all tech jobs</a>.</div>';
    }
    echo '</section>';

    echo '<aside class="tj360c-side">';
    echo tj360_cards_ad( 'tj360c-ad-side' );
    echo '<div class="tj360c-box"><h2>Browse more</h2>';
    echo '<a href="' . esc_url( home_url( '/jobs/' ) ) . '">All tech jobs</a>';
    echo '<a href="' . esc_url( home_url( '/job-category/core-engineering/' ) ) . '">Core Engineering jobs</a>';
    echo '<a href="' . esc_url( home_url( '/in-hand-salary-calculator/' ) ) . '">In-hand salary calculator</a>';
    echo '<a href="' . esc_url( home_url( '/cv-builder/' ) ) . '">Free resume maker</a>';
    echo '</div></aside>';
    echo '</div></div>';
    wp_reset_postdata();
    get_footer();
    exit;
}, 20 );
