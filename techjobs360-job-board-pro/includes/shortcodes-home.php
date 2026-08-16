<?php
/**
 * Homepage sections as shortcodes.
 *
 * Design decisions (vs. the pro-v9 sections these replace):
 *  - Everything is SERVER-rendered and cached in transients. No admin-ajax
 *    round-trip, no 2-screens-tall skeleton placeholders waiting for delayed
 *    JS, no layout shift, and the jobs are in the HTML for crawlers.
 *  - The category grid reads the live taxonomy ordered by count, so it always
 *    shows the categories that actually have jobs (Software Engineering,
 *    DevOps & SRE, Data & AI, …) instead of a hardcoded list of empty terms.
 *  - Stats are computed, not typed in.
 *
 * Use [tj360_home] for the whole page, or the individual sections:
 * [tj360_hero] [tj360_categories] [tj360_featured_jobs] [tj360_latest_jobs]
 * [tj360_companies] [tj360_stats] [tj360_cta]
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'init', function () {
	if ( ! tj360p_on( 'enable_home' ) ) {
		return;
	}
	add_shortcode( 'tj360_home', 'tj360p_sc_home' );
	add_shortcode( 'tj360_hero', 'tj360p_sc_hero' );
	add_shortcode( 'tj360_categories', 'tj360p_sc_categories' );
	add_shortcode( 'tj360_featured_jobs', 'tj360p_sc_featured' );
	add_shortcode( 'tj360_latest_jobs', 'tj360p_sc_latest' );
	add_shortcode( 'tj360_companies', 'tj360p_sc_companies' );
	add_shortcode( 'tj360_stats', 'tj360p_sc_stats' );
	add_shortcode( 'tj360_cta', 'tj360p_sc_cta' );
} );

function tj360p_sc_home() {
	return tj360p_sc_hero()
		. tj360p_sc_categories()
		. tj360p_sc_featured()
		. tj360p_sc_latest()
		. tj360p_sc_companies()
		. tj360p_sc_cta();
}

/* ─── Stats (computed, cached) ───────────────────────────────────────────── */

function tj360p_get_stats() {
	return tj360p_cache_get( 'stats', tj360p_opt( 'cache_ttl_terms' ), function () {
		$jobs      = wp_count_posts( 'job_listing' );
		$companies = (int) $GLOBALS['wpdb']->get_var(
			$GLOBALS['wpdb']->prepare(
				"SELECT COUNT(DISTINCT pm.meta_value) FROM {$GLOBALS['wpdb']->postmeta} pm
				 INNER JOIN {$GLOBALS['wpdb']->posts} p ON p.ID = pm.post_id
				 WHERE pm.meta_key = %s AND pm.meta_value != '' AND p.post_status = 'publish' AND p.post_type = 'job_listing'",
				TJ360P_META_COMPANY
			)
		);
		$regions = wp_count_terms( array( 'taxonomy' => TJ360P_TAX_REGION, 'hide_empty' => true ) );
		return array(
			'jobs'      => (int) ( $jobs->publish ?? 0 ),
			'companies' => $companies,
			'regions'   => is_wp_error( $regions ) ? 0 : (int) $regions,
		);
	} );
}

function tj360p_sc_stats() {
	$s = tj360p_get_stats();
	ob_start();
	?>
	<div class="tj-hero__stats" role="list">
		<div class="tj-hero__stat" role="listitem"><span class="tj-hero__stat-number"><?php echo esc_html( number_format_i18n( $s['jobs'] ) ); ?>+</span><span class="tj-hero__stat-label"><?php esc_html_e( 'Active Jobs', 'tj360p' ); ?></span></div>
		<div class="tj-hero__stat" role="listitem"><span class="tj-hero__stat-number"><?php echo esc_html( number_format_i18n( $s['companies'] ) ); ?>+</span><span class="tj-hero__stat-label"><?php esc_html_e( 'Companies', 'tj360p' ); ?></span></div>
		<div class="tj-hero__stat" role="listitem"><span class="tj-hero__stat-number"><?php echo esc_html( number_format_i18n( $s['regions'] ) ); ?>+</span><span class="tj-hero__stat-label"><?php esc_html_e( 'Locations', 'tj360p' ); ?></span></div>
	</div>
	<?php
	return ob_get_clean();
}

/* ─── Hero + search ─────────────────────────────────────────────────────── */

function tj360p_sc_hero( $atts = array() ) {
	$atts = shortcode_atts( array(
		'title'    => __( 'Find Your Next <span class="tj-hero__title-accent">Tech Role</span>', 'tj360p' ),
		'subtitle' => __( 'Off-campus drives, fresher openings, and senior tech roles — Indian startups, MNCs, and global remote employers.', 'tj360p' ),
	), $atts, 'tj360_hero' );

	$jobs_url = tj360p_jobs_page_url();

	// Quick chips: top 4 categories + evergreen searches, all real destinations.
	$chips = array();
	foreach ( array_slice( tj360p_get_categories( 4 ), 0, 4 ) as $c ) {
		$chips[ $c['name'] ] = $c['url'];
	}
	$chips[ __( 'Fresher Jobs', 'tj360p' ) ] = add_query_arg( 'search_category', 'fresher', $jobs_url );
	$chips[ __( 'Remote', 'tj360p' ) ]       = add_query_arg( 'search_keywords', 'remote', $jobs_url );

	ob_start();
	?>
	<section class="tj-hero" aria-label="<?php esc_attr_e( 'Job search', 'tj360p' ); ?>">
		<div class="tj-hero__content">
			<h1 class="tj-hero__title"><?php echo wp_kses_post( $atts['title'] ); ?></h1>
			<p class="tj-hero__subtitle"><?php echo esc_html( $atts['subtitle'] ); ?></p>
			<form class="tj-search-box" action="<?php echo esc_url( $jobs_url ); ?>" method="get" role="search">
				<label class="tj-search-box__field">
					<svg class="tj-search-box__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
					<span class="screen-reader-text"><?php esc_html_e( 'Keywords', 'tj360p' ); ?></span>
					<input type="text" name="search_keywords" placeholder="<?php esc_attr_e( 'Job title, skill, or company…', 'tj360p' ); ?>">
				</label>
				<label class="tj-search-box__field">
					<svg class="tj-search-box__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/></svg>
					<span class="screen-reader-text"><?php esc_html_e( 'Location', 'tj360p' ); ?></span>
					<input type="text" name="search_location" placeholder="<?php esc_attr_e( 'City, country, or Remote', 'tj360p' ); ?>">
				</label>
				<button type="submit" class="tj-search-box__btn">
					<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
					<?php esc_html_e( 'Search Jobs', 'tj360p' ); ?>
				</button>
			</form>
			<div class="tj-hero__tags">
				<span class="tj-hero__tags-label"><?php esc_html_e( 'Popular:', 'tj360p' ); ?></span>
				<?php foreach ( $chips as $label => $url ) : ?>
					<a class="tj-tag" href="<?php echo esc_url( $url ); ?>"><?php echo esc_html( $label ); ?></a>
				<?php endforeach; ?>
			</div>
			<?php echo tj360p_sc_stats(); // phpcs:ignore WordPress.Security.EscapeOutput ?>
		</div>
	</section>
	<?php
	return ob_get_clean();
}

function tj360p_jobs_page_url() {
	// On this WP install the WPJM option job_manager_jobs_page_id got set
	// to the FRONT page's post ID by mistake — get_permalink() then
	// resolved every "View All Jobs" / "Browse Jobs" / "View all categories
	// & jobs" button on the homepage to home_url() itself, so clicking any
	// of them looked like it did nothing (and Google's on-page search
	// overlay grabbed the click, dumping users into a WP-post search
	// results page rendered with Astra's default white cards + "admin /
	// DATE" byline). Guard: if the option resolves to the front page,
	// fall through to /jobs/ (which exists, serves tj-jcards, and is what
	// a "browse all" button should mean).
	$page_id = (int) get_option( 'job_manager_jobs_page_id' );
	if ( $page_id ) {
		$url = get_permalink( $page_id );
		if ( $url ) {
			$normalized = untrailingslashit( $url );
			$front_id   = (int) get_option( 'page_on_front' );
			$is_front   = ( $front_id && $page_id === $front_id )
				|| $normalized === untrailingslashit( home_url( '/' ) );
			if ( ! $is_front ) {
				return $url;
			}
		}
	}
	return home_url( '/jobs/' );
}

/* ─── Categories (always visible, live counts) ──────────────────────────── */

function tj360p_sc_categories( $atts = array() ) {
	$atts = shortcode_atts( array(
		'count' => tj360p_opt( 'categories_count' ),
		'title' => __( 'Browse by Category', 'tj360p' ),
	), $atts, 'tj360_categories' );

	$cats = tj360p_get_categories( (int) $atts['count'] );
	if ( ! $cats ) {
		return '';
	}

	ob_start();
	?>
	<section class="tj-section tj-section--categories">
		<header class="tj-section__header">
			<h2 class="tj-section__title"><?php echo esc_html( $atts['title'] ); ?></h2>
			<p class="tj-section__subtitle"><?php esc_html_e( 'Every category below has live openings right now.', 'tj360p' ); ?></p>
		</header>
		<div class="tj-categories-grid">
			<?php foreach ( $cats as $i => $c ) :
				$vis = tj360p_category_visual( $c['name'], $i ); ?>
				<a class="tj-category-card" href="<?php echo esc_url( $c['url'] ); ?>" style="--cat-color:<?php echo esc_attr( $vis['color'] ); ?>">
					<span class="tj-category-card__icon"><?php echo $vis['svg']; // phpcs:ignore WordPress.Security.EscapeOutput ?></span>
					<span class="tj-category-card__info">
						<span class="tj-category-card__name"><?php echo esc_html( $c['name'] ); ?></span>
						<span class="tj-category-card__count"><?php echo esc_html( sprintf( _n( '%s open job', '%s open jobs', $c['count'], 'tj360p' ), number_format_i18n( $c['count'] ) ) ); ?></span>
					</span>
					<svg class="tj-category-card__arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>
				</a>
			<?php endforeach; ?>
		</div>
		<p class="tj-section__more"><a class="tj-btn tj-btn--outline" href="<?php echo esc_url( tj360p_jobs_page_url() ); ?>"><?php esc_html_e( 'View all categories & jobs', 'tj360p' ); ?></a></p>
	</section>
	<?php
	return ob_get_clean();
}

/* ─── Featured jobs ─────────────────────────────────────────────────────── */

function tj360p_sc_featured( $atts = array() ) {
	$atts  = shortcode_atts( array( 'count' => tj360p_opt( 'featured_count' ) ), $atts, 'tj360_featured_jobs' );
	$count = max( 1, (int) $atts['count'] );

	$html = tj360p_cache_get( 'featured_' . $count, tj360p_opt( 'cache_ttl' ), function () use ( $count ) {
		$posts = tj360p_query_jobs( array(
			'posts_per_page' => $count,
			'meta_key'       => TJ360P_META_FEATURED,
			'meta_value'     => '1',
		) );
		if ( ! $posts ) {
			return '';
		}
		$cards = '';
		foreach ( $posts as $p ) {
			$cards .= tj360p_render_job_card( tj360p_job_data( $p ), 'tile' );
		}
		return $cards;
	} );

	if ( '' === $html ) {
		return ''; // no featured jobs -> no half-empty orange section
	}

	ob_start();
	?>
	<section class="tj-section tj-featured-section">
		<header class="tj-section__header tj-section__header-row">
			<div>
				<h2 class="tj-section__title">⭐ <?php esc_html_e( 'Featured Jobs', 'tj360p' ); ?></h2>
				<p class="tj-section__subtitle"><?php esc_html_e( 'Hand-picked opportunities from companies hiring now', 'tj360p' ); ?></p>
			</div>
			<a class="tj-btn tj-btn--outline" href="<?php echo esc_url( home_url( '/post-a-job/' ) ); ?>"><?php esc_html_e( 'Get Featured', 'tj360p' ); ?></a>
		</header>
		<div class="tj-featured-grid"><?php echo $html; // phpcs:ignore WordPress.Security.EscapeOutput ?></div>
	</section>
	<?php
	return ob_get_clean();
}

/* ─── Latest jobs (server-rendered, chip filters link to real archives) ──── */

function tj360p_sc_latest( $atts = array() ) {
	$atts  = shortcode_atts( array( 'count' => tj360p_opt( 'latest_count' ) ), $atts, 'tj360_latest_jobs' );
	$count = max( 1, (int) $atts['count'] );

	// Cached as an array of cards, not one blob, so the in-feed ad can be
	// spliced between two of them. New cache key: an older install's cached
	// string must not be read back where an array is expected.
	$cards = tj360p_cache_get( 'latest_cards_v2_' . $count, tj360p_opt( 'cache_ttl' ), function () use ( $count ) {
		$posts = tj360p_query_jobs( array( 'posts_per_page' => $count ) );
		$out   = array();
		foreach ( $posts as $p ) {
			$out[] = tj360p_render_job_card( tj360p_job_data( $p ), 'row' );
		}
		return $out;
	} );

	if ( ! is_array( $cards ) || ! $cards ) {
		return '';
	}

	// Ad markup is spliced outside the cache: the units are cheap to build and
	// keeping them out of the transient means toggling a slot in settings takes
	// effect without waiting for the job list cache to expire.
	$cards = tj360p_ads_splice_into_list( $cards );

	// Chips are plain links to the type archives — filtering happens on a page
	// designed for it, not by re-querying the homepage.
	$type_terms = tj360p_cache_get( 'type_terms', tj360p_opt( 'cache_ttl_terms' ), function () {
		$terms = get_terms( array( 'taxonomy' => TJ360P_TAX_TYPE, 'hide_empty' => true, 'orderby' => 'count', 'order' => 'DESC', 'number' => 5 ) );
		if ( is_wp_error( $terms ) ) {
			return array();
		}
		$out = array();
		foreach ( $terms as $t ) {
			$out[] = array( 'name' => $t->name, 'url' => tj360p_term_url( $t, TJ360P_TAX_TYPE ) );
		}
		return $out;
	} );

	ob_start();
	?>
	<section class="tj-section tj-latest-section">
		<header class="tj-section__header tj-section__header-row">
			<div>
				<h2 class="tj-section__title"><?php esc_html_e( 'Latest Jobs', 'tj360p' ); ?></h2>
				<p class="tj-section__subtitle"><span class="tj-pulse-dot" aria-hidden="true"></span> <?php esc_html_e( 'Fresh listings, updated all day', 'tj360p' ); ?></p>
			</div>
			<?php if ( $type_terms ) : ?>
				<nav class="tj-filter-chips" aria-label="<?php esc_attr_e( 'Browse by job type', 'tj360p' ); ?>">
					<?php foreach ( $type_terms as $t ) : ?>
						<a class="tj-chip" href="<?php echo esc_url( $t['url'] ); ?>"><?php echo esc_html( $t['name'] ); ?></a>
					<?php endforeach; ?>
				</nav>
			<?php endif; ?>
		</header>
		<div class="tj-jobs-list"><?php echo $cards; // phpcs:ignore WordPress.Security.EscapeOutput ?></div>
		<p class="tj-section__more"><a class="tj-btn" href="<?php echo esc_url( tj360p_jobs_page_url() ); ?>"><?php esc_html_e( 'View All Jobs', 'tj360p' ); ?> →</a></p>
	</section>
	<?php
	return ob_get_clean();
}

/* ─── Top companies ─────────────────────────────────────────────────────── */

function tj360p_sc_companies( $atts = array() ) {
	$atts  = shortcode_atts( array( 'count' => tj360p_opt( 'companies_count' ) ), $atts, 'tj360_companies' );
	$count = max( 1, (int) $atts['count'] );

	$companies = tj360p_cache_get( 'companies_' . $count, tj360p_opt( 'cache_ttl_terms' ), function () use ( $count ) {
		global $wpdb;
		return $wpdb->get_results( $wpdb->prepare(
			"SELECT pm.meta_value AS company, COUNT(*) AS jobs
			 FROM {$wpdb->postmeta} pm
			 INNER JOIN {$wpdb->posts} p ON p.ID = pm.post_id
			 WHERE pm.meta_key = %s AND pm.meta_value != ''
			   AND p.post_status = 'publish' AND p.post_type = 'job_listing'
			 GROUP BY pm.meta_value ORDER BY jobs DESC LIMIT %d",
			TJ360P_META_COMPANY,
			$count
		), ARRAY_A );
	} );

	if ( ! $companies ) {
		return '';
	}

	ob_start();
	?>
	<section class="tj-section tj-companies-section">
		<header class="tj-section__header">
			<h2 class="tj-section__title"><?php esc_html_e( 'Top Companies Hiring', 'tj360p' ); ?></h2>
			<p class="tj-section__subtitle"><?php esc_html_e( 'Companies with the most open positions right now', 'tj360p' ); ?></p>
		</header>
		<div class="tj-companies-grid">
			<?php foreach ( $companies as $c ) :
				$url = add_query_arg( 'search_keywords', rawurlencode( $c['company'] ), tj360p_jobs_page_url() ); ?>
				<a class="tj-company-card" href="<?php echo esc_url( $url ); ?>">
					<?php echo tj360p_initials_logo( $c['company'] ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
					<span class="tj-company-card__name"><?php echo esc_html( $c['company'] ); ?></span>
					<span class="tj-company-card__count"><?php echo esc_html( sprintf( _n( '%s open role', '%s open roles', $c['jobs'], 'tj360p' ), number_format_i18n( $c['jobs'] ) ) ); ?></span>
				</a>
			<?php endforeach; ?>
		</div>
	</section>
	<?php
	return ob_get_clean();
}

/* ─── CTA ───────────────────────────────────────────────────────────────── */

function tj360p_sc_cta( $atts = array() ) {
	$atts = shortcode_atts( array(
		'title' => __( 'Hire the Best Tech Talent', 'tj360p' ),
		'text'  => __( 'Reach thousands of engineers, from freshers to senior architects, actively browsing relevant roles.', 'tj360p' ),
	), $atts, 'tj360_cta' );
	ob_start();
	?>
	<section class="tj-cta-section">
		<h2 class="tj-section__title"><?php echo esc_html( $atts['title'] ); ?></h2>
		<p><?php echo esc_html( $atts['text'] ); ?></p>
		<p class="tj-cta-section__actions">
			<a class="tj-btn tj-btn--inverse" href="<?php echo esc_url( home_url( '/post-a-job/' ) ); ?>"><?php esc_html_e( 'Post a Job', 'tj360p' ); ?></a>
			<a class="tj-btn tj-btn--outline" href="<?php echo esc_url( tj360p_jobs_page_url() ); ?>"><?php esc_html_e( 'Browse Jobs', 'tj360p' ); ?></a>
		</p>
	</section>
	<?php
	return ob_get_clean();
}
