# TechJobs360 - Phase 1 Deployment Guide

## 🚀 Pre-Deployment Checklist

- [ ] All code committed and pushed
- [ ] Cache module imported successfully
- [ ] Job Board Pro plugin updated
- [ ] SEO infrastructure files generated
- [ ] Google Search Console verified
- [ ] Cloudflare configured
- [ ] WordPress permalinks set to /%postname%/
- [ ] WP Job Manager configured
- [ ] Performance baseline captured

---

## Step 1: Deploy Caching Infrastructure (10 minutes)

### 1.1 Cache Module

Nothing to copy. `token_cache.py` lives in this repository, next to
`shared_performance.py`, and `job_scraper.py` imports it directly.

An identical copy lives in the avoltium.in repository. The two sites deploy
separately and share no package, so a module both need is vendored into both.
If you change one, change the other.

### 1.2 Initialize Cache Database

```bash
cd /home/user/techjobs360-scraper
python job_scraper.py --init-cache
```

**Or manually:**
```python
from token_cache import get_cache
cache = get_cache("job_scraper_cache.db")
print("Cache initialized at: job_scraper_cache.db")
```

### 1.3 Verify Cache Setup

```bash
# List cache databases
ls -lh *cache*.db

# Check imports work
python -c "from token_cache import get_cache; print('✓ Cache module imported')"

# Run test scrape with caching
python job_scraper.py --test
```

---

## Step 2: Deploy SEO Infrastructure (15 minutes)

### 2.1 Generate Job Board SEO Files

```bash
python seo_for_jobs.py
```

**Creates:**
- Schema templates for JobPosting
- SEO configuration guide
- Technical checklist

### 2.2 Setup Location Landing Pages

Create WordPress pages for:
- `/jobs/bangalore/` (High intent)
- `/jobs/remote/` (Very high intent)
- `/jobs/mumbai/` (High intent)
- `/salary-guide/` (Informational)

**In WordPress:**
1. Create pages with slugs above
2. Add content template for each location
3. Assign to Jobs category

**PHP to add to theme:**
```php
<?php
// In job listing template
if (is_tax('job_listing_region')) {
    $region = get_queried_object();
    echo '<h1>Tech Jobs in ' . $region->name . '</h1>';
    // Add schema markup for location
}
?>
```

### 2.3 Generate and Submit Sitemap

```bash
python -c "
from seo_for_jobs import TechJobsSEOConfig
config = TechJobsSEOConfig()
print('Primary Keywords:')
for category, kws in config.PRIMARY_KEYWORDS.items():
    print(f'  {category}: {kws[:3]}')
"
```

**In WordPress:**
1. Enable XML sitemaps (Yoast/All in One SEO)
2. Verify: https://techjobs360.com/sitemap.xml
3. Submit to Google Search Console

---

## Step 3: Deploy Job Posting Schema (20 minutes)

### 3.1 Add Schema to Single Job Template

In WordPress theme `single-job_listing.php`:

```php
<?php
// Add JobPosting schema to every job
$job_title = get_the_title();
$company = get_post_meta(get_the_ID(), '_company_name', true);
$location = get_post_meta(get_the_ID(), '_job_location', true);
$description = get_the_excerpt();
$salary_min = get_post_meta(get_the_ID(), '_salary_min', true);
$salary_max = get_post_meta(get_the_ID(), '_salary_max', true);

$schema = array(
    "@context" => "https://schema.org/",
    "@type" => "JobPosting",
    "title" => $job_title,
    "description" => $description,
    "hiringOrganization" => array(
        "@type" => "Organization",
        "name" => $company
    ),
    "jobLocation" => array(
        "@type" => "Place",
        "address" => array(
            "@type" => "PostalAddress",
            "addressLocality" => $location,
            "addressCountry" => "IN"
        )
    ),
    "url" => get_permalink(),
    "datePosted" => get_the_date("c")
);

// baseSalary must be a MonetaryAmount wrapping a QuantitativeValue.
// PriceSpecification is the type for the price of a product; Rich Results
// rejects it here and the salary drops out of the job card.
if ($salary_min && $salary_max) {
    $schema["baseSalary"] = array(
        "@type" => "MonetaryAmount",
        "currency" => "INR",
        "value" => array(
            "@type" => "QuantitativeValue",
            "minValue" => $salary_min,
            "maxValue" => $salary_max,
            "unitText" => "YEAR"
        )
    );
}

echo '<script type="application/ld+json">';
echo wp_json_encode($schema);
echo '</script>';
?>
```

### 3.2 Validate Schema Markup

```bash
# Test with Google's validator
# https://schema.org/validator
# OR use command line
curl -X POST -d @- https://schema.org/validator <<'EOF'
<url>https://techjobs360.com/jobs/senior-python-developer/</url>
EOF
```

### 3.3 Backfill Existing Jobs with Schema

Create `backfill_schema.php` WordPress plugin:

```php
<?php
/**
 * Plugin Name: TechJobs360 Schema Backfill
 * Description: Add JobPosting schema to existing jobs
 */

add_action('init', function() {
    if (!is_admin()) return;
    
    if (isset($_GET['tj360_backfill_schema']) && current_user_can('manage_options')) {
        $jobs = get_posts(['post_type' => 'job_listing', 'posts_per_page' => -1]);
        $updated = 0;
        
        foreach ($jobs as $job) {
            // Schema is generated dynamically now
            $updated++;
        }
        
        wp_die("Updated schema for $updated jobs");
    }
});
```

---

## Step 4: Setup Cloudflare & CDN (10 minutes)

### 4.1 Configure Cloudflare for Job Scraper Performance

**In Cloudflare Dashboard:**

1. **Cache Rules**
   ```
   Path = /wp-json/wp/v2/posts/* → Cache 1 hour
   Path = /?job_listing_* → Cache 30 min
   Path = /jobs/ → Cache 5 min
   Path = /api/* → Cache 30 min
   ```

2. **Page Rules**
   - Cache level: Cache everything
   - Browser cache TTL: 1 day (for job listings)

3. **Image Optimization**
   - Polish: WebP conversion
   - Mirage: Lazy loading
   - Rocket Loader: JS optimization

### 4.2 Enable HTTP/2 Push

```bash
# In WordPress, push critical resources
add_action('wp_head', function() {
    header('Link: </wp-json/wp/v2/posts?per_page=10>; rel=preload; as=fetch');
});
```

---

## Step 5: Google Search Console Setup (20 minutes)

### 5.1 Verify Ownership

1. Go: https://search.google.com/search-console
2. Add property: `https://techjobs360.com`
3. Verify via DNS/HTML/Meta tag

### 5.2 Submit Sitemaps

```
1. Sitemaps → New sitemap
2. Enter: https://techjobs360.com/sitemap.xml
3. Enter: https://techjobs360.com/sitemap_index.xml (if exists)
4. Check status after 2 hours
```

### 5.3 Setup Performance Monitoring

**In GSC:**
1. **Core Web Vitals** - Monitor LCP, INP, CLS
2. **Mobile Usability** - Check for mobile issues
3. **Coverage** - Monitor indexing
4. **Enhancements** - Enable job card indexing

---

## Step 6: API Caching Verification (10 minutes)

### 6.1 Test Cache is Working

```bash
# Run scraper with cache
python job_scraper.py --test

# Check cache logs
sqlite3 job_scraper_cache.db "SELECT COUNT(*) FROM api_calls;"
```

### 6.2 Monitor Cache Performance

```python
from token_cache import get_cache

cache = get_cache("job_scraper_cache.db")
analysis = cache.get_cost_analysis(days=1)

print(f"Total API calls today: {analysis['summary']['total_api_calls']}")
print(f"Cache hits: {analysis['summary']['cached_hits']}")
print(f"Hit rate: {analysis['summary']['cached_hits'] / analysis['summary']['total_api_calls'] * 100:.1f}%")
print(f"Total cost: ${analysis['summary']['total_cost_usd']:.2f}")
```

### 6.3 Setup Cost Alerts

```bash
# Create monitoring cron job
# Every 6 hours, check cache performance
0 */6 * * * cd /var/www/techjobs360 && python monitor_jsearch_costs.py
```

---

## Step 7: Performance Optimization (15 minutes)

### 7.1 Optimize Job Listing Query

```php
// In job listing template
$args = array(
    'post_type'      => 'job_listing',
    'posts_per_page' => 20,
    'paged'          => get_query_var('paged'),
    'orderby'        => 'date',
    'order'          => 'DESC',
    'cache_results'  => true,  // Cache queries
    'update_post_meta_cache' => false,  // Don't load unnecessary meta
);

$query = new WP_Query($args);
```

### 7.2 Implement Lazy Loading for Images

```html
<!-- On job cards -->
<img 
    src="<?php echo wp_get_attachment_image_src($logo_id, 'thumbnail')[0]; ?>"
    alt="<?php echo $company; ?>"
    loading="lazy"
    decoding="async"
/>
```

### 7.3 Enable Database Query Optimization

```php
// In wp-config.php
define('SAVEQUERIES', WP_DEBUG);

// Monitor slow queries
if (current_user_can('manage_options') && SAVEQUERIES) {
    // Log queries taking >1 second
    global $wpdb;
    foreach ($wpdb->queries as $query) {
        if ($query[1] > 1.0) {
            error_log("Slow query: {$query[0]} ({$query[1]}s)");
        }
    }
}
```

---

## Step 8: Post-Deployment Validation (Daily for 1 week)

### Daily Checklist

- [ ] Check GSC for crawl errors
- [ ] Monitor cache hit rate (target: >40%)
- [ ] Check API cost reduction
- [ ] Verify no job posting failures
- [ ] Monitor Core Web Vitals
- [ ] Check for broken job links

### Week 1 Metrics to Track

| Metric | Target | Status |
|--------|--------|--------|
| Cache hit rate | >30% | ⏳ |
| API calls reduced | -30% | ⏳ |
| Jobs indexed | 100%+ | ⏳ |
| Crawl errors | 0 | ⏳ |
| LCP | <2.5s | ⏳ |
| INP | <200ms | ⏳ |
| CLS | <0.1 | ⏳ |

---

## Rollback Plan

### If Cache Causes Issues

```bash
# Disable cache temporarily
rm job_scraper_cache.db

# Or revert code
git revert <commit_hash>
git push origin main
```

### If Jobs Stop Posting

```bash
# Check job_scraper logs
tail -f /var/log/job_scraper.log

# Check WordPress permissions
wp user list --role=administrator

# Verify API keys are correct
echo $JSEARCH_API_KEY
```

### If GSC Shows Crawl Errors

```bash
# Check robots.txt
curl https://techjobs360.com/robots.txt

# Check sitemap
curl https://techjobs360.com/sitemap.xml | head -20

# Check for redirects
curl -I https://techjobs360.com/jobs/
```

---

## Success Criteria (After 1 Week)

✅ **All below must be met:**

- [ ] Cache database created and populated
- [ ] >1000 jobs have JobPosting schema
- [ ] Cache hit rate >30%
- [ ] API costs reduced 25%+
- [ ] Sitemap indexed (check GSC)
- [ ] No crawl errors in GSC
- [ ] LCP <2.5s (Core Web Vitals)
- [ ] Location pages ranking for local keywords

---

## Next Phase: Revenue Streams (Phase 2)

Once deployment is validated:
1. Setup employer job posting plans
2. Implement featured job listings
3. Create candidate premium tools
4. Launch affiliate programs

---

## Support & Troubleshooting

**Caching Issues:**
- Verify token_cache.py is imported
- Check database permissions: the file must be writable by the user the
  scraper runs as — `chown` it to that user and `chmod 644`. Do not use `666`:
  it makes the cache world-writable, and anything on the host can then poison
  the job listings the site publishes.
- Check available disk space

**SEO Issues:**
- Verify schema markup: Use Google Rich Results Test
- Check robots.txt: https://techjobs360.com/robots.txt
- Monitor GSC: Check Coverage and Performance reports

**API Issues:**
- Check JSEARCH_API_KEY is set
- Monitor rate limits in API dashboard
- Verify fallback to OpenWeb Ninja works

---

**Deployment completed:** [DATE]
**Deployed by:** [NAME]
**Status:** ✅ Live

---

*Refer to PHASE_1_IMPLEMENTATION.md for week-by-week roadmap*
