/**
 * TJ360 - load ads and trackers after the first scroll or tap (site_ops.py delay-3p).
 * Added 23 Nov 2026, approved by Arun (speed item 26).
 *
 * Lighthouse, 23 Nov (phone): Google ads, the consent script they pull in
 * (Funding Choices), Google Tag Manager and Webpushr held the main thread for
 * 0.4-0.8 s on every page. Their <script src> tags are rewritten to
 * type="tj360/delay" and started on the visitor's first scroll, tap, key or
 * mouse move (TJ360_DELAY_MS > 0 adds a timer fallback; off since a 6 s timer
 * fired inside Google's phone test and cost /jobs/ and job pages 15-30 points). Inline calls such as
 * (adsbygoogle = window.adsbygoogle || []).push({}) and the gtag() queue only
 * fill arrays, so nothing is lost: the scripts read the queue when they start.
 *
 * Undo: deactivate this snippet (site_ops.py delay-3p-off), then purge the cache.
 */
if ( ! defined( 'TJ360_DELAY_MS' ) ) {
    define( 'TJ360_DELAY_MS', 0 );
}

add_action( 'template_redirect', function () {
    if ( is_admin() || wp_doing_ajax() || is_feed() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
        return;
    }
    ob_start( function ( $html ) {
        if ( stripos( $html, '<html' ) === false ) {
            return $html;
        }
        $hosts = '(?:pagead2\.googlesyndication\.com|googletagmanager\.com|fundingchoicesmessages\.google\.com|cdn\.webpushr\.com|webpushr\.com)';
        $html = preg_replace_callback(
            '#<script\b([^>]*?)\bsrc=(["\'])(https?:)?//[^"\']*' . $hosts . '[^"\']*\2([^>]*)>#i',
            function ( $m ) {
                $tag = $m[0];
                if ( stripos( $tag, 'tj360/delay' ) !== false ) {
                    return $tag;
                }
                $tag = preg_replace( '#\stype=(["\'])[^"\']*\1#i', '', $tag );
                $tag = preg_replace( '#\bsrc=#i', 'data-tj360-src=', $tag, 1 );
                return str_replace( '<script', '<script type="tj360/delay"', $tag );
            },
            $html
        );
        // Webpushr's loader is an inline script that adds cdn.webpushr.com/app.min.js itself.
        $html = preg_replace_callback(
            '#<script\b((?:(?!\bsrc=)[^>])*)>((?:(?!</script>).)*?webpushr(?:(?!</script>).)*)</script>#is',
            function ( $m ) {
                if ( stripos( $m[1], 'tj360/delay' ) !== false || stripos( $m[1], 'ld+json' ) !== false ) {
                    return $m[0];
                }
                $attrs = preg_replace( '#\stype=(["\'])[^"\']*\1#i', '', $m[1] );
                return '<script type="tj360/delay"' . $attrs . '>' . $m[2] . '</script>';
            },
            $html
        );
        $loader = '<script>(function(){var d=false;function go(){if(d)return;d=true;'
            . 'document.querySelectorAll(\'script[type="tj360/delay"]\').forEach(function(o){var s=document.createElement("script");'
            . 'for(var i=0;i<o.attributes.length;i++){var a=o.attributes[i];if(a.name!=="type"&&a.name!=="data-tj360-src")s.setAttribute(a.name,a.value);}'
            . 'var u=o.getAttribute("data-tj360-src");if(u){s.src=u;s.async=true;}else{s.text=o.text;}o.parentNode.replaceChild(s,o);});}'
            . '["scroll","touchstart","pointerdown","keydown","mousemove","wheel"].forEach(function(e){addEventListener(e,go,{once:true,passive:true});});'
            . ( TJ360_DELAY_MS > 0 ? 'setTimeout(go,' . (int) TJ360_DELAY_MS . ');' : '' ) . '})();</script>';
        return preg_replace( '#</body>#i', $loader . '</body>', $html, 1 );
    } );
}, 0 );
