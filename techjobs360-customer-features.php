<?php
/**
 * Plugin Name: TechJobs360 Customer Features
 * Description: Customer-experience enhancements: similar jobs widget, sticky apply bar,
 *              salary display, freshness indicator, copy-link button, recently-viewed tracker.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/* ── 1. SIMILAR JOBS WIDGET ─────────────────────────────── */

add_action( 'wp_footer', 'tj360_similar_jobs_widget' );
function tj360_similar_jobs_widget(): void {
    if ( ! is_singular( 'job_listing' ) ) return;

    global $post;

    $current_title    = get_the_title( $post );
    $current_company  = get_post_meta( $post->ID, '_company_name', true ) ?: '';
    $current_location = get_post_meta( $post->ID, '_job_location', true ) ?: '';
    $current_type     = wp_get_object_terms( $post->ID, 'job_listing_type', [ 'fields' => 'names' ] );
    $type_name        = is_array( $current_type ) && ! empty( $current_type ) ? $current_type[0] : '';

    // Word-based keyword extraction from title (ignores filler words)
    $stop_words = [ 'and', 'the', 'for', 'with', 'or', 'in', 'at', 'of', 'a', 'an', 'to', 'on' ];
    $words = array_filter(
        array_map( 'strtolower', preg_split( '/\W+/', $current_title ) ),
        fn( $w ) => strlen( $w ) > 3 && ! in_array( $w, $stop_words, true )
    );
    $search_keyword = implode( ' ', array_slice( array_values( $words ), 0, 3 ) );

    $args = [
        'post_type'      => 'job_listing',
        'post_status'    => 'publish',
        'posts_per_page' => 5,
        'post__not_in'   => [ $post->ID ],
        'orderby'        => 'date',
        'order'          => 'DESC',
        'meta_query'     => [ 'relation' => 'AND' ],
    ];

    // Try to match by location first, then fall back to any
    if ( $current_location ) {
        $args['meta_query'][] = [
            'key'     => '_job_location',
            'value'   => $current_location,
            'compare' => 'LIKE',
        ];
    }

    $similar = get_posts( $args );

    // If < 3 results by location, remove the location filter and retry
    if ( count( $similar ) < 3 && $current_location ) {
        unset( $args['meta_query'] );
        $similar = get_posts( $args );
    }

    if ( empty( $similar ) ) return;
    ?>
    <div class="tj360-similar-section" id="tj360-similar">
        <h3 class="tj360-similar-heading">Similar Jobs You May Like</h3>
        <ul class="tj360-similar-list">
            <?php foreach ( $similar as $sim ) :
                $sim_company  = get_post_meta( $sim->ID, '_company_name', true ) ?: 'Company';
                $sim_location = get_post_meta( $sim->ID, '_job_location', true ) ?: 'Remote';
                $sim_salary   = get_post_meta( $sim->ID, '_job_salary', true ) ?: '';
                $sim_type_arr = wp_get_object_terms( $sim->ID, 'job_listing_type', [ 'fields' => 'names' ] );
                $sim_type     = is_array( $sim_type_arr ) && ! empty( $sim_type_arr ) ? $sim_type_arr[0] : '';
                $logo_id      = get_post_thumbnail_id( $sim->ID );
                $logo_url     = $logo_id ? wp_get_attachment_image_url( $logo_id, 'thumbnail' ) : '';
                $initials     = strtoupper( substr( $sim_company, 0, 2 ) );
                $posted_days  = (int) floor( ( time() - get_post_time( 'U', false, $sim->ID ) ) / DAY_IN_SECONDS );
                $fresh_label  = $posted_days === 0 ? 'Today' : ( $posted_days === 1 ? 'Yesterday' : "{$posted_days}d ago" );
                $hash_color   = tj360_logo_color( $sim_company );
            ?>
            <li class="tj360-similar-item">
                <a href="<?php echo esc_url( get_permalink( $sim->ID ) ); ?>" class="tj360-similar-link">
                    <?php if ( $logo_url ) : ?>
                        <img src="<?php echo esc_url( $logo_url ); ?>"
                             alt="<?php echo esc_attr( $sim_company ); ?>"
                             class="tj360-sim-logo" loading="lazy" width="40" height="40">
                    <?php else : ?>
                        <span class="tj360-sim-logo tj360-sim-initials"
                              style="background:<?php echo esc_attr( $hash_color ); ?>">
                            <?php echo esc_html( $initials ); ?>
                        </span>
                    <?php endif; ?>
                    <div class="tj360-sim-info">
                        <span class="tj360-sim-title"><?php echo esc_html( $sim->post_title ); ?></span>
                        <span class="tj360-sim-meta">
                            <span><?php echo esc_html( $sim_company ); ?></span>
                            <span class="tj360-sim-dot">·</span>
                            <span><?php echo esc_html( $sim_location ); ?></span>
                            <?php if ( $sim_salary ) : ?>
                                <span class="tj360-sim-dot">·</span>
                                <span class="tj360-sim-salary"><?php echo esc_html( $sim_salary ); ?></span>
                            <?php endif; ?>
                        </span>
                    </div>
                    <span class="tj360-sim-fresh"><?php echo esc_html( $fresh_label ); ?></span>
                </a>
            </li>
            <?php endforeach; ?>
        </ul>
    </div>

    <style>
    .tj360-similar-section{margin:2.5rem 0;padding:1.5rem;background:#fff;
        border:1px solid #e2e8f0;border-radius:12px;box-shadow:0 1px 4px rgba(0,0,0,.06)}
    .tj360-similar-heading{font-size:1.05rem;font-weight:700;color:#0f172a;
        margin:0 0 1.1rem;padding-bottom:.6rem;border-bottom:2px solid #e2e8f0}
    .tj360-similar-list{list-style:none;margin:0;padding:0}
    .tj360-similar-item{border-bottom:1px solid #f1f5f9}
    .tj360-similar-item:last-child{border-bottom:none}
    .tj360-similar-link{display:flex;align-items:center;gap:.75rem;padding:.7rem 0;
        text-decoration:none;color:inherit}
    .tj360-similar-link:hover .tj360-sim-title{color:#1a73e8}
    .tj360-sim-logo,.tj360-sim-initials{width:40px;height:40px;border-radius:8px;
        flex-shrink:0;object-fit:contain;border:1px solid #e2e8f0}
    .tj360-sim-initials{display:flex;align-items:center;justify-content:center;
        font-size:.75rem;font-weight:700;color:#fff;border:none}
    .tj360-sim-info{flex:1;min-width:0;overflow:hidden}
    .tj360-sim-title{display:block;font-size:.9rem;font-weight:600;color:#111827;
        white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-bottom:.18rem}
    .tj360-sim-meta{display:flex;flex-wrap:wrap;gap:.15rem .5rem;font-size:.78rem;color:#6b7280;
        align-items:center}
    .tj360-sim-dot{color:#d1d5db}
    .tj360-sim-salary{font-weight:700;color:#92400e;background:#fef3c7;
        padding:1px 7px;border-radius:10px}
    .tj360-sim-fresh{font-size:.73rem;color:#9ca3af;white-space:nowrap;flex-shrink:0}
    @media(max-width:500px){.tj360-sim-fresh{display:none}}
    </style>
    <?php
}


/* ── 2. STICKY MOBILE APPLY BAR ─────────────────────────── */

add_action( 'wp_footer', 'tj360_sticky_apply_bar' );
function tj360_sticky_apply_bar(): void {
    if ( ! is_singular( 'job_listing' ) ) return;

    global $post;

    $apply_url = get_post_meta( $post->ID, '_application', true );
    if ( ! $apply_url ) return;

    $company = get_post_meta( $post->ID, '_company_name', true ) ?: 'this role';
    ?>
    <div class="tj360-sticky-bar" id="tj360-sticky-bar" aria-label="Apply for job">
        <div class="tj360-sticky-inner">
            <span class="tj360-sticky-label">Interested? Apply at <strong><?php echo esc_html( $company ); ?></strong></span>
            <a href="<?php echo esc_url( $apply_url ); ?>"
               target="_blank" rel="noopener nofollow"
               class="tj360-sticky-btn">Apply Now &rarr;</a>
        </div>
    </div>

    <style>
    .tj360-sticky-bar{
        display:none;
        position:fixed;bottom:0;left:0;right:0;
        background:#fff;border-top:1px solid #e2e8f0;
        padding:.75rem 1rem;z-index:9999;
        box-shadow:0 -2px 12px rgba(0,0,0,.12)
    }
    .tj360-sticky-inner{
        display:flex;align-items:center;
        justify-content:space-between;gap:.75rem;
        max-width:640px;margin:0 auto
    }
    .tj360-sticky-label{font-size:.82rem;color:#374151;flex:1;min-width:0;
        white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    .tj360-sticky-btn{
        background:#1a73e8;color:#fff!important;
        padding:.6rem 1.25rem;border-radius:6px;
        font-size:.88rem;font-weight:700;
        text-decoration:none!important;white-space:nowrap;
        flex-shrink:0
    }
    @media(max-width:768px){.tj360-sticky-bar{display:block}}
    </style>

    <script>
    (function(){
        var bar = document.getElementById('tj360-sticky-bar');
        if(!bar) return;
        var applyBtn = document.querySelector('.tjobs-apply-btn, .tj360-apply-btn');
        if(!applyBtn) return;
        var io = new IntersectionObserver(function(entries){
            bar.style.display = entries[0].isIntersecting ? 'none' : 'block';
        }, {threshold: 0});
        io.observe(applyBtn);
    })();
    </script>
    <?php
}


/* ── 3. COPY JOB LINK BUTTON ────────────────────────────── */

add_action( 'wp_footer', 'tj360_copy_link_button' );
function tj360_copy_link_button(): void {
    if ( ! is_singular( 'job_listing' ) ) return;

    $permalink = get_permalink();
    ?>
    <script>
    document.addEventListener('DOMContentLoaded', function(){
        var shareRows = document.querySelectorAll('.tjobs-share-row');
        shareRows.forEach(function(row){
            var btn = document.createElement('button');
            btn.className = 'tjobs-copy-btn';
            btn.setAttribute('data-url', <?php echo json_encode( $permalink ); ?>);
            btn.innerHTML = '&#128279; Copy Link';
            btn.addEventListener('click', function(){
                navigator.clipboard.writeText(btn.dataset.url).then(function(){
                    btn.innerHTML = '&#10003; Copied!';
                    btn.style.background = '#166534';
                    setTimeout(function(){ btn.innerHTML = '&#128279; Copy Link'; btn.style.background = ''; }, 2000);
                });
            });
            row.appendChild(btn);
        });
    });
    </script>
    <style>
    .tjobs-copy-btn{
        display:inline-flex;align-items:center;gap:.35rem;
        padding:.35rem .85rem;border-radius:20px;
        font-size:.78rem;font-weight:600;
        background:#f3f4f6;color:#374151;
        border:1px solid #e2e8f0;cursor:pointer;
        transition:background .15s
    }
    .tjobs-copy-btn:hover{background:#e5e7eb}
    </style>
    <?php
}


/* ── 4. JOB FRESHNESS INDICATOR ─────────────────────────── */

add_action( 'wp_footer', 'tj360_freshness_indicator' );
function tj360_freshness_indicator(): void {
    if ( ! is_singular( 'job_listing' ) ) return;

    global $post;

    $posted_ts  = get_post_time( 'U', false, $post->ID );
    $now        = time();
    $diff_days  = (int) floor( ( $now - $posted_ts ) / DAY_IN_SECONDS );
    $expires    = get_post_meta( $post->ID, '_job_expires', true );
    $is_expiring = $expires && ( strtotime( $expires ) - $now ) < 14 * DAY_IN_SECONDS && strtotime( $expires ) > $now;
    $is_expired  = $expires && strtotime( $expires ) < $now;

    if ( $diff_days > 60 && ! $is_expiring ) return;

    if ( $diff_days === 0 )      $label = 'Posted today';
    elseif ( $diff_days === 1 )  $label = 'Posted yesterday';
    elseif ( $diff_days < 7 )    $label = "Posted {$diff_days} days ago";
    elseif ( $diff_days < 30 )   $label = 'Posted this month';
    else                         $label = "Posted {$diff_days} days ago";

    $class = 'tj360-freshness';
    if ( $is_expired )  $class .= ' tj360-freshness--expired';
    elseif ( $is_expiring ) $class .= ' tj360-freshness--expiring';
    elseif ( $diff_days < 3 ) $class .= ' tj360-freshness--new';
    ?>
    <script>
    document.addEventListener('DOMContentLoaded', function(){
        var title = document.querySelector('.entry-title, .single_job_listing .entry-title');
        if(!title) return;
        var span = document.createElement('span');
        span.className = <?php echo json_encode( $class ); ?>;
        <?php if ( $is_expired ) : ?>
        span.textContent = '⚠️ This job may have expired';
        <?php elseif ( $is_expiring ) : ?>
        span.textContent = '⏰ Closing soon — <?php echo esc_js( date_i18n( 'M j', strtotime( $expires ) ) ); ?>';
        <?php else : ?>
        span.textContent = <?php echo json_encode( $label ); ?>;
        <?php endif; ?>
        title.parentNode.insertBefore(span, title.nextSibling);
    });
    </script>
    <style>
    .tj360-freshness{
        display:inline-flex;align-items:center;
        font-size:.8rem;font-weight:600;
        padding:.2rem .75rem;border-radius:20px;
        margin:.4rem 0 .8rem;
        background:#f0fdf4;color:#166534
    }
    .tj360-freshness--new{background:#dcfce7;color:#166534}
    .tj360-freshness--expiring{background:#fef9c3;color:#713f12}
    .tj360-freshness--expired{background:#fee2e2;color:#991b1b}
    </style>
    <?php
}


/* ── 5. RECENTLY VIEWED JOBS (cookie-based) ─────────────── */

add_action( 'wp_footer', 'tj360_track_recently_viewed' );
function tj360_track_recently_viewed(): void {
    if ( ! is_singular( 'job_listing' ) ) return;

    global $post;
    $post_id    = $post->ID;
    $title      = esc_js( get_the_title() );
    $permalink  = esc_js( get_permalink() );
    $company    = esc_js( get_post_meta( $post->ID, '_company_name', true ) ?: '' );
    ?>
    <script>
    (function(){
        try {
            var key = 'tj360_viewed';
            var raw = localStorage.getItem(key);
            var viewed = raw ? JSON.parse(raw) : [];
            var current = {id: <?php echo (int) $post_id; ?>, title: '<?php echo $title; ?>', url: '<?php echo $permalink; ?>', company: '<?php echo $company; ?>', ts: Date.now()};
            viewed = viewed.filter(function(j){ return j.id !== current.id; });
            viewed.unshift(current);
            viewed = viewed.slice(0, 10);
            localStorage.setItem(key, JSON.stringify(viewed));
        } catch(e){}
    })();
    </script>
    <?php
}


/* ── 6. SALARY DISPLAY FROM META IN SIDEBAR ─────────────── */

add_action( 'single_job_listing_meta_start', 'tj360_display_salary_meta' );
function tj360_display_salary_meta(): void {
    global $post;
    $salary = get_post_meta( $post->ID, '_job_salary', true );
    if ( ! $salary ) return;
    echo '<li class="salary"><span class="dashicons dashicons-money-alt"></span> <strong>Salary:</strong> ' . esc_html( $salary ) . '</li>';
}


/* ── 7. HELPER: deterministic pastel color from string ──── */

function tj360_logo_color( string $str ): string {
    $hash = crc32( $str );
    $hue  = abs( $hash ) % 360;
    return "hsl({$hue}, 60%, 55%)";
}
