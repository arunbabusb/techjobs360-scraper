<?php
/**
 * TechJobs360 Job Single Template
 * Gives an individual job post the same header, footer, fonts, and branding as the
 * portal homepage, instead of falling through to the site theme's generic post layout.
 */
$tj_job_id = get_the_ID();
$tj_job_title = get_the_title();
$tj_company = get_post_meta($tj_job_id, '_company_name', true)
    ?: tj_pro_extract_field(get_the_content(), ['Employer / Company:', 'Hiring Enterprise:', 'Employer:', 'Company:'])
    ?: 'Verified Tech Partner';
$tj_location = get_post_meta($tj_job_id, '_job_location', true)
    ?: tj_pro_extract_field(get_the_content(), ['Work Location:', 'Primary Location:', 'Location:'])
    ?: 'India / Remote';
$tj_salary = get_post_meta($tj_job_id, 'fsp_salary', true)
    ?: tj_pro_extract_field(get_the_content(), ['Annual CTC Package:', 'Compensation Range:', 'CTC Package:', 'Salary:']);
?>
<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0">
  <title><?php echo esc_html(wp_get_document_title()); ?></title>

  <?php
  $tj_meta_desc = wp_strip_all_tags(get_the_excerpt() ?: get_the_content());
  $tj_meta_desc = mb_substr($tj_meta_desc, 0, 160);
  $tj_canonical = get_permalink();
  $tj_site_name = get_bloginfo('name');
  if (!tj_pro_seo_plugin_active()) :
  ?>
  <meta name="description" content="<?php echo esc_attr($tj_meta_desc); ?>">
  <link rel="canonical" href="<?php echo esc_url($tj_canonical); ?>">

  <!-- Open Graph -->
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="<?php echo esc_attr($tj_site_name); ?>">
  <meta property="og:title" content="<?php echo esc_attr(wp_get_document_title()); ?>">
  <meta property="og:description" content="<?php echo esc_attr($tj_meta_desc); ?>">
  <meta property="og:url" content="<?php echo esc_url($tj_canonical); ?>">

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="<?php echo esc_attr(wp_get_document_title()); ?>">
  <meta name="twitter:description" content="<?php echo esc_attr($tj_meta_desc); ?>">
  <?php endif; ?>

  <!-- Google AdSense -->
  <?php
  $ad_client = get_option('tjads_pub_id', 'ca-pub-8459363476525914');
  if ($ad_client) : ?>
    <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=<?php echo esc_attr($ad_client); ?>" crossorigin="anonymous"></script>
  <?php endif; ?>

  <?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>

  <!-- Top Sticky Navigation Header (matches the portal homepage) -->
  <header class="tj-header" role="banner">
    <div class="tj-container">
      <div class="tj-header-inner">
        <a href="<?php echo esc_url(home_url('/')); ?>" class="tj-logo-group" aria-label="TechJobs360 Home">
          <div class="tj-logo-icon" aria-hidden="true">360</div>
          <div class="tj-logo-text">TechJobs<span>360</span></div>
        </a>

        <nav role="navigation" aria-label="Primary Navigation">
          <ul class="tj-nav-links">
            <li><a class="tj-nav-btn active" href="<?php echo esc_url(home_url('/#jobs')); ?>">💼 Verified Jobs</a></li>
            <li><a class="tj-nav-btn" href="<?php echo esc_url(home_url('/#mnc')); ?>">🏢 2026 MNC Drives</a></li>
            <li><a class="tj-nav-btn" href="<?php echo esc_url(home_url('/#calculator')); ?>">💰 Salary & Tax Calc</a></li>
            <li><a class="tj-nav-btn" href="<?php echo esc_url(home_url('/#resume')); ?>">📄 ATS Resume Builder</a></li>
          </ul>
        </nav>

        <div class="tj-header-actions">
          <a class="saved-pill-btn" href="<?php echo esc_url(home_url('/#saved')); ?>" title="View Saved Jobs" aria-label="Saved Jobs">
            <span>❤️</span>
          </a>
        </div>
      </div>
    </div>
  </header>

  <main role="main">
    <div class="tj-container" style="max-width: 860px; padding-top: 2rem; padding-bottom: 3rem;">

      <!-- Breadcrumb -->
      <div style="margin-bottom: 1.25rem; font-size: 0.85rem;">
        <a href="<?php echo esc_url(home_url('/#jobs')); ?>" style="color: var(--text-muted); text-decoration: none;">← All Verified Jobs</a>
      </div>

      <!-- Job Header Card -->
      <div style="background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); padding: 1.5rem; margin-bottom: 1.5rem; box-shadow: var(--shadow-sm);">
        <h1 style="font-size: clamp(1.4rem, 3vw, 1.9rem); margin-bottom: 0.75rem; line-height: 1.3;"><?php echo esc_html($tj_job_title); ?></h1>
        <div class="tj-meta-pills">
          <span class="tj-pill tj-pill-ctc">🏢 <?php echo esc_html($tj_company); ?></span>
          <?php if ($tj_salary) : ?>
            <span class="tj-pill tj-pill-ctc">💰 <?php echo esc_html($tj_salary); ?></span>
          <?php endif; ?>
          <span class="tj-pill tj-pill-loc">📍 <?php echo esc_html($tj_location); ?></span>
          <span class="tj-pill tj-pill-batch">⏰ <?php echo esc_html(human_time_diff(get_the_time('U'), current_time('timestamp'))); ?> ago</span>
        </div>
      </div>

      <!-- Sidebar Display Ad (auto-collapses if unfilled) -->
      <div class="tj-ad-wrap" style="margin-bottom: 1.5rem; padding: 0.75rem; background: #F8FAFC; border: 1px dashed var(--border-strong); border-radius: var(--radius-md); text-align: center;">
        <div style="font-size: 0.7rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase; margin-bottom: 0.35rem;">Sponsored</div>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="<?php echo esc_attr(get_option('tjads_pub_id', 'ca-pub-8459363476525914')); ?>"
             data-ad-slot="<?php echo esc_attr(get_option('tjads_slot_display', '9876543210')); ?>"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
      </div>

      <!-- Job Body (the pipeline's rich generated content) -->
      <article class="tj-job-article">
        <?php the_content(); ?>
      </article>

      <!-- Bottom CTA -->
      <div style="text-align: center; margin: 2rem 0;">
        <a href="<?php echo esc_url(home_url('/#jobs')); ?>" class="tj-search-btn" style="text-decoration: none; display: inline-block;">← Browse All Verified Tech Jobs</a>
      </div>
    </div>
  </main>

  <!-- Footer (matches the portal homepage) -->
  <footer style="margin-top: 3rem; background: var(--bg-surface); border-top: 1px solid var(--border-subtle); padding: 2.5rem 0 2rem 0;" role="contentinfo">
    <div class="tj-container">
      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.5rem; margin-bottom: 2rem;">
        <div>
          <div class="tj-logo-group" style="margin-bottom: 0.5rem;">
            <div class="tj-logo-icon">360</div>
            <div class="tj-logo-text">TechJobs<span>360</span></div>
          </div>
          <p style="font-size: 0.85rem; color: var(--text-secondary); line-height: 1.5;">Direct verified tech hiring drives, statutory tax breakdowns, and ATS CV optimization.</p>
        </div>

        <div>
          <h4 style="font-size: 0.95rem; margin-bottom: 0.5rem;">Career Tools</h4>
          <ul style="list-style: none; display: flex; flex-direction: column; gap: 0.35rem; font-size: 0.85rem;">
            <li><a href="<?php echo esc_url(home_url('/#calculator')); ?>">In-Hand Salary Calculator</a></li>
            <li><a href="<?php echo esc_url(home_url('/#resume')); ?>">Single-Column ATS Resume Builder</a></li>
          </ul>
        </div>

        <div>
          <h4 style="font-size: 0.95rem; margin-bottom: 0.5rem;">E-E-A-T Guarantee</h4>
          <p style="font-size: 0.8rem; color: var(--text-muted); line-height: 1.4; margin-bottom: 0.35rem;"><strong>Zero-Fee Guarantee:</strong> We never charge candidates.</p>
          <p style="font-size: 0.8rem; color: var(--text-muted); line-height: 1.4;"><strong>Fact-Checked:</strong> Direct corporate portal links only.</p>
        </div>
      </div>

      <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem; padding-top: 1.25rem; border-top: 1px solid var(--border-subtle); font-size: 0.8rem; color: var(--text-muted);">
        <div>© <?php echo esc_html(date('Y')); ?> TechJobs360.com</div>
        <div style="display: flex; gap: 1rem; flex-wrap: wrap;">
          <a href="<?php echo esc_url(tj_pro_page_url('editorial-policy')); ?>">Editorial Policy</a>
          <a href="<?php echo esc_url(tj_pro_page_url('privacy-policy')); ?>">Privacy Policy</a>
          <a href="<?php echo esc_url(tj_pro_page_url('terms-of-service')); ?>">Terms of Service</a>
          <a href="<?php echo esc_url(home_url('/sitemap.xml')); ?>">XML Sitemap</a>
        </div>
      </div>
    </div>
  </footer>

  <?php wp_footer(); ?>
</body>
</html>
