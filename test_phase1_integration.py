"""
Phase 1 Integration Tests - TechJobs360
Tests job scraper caching, SEO infrastructure, and performance optimizations
"""

import unittest
import json
import os
import tempfile
from pathlib import Path

try:
    from seo_for_jobs import (
        JobPostingSchema, LocationLandingPageSchema, TechJobsSEOConfig,
        CareerGuideSchema, SalaryDataSchema
    )
    SEO_AVAILABLE = True
except ImportError:
    SEO_AVAILABLE = False

try:
    from token_cache import TokenCache
    CACHE_AVAILABLE = True
except ImportError:
    CACHE_AVAILABLE = False


class TestJobResultCache(unittest.TestCase):
    """The cache job_scraper puts JSearch results in.

    token_cache.py is vendored from the avoltium.in repository. These cover
    the behaviour job_scraper depends on -- chiefly that the 24-hour TTL on a
    job listing actually expires, which it did not before.
    """

    def setUp(self):
        """Point the cache at a throwaway SQLite file for this test."""
        if not CACHE_AVAILABLE:
            self.skipTest("token_cache module not available")
        handle = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        handle.close()
        self.db_path = handle.name
        self.cache = TokenCache(self.db_path)

    def tearDown(self):
        """Delete the throwaway SQLite file."""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_results_round_trip(self):
        """A cached payload comes back byte for byte."""
        payload = json.dumps([{"title": "Backend Engineer"}])
        self.cache.cache_content("jsearch:python:Bangalore", payload,
                                 {"location": "Bangalore"}, ttl_days=1)
        self.assertEqual(
            self.cache.get_cached_content("jsearch:python:Bangalore",
                                          {"location": "Bangalore"}),
            payload)

    def test_ttl_expires(self):
        """An expired entry is a miss, so the scraper refetches.

        This is the one that matters: expiry used to be stored as an ISO
        timestamp and compared as a bare string against SQLite's
        datetime('now'), which uses a space where ISO puts a "T". "T" sorts
        after a space, so nothing ever expired and a day-old listing would
        have been served indefinitely.
        """
        self.cache.cache_content("jsearch:stale:x", "[]", {}, ttl_days=0)
        self.assertIsNone(self.cache.get_cached_content("jsearch:stale:x", {}))

    def test_separate_databases_get_separate_caches(self):
        """get_cache is keyed by path.

        The deployment guide opens "job_scraper_cache.db" by name; a single
        global instance would have handed back whichever file was opened
        first.
        """
        from token_cache import get_cache
        other = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        other.close()
        try:
            self.assertIsNot(get_cache(self.db_path), get_cache(other.name))
            self.assertEqual(get_cache(other.name).db_path, other.name)
        finally:
            os.remove(other.name)


class TestJobPostingSchema(unittest.TestCase):
    """Test JobPosting schema generation"""

    def setUp(self):
        """Skip the class when the SEO module is not importable."""
        if not SEO_AVAILABLE:
            self.skipTest("seo_for_jobs module not available")

    def test_basic_job_posting_schema(self):
        """Test basic JobPosting schema generation"""
        schema = JobPostingSchema.generate(
            job_title="Senior Python Developer",
            company_name="TCS",
            job_location="Bangalore, India",
            job_url="https://techjobs360.com/jobs/senior-python-dev/",
            description="We're looking for experienced Python developers"
        )

        self.assertEqual(schema['@type'], 'JobPosting')
        self.assertEqual(schema['title'], 'Senior Python Developer')
        self.assertEqual(schema['hiringOrganization']['name'], 'TCS')
        self.assertIn('url', schema)

    def test_job_posting_with_salary(self):
        """Test JobPosting schema with salary information"""
        schema = JobPostingSchema.generate(
            job_title="Backend Developer",
            company_name="Amazon",
            job_location="Delhi",
            job_url="https://techjobs360.com/jobs/backend-dev/",
            description="Looking for backend engineers",
            salary_min=1200000,
            salary_max=1800000,
            currency="INR"
        )

        self.assertIn('baseSalary', schema)
        self.assertEqual(schema['baseSalary']['@type'], 'MonetaryAmount')
        self.assertEqual(schema['baseSalary']['currency'], 'INR')
        self.assertEqual(schema['baseSalary']['value']['@type'], 'QuantitativeValue')
        self.assertEqual(schema['baseSalary']['value']['minValue'], 1200000)
        self.assertEqual(schema['baseSalary']['value']['maxValue'], 1800000)
        self.assertEqual(schema['baseSalary']['value']['unitText'], 'YEAR')

    def test_job_posting_with_experience_level(self):
        """Test JobPosting with experience level"""
        schema = JobPostingSchema.generate(
            job_title="Junior React Developer",
            company_name="Startup",
            job_location="Bangalore",
            job_url="https://techjobs360.com/jobs/junior-react/",
            description="Entry level React position",
            experience_level="ENTRY_LEVEL"
        )

        self.assertIn('experienceLevel', schema)
        self.assertEqual(schema['experienceLevel'], 'ENTRY_LEVEL')

    def test_job_posting_with_skills(self):
        """Test JobPosting with required skills"""
        skills = ["Python", "Django", "PostgreSQL", "AWS"]
        schema = JobPostingSchema.generate(
            job_title="Full Stack Developer",
            company_name="Tech Corp",
            job_location="Mumbai",
            job_url="https://techjobs360.com/jobs/full-stack/",
            description="Full stack position",
            skills=skills
        )

        self.assertIn('skills', schema)
        self.assertEqual(schema['skills'], skills)

    def test_job_posting_with_work_mode(self):
        """Test JobPosting with work mode information"""
        schema = JobPostingSchema.generate(
            job_title="Remote DevOps Engineer",
            company_name="GlobalTech",
            job_location="Remote",
            job_url="https://techjobs360.com/jobs/devops-remote/",
            description="Remote DevOps role",
            work_mode="REMOTE"
        )

        self.assertIn('applicantLocationRequirements', schema)


class TestLocationLandingPageSchema(unittest.TestCase):
    """Test location landing page schemas"""

    def setUp(self):
        """Skip the class when the SEO module is not importable."""
        if not SEO_AVAILABLE:
            self.skipTest("seo_for_jobs module not available")

    def test_location_page_schema(self):
        """Test location landing page schema"""
        schema = LocationLandingPageSchema.generate(
            location="Bangalore",
            total_jobs=2500,
            top_companies=["TCS", "Infosys", "Amazon", "Google"],
            average_salary=1500000
        )

        self.assertEqual(schema['@type'], 'LocalBusiness')
        self.assertEqual(schema['areaServed'], 'Bangalore')
        self.assertEqual(schema['jobsAvailable'], 2500)


class TestCareerGuideSchema(unittest.TestCase):
    """Test career guide schemas"""

    def setUp(self):
        """Skip the class when the SEO module is not importable."""
        if not SEO_AVAILABLE:
            self.skipTest("seo_for_jobs module not available")

    def test_career_guide_schema(self):
        """Test career guide article schema"""
        skills = ["Python", "Django", "REST APIs", "PostgreSQL"]
        schema = CareerGuideSchema.generate(
            title="How to Become a Backend Developer",
            role="Backend Developer",
            content_length_words=2000,
            estimated_time_months=6,
            skills_covered=skills,
            salary_range={"min": 800000, "max": 1500000}
        )

        self.assertEqual(schema['@type'], 'Article')
        self.assertEqual(schema['headline'], "How to Become a Backend Developer")
        self.assertIn('teaches', schema)


class TestSEOConfiguration(unittest.TestCase):
    """Test SEO configuration"""

    def setUp(self):
        """Skip the class when the SEO module is not importable."""
        if not SEO_AVAILABLE:
            self.skipTest("seo_for_jobs module not available")

    def test_primary_keywords_exist(self):
        """Test primary keywords are configured"""
        keywords = TechJobsSEOConfig.PRIMARY_KEYWORDS
        self.assertIn('location', keywords)
        self.assertIn('role', keywords)
        self.assertIn('level', keywords)

        # Each category should have keywords
        self.assertGreater(len(keywords['location']), 0)
        self.assertGreater(len(keywords['role']), 0)
        self.assertGreater(len(keywords['level']), 0)

    def test_content_clusters_configured(self):
        """Test content clusters are defined"""
        clusters = TechJobsSEOConfig.CONTENT_CLUSTERS
        self.assertIn('career_guides', clusters)
        self.assertIn('salary_guides', clusters)
        self.assertIn('location_guides', clusters)

        # Each cluster should have content
        self.assertGreater(len(clusters['career_guides']), 0)
        self.assertGreater(len(clusters['salary_guides']), 0)

    def test_internal_linking_strategy(self):
        """Test internal linking recommendations"""
        strategy = TechJobsSEOConfig.get_internal_linking_strategy()
        self.assertIn('homepage', strategy)
        self.assertIn('job_listing_page', strategy)
        self.assertGreater(len(strategy['homepage']), 0)

    def test_technical_seo_checklist(self):
        """Test technical SEO checklist"""
        checklist = TechJobsSEOConfig.get_technical_seo_checklist()
        self.assertGreater(len(checklist), 0)

        # Check for critical items
        item_names = [item['item'] for item in checklist]
        self.assertIn('XML Sitemap', item_names)
        self.assertIn('robots.txt', item_names)
        self.assertIn('Mobile Responsive', item_names)


class TestSalaryDataSchema(unittest.TestCase):
    """Test salary data schemas"""

    def setUp(self):
        """Skip the class when the SEO module is not importable."""
        if not SEO_AVAILABLE:
            self.skipTest("seo_for_jobs module not available")

    def test_salary_estimate_schema(self):
        """Test salary estimate schema generation"""
        schema = SalaryDataSchema.generate_salary_estimate(
            job_title="Senior Python Developer",
            location="Bangalore",
            experience_level="SENIOR",
            min_salary=1200000,
            max_salary=1800000,
            currency="INR"
        )

        self.assertEqual(schema['@type'], 'MonetaryAmount')
        self.assertEqual(schema['currency'], 'INR')
        self.assertEqual(schema['value']['minValue'], 1200000)
        self.assertIn('Bangalore', schema['name'])


class TestIntegration(unittest.TestCase):
    """Integration tests for TechJobs360 Phase 1"""

    def test_schema_generation_chain(self):
        """Test generating multiple schemas in sequence"""
        if not SEO_AVAILABLE:
            self.skipTest("seo_for_jobs module not available")

        # Generate job posting
        job_schema = JobPostingSchema.generate(
            job_title="Full Stack Developer",
            company_name="TechCorp",
            job_location="Bangalore",
            job_url="https://techjobs360.com/jobs/fullstack/",
            description="Full stack developer needed",
            salary_min=1000000,
            salary_max=1500000,
            skills=["React", "Node.js", "MongoDB"]
        )

        # Generate location schema
        location_schema = LocationLandingPageSchema.generate(
            location="Bangalore",
            total_jobs=2500,
            top_companies=["TCS", "Infosys"],
            average_salary=1200000
        )

        # Both should be valid JSON-serializable
        job_json = json.dumps(job_schema)
        location_json = json.dumps(location_schema)

        self.assertGreater(len(job_json), 0)
        self.assertGreater(len(location_json), 0)

    def test_all_seo_modules_available(self):
        """Test all SEO modules can be accessed"""
        if not SEO_AVAILABLE:
            self.skipTest("seo_for_jobs module not available")

        # Try to instantiate/use all components
        modules_used = [
            JobPostingSchema,
            LocationLandingPageSchema,
            CareerGuideSchema,
            SalaryDataSchema,
            TechJobsSEOConfig
        ]

        for module in modules_used:
            self.assertIsNotNone(module)


def run_tests():
    """Run all tests with verbose output"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestJobResultCache))
    suite.addTests(loader.loadTestsFromTestCase(TestJobPostingSchema))
    suite.addTests(loader.loadTestsFromTestCase(TestLocationLandingPageSchema))
    suite.addTests(loader.loadTestsFromTestCase(TestCareerGuideSchema))
    suite.addTests(loader.loadTestsFromTestCase(TestSEOConfiguration))
    suite.addTests(loader.loadTestsFromTestCase(TestSalaryDataSchema))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print summary
    print("\n" + "="*70)
    print("TECHJOBS360 PHASE 1 INTEGRATION TEST SUMMARY")
    print("="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("="*70)

    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
