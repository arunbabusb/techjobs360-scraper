<?php
/**
 * Plugin Name: TechJobs360 Uncategorized Purge (one-time cleanup)
 * Description: One-time tool to permanently delete the ~48,000 "Uncategorized" job-as-blog-posts the scraper created as a fallback while the firewall was blocking job-listing posting. Deletes directly at the database level in fast batches (bypassing the heavy per-post hooks — LiteSpeed purge, SEO indexer, FSPoster — that make normal deletion slow and overload the site). Strictly scoped to post_type='post' in the "Uncategorized" category, so real job listings and any genuinely-categorised posts can never be touched. Use it, watch the progress bar to 0, then delete this plugin.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// How many posts to delete per AJAX batch. Direct SQL, so each batch is a
// handful of fast queries; 1500 keeps every query well within limits.
if (!defined('TJ_PURGE_BATCH')) define('TJ_PURGE_BATCH', 1500);

/**
 * The term_taxonomy_id for the built-in "Uncategorized" category (term_id 1).
 * Everything is scoped to this, so nothing outside Uncategorized is at risk.
 */
function tj_purge_uncat_ttid() {
    global $wpdb;
    return (int) $wpdb->get_var($wpdb->prepare(
        "SELECT term_taxonomy_id FROM {$wpdb->term_taxonomy}
         WHERE term_id = %d AND taxonomy = 'category'", 1));
}

/** Count of regular posts still sitting in Uncategorized. */
function tj_purge_remaining() {
    global $wpdb;
    $ttid = tj_purge_uncat_ttid();
    if (!$ttid) return 0;
    return (int) $wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(*) FROM {$wpdb->posts} p
         INNER JOIN {$wpdb->term_relationships} tr ON tr.object_id = p.ID
         WHERE tr.term_taxonomy_id = %d AND p.post_type = 'post'", $ttid));
}

/**
 * Delete one batch of Uncategorized posts at the database level. Returns the
 * number actually deleted this call. Cleans up each post's meta, term links
 * and comments so nothing is orphaned in those tables.
 */
function tj_purge_delete_batch() {
    global $wpdb;
    $ttid = tj_purge_uncat_ttid();
    if (!$ttid) return 0;

    $ids = $wpdb->get_col($wpdb->prepare(
        "SELECT p.ID FROM {$wpdb->posts} p
         INNER JOIN {$wpdb->term_relationships} tr ON tr.object_id = p.ID
         WHERE tr.term_taxonomy_id = %d AND p.post_type = 'post'
         LIMIT %d", $ttid, TJ_PURGE_BATCH));

    if (empty($ids)) return 0;
    $in = implode(',', array_map('intval', $ids));

    // Comments (+ their meta) attached to these posts, if any.
    $cids = $wpdb->get_col("SELECT comment_ID FROM {$wpdb->comments} WHERE comment_post_ID IN ($in)");
    if ($cids) {
        $cin = implode(',', array_map('intval', $cids));
        $wpdb->query("DELETE FROM {$wpdb->commentmeta} WHERE comment_id IN ($cin)");
        $wpdb->query("DELETE FROM {$wpdb->comments} WHERE comment_ID IN ($cin)");
    }
    $wpdb->query("DELETE FROM {$wpdb->postmeta} WHERE post_id IN ($in)");
    $wpdb->query("DELETE FROM {$wpdb->term_relationships} WHERE object_id IN ($in)");
    $wpdb->query("DELETE FROM {$wpdb->posts} WHERE ID IN ($in)");

    return count($ids);
}

// ---- Admin page under Tools -------------------------------------------------
add_action('admin_menu', function () {
    add_management_page(
        'Purge Uncategorized', 'Purge Uncategorized', 'manage_options',
        'tj-purge-uncat', 'tj_purge_admin_page'
    );
});

function tj_purge_admin_page() {
    if (!current_user_can('manage_options')) return;
    $remaining = tj_purge_remaining();
    $nonce = wp_create_nonce('tj_purge');
    ?>
    <div class="wrap">
      <h1>Purge Uncategorized Job-Posts</h1>
      <p>These are the duplicate "Uncategorized" blog posts the scraper created
         as a fallback while the firewall was blocking proper job posting. Your
         real job listings and any genuinely-categorised posts are <strong>not</strong>
         affected — only posts in the <em>Uncategorized</em> category are deleted.</p>
      <p style="font-size:1.2em">Remaining to delete:
         <strong id="tj-remaining"><?php echo number_format_i18n($remaining); ?></strong></p>
      <div style="max-width:520px;background:#eee;border-radius:6px;overflow:hidden;height:22px;margin:10px 0">
        <div id="tj-bar" style="height:100%;width:0;background:#2271b1;transition:width .2s"></div>
      </div>
      <p>
        <button class="button button-primary button-hero" id="tj-start">Delete all Uncategorized now</button>
        <span id="tj-status" style="margin-left:12px"></span>
      </p>
      <p id="tj-done" style="display:none;color:#1a7f37;font-weight:600">
        ✅ Done. You can now deactivate &amp; delete this "Uncategorized Purge" plugin,
        then purge the LiteSpeed cache.</p>
      <script>
      (function(){
        var btn=document.getElementById('tj-start'),
            remEl=document.getElementById('tj-remaining'),
            bar=document.getElementById('tj-bar'),
            statusEl=document.getElementById('tj-status'),
            doneEl=document.getElementById('tj-done'),
            ajax=<?php echo json_encode(admin_url('admin-ajax.php')); ?>,
            nonce=<?php echo json_encode($nonce); ?>,
            start=parseInt(remEl.textContent.replace(/[^0-9]/g,''))||0, done=false;
        function run(){
          fetch(ajax,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},
            body:'action=tj_purge_batch&_n='+encodeURIComponent(nonce)})
          .then(function(r){return r.json();})
          .then(function(d){
            if(!d||!d.success){statusEl.textContent='Error — try again.';btn.disabled=false;return;}
            var rem=d.data.remaining;
            remEl.textContent=rem.toLocaleString();
            var pct=start>0?Math.max(0,Math.min(100,Math.round((start-rem)/start*100))):100;
            bar.style.width=pct+'%';
            statusEl.textContent=pct+'%';
            if(rem>0){run();}else{doneEl.style.display='block';statusEl.textContent='';btn.disabled=false;btn.textContent='Finished';}
          })
          .catch(function(){statusEl.textContent='Network hiccup — click to resume.';btn.disabled=false;});
        }
        btn.addEventListener('click',function(){
          if(!confirm('Permanently delete all Uncategorized job-posts? This cannot be undone.'))return;
          btn.disabled=true;doneEl.style.display='none';statusEl.textContent='Working…';run();
        });
      })();
      </script>
    </div>
    <?php
}

// ---- AJAX batch handler -----------------------------------------------------
add_action('wp_ajax_tj_purge_batch', function () {
    if (!current_user_can('manage_options')) wp_send_json_error('forbidden', 403);
    check_ajax_referer('tj_purge', '_n');
    @set_time_limit(60);
    tj_purge_delete_batch();
    $remaining = tj_purge_remaining();
    if ($remaining === 0) {
        // Fix the category's cached post count once we're done.
        $ttid = tj_purge_uncat_ttid();
        if ($ttid && function_exists('wp_update_term_count_now')) {
            wp_update_term_count_now(array($ttid), 'category');
        }
    }
    wp_send_json_success(array('remaining' => $remaining));
});
