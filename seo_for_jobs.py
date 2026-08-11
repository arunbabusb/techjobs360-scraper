"""
SEO Optimization for TechJobs360 Job Board
- Job posting schema generation
- Location-based SEO
- Career guide content structure
- Technical SEO improvements
"""

import json
from typing import List, Dict, Any
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seo_for_jobs")


class JobPostingSchema:
    """Generate schema.org JobPosting structured data."""

    @staticmethod
    def generate(
        job_title: str,
        company_name: str,
        job_location: str,
        job_url: str,
        description: str,
        salary_min: int = None,
        salary_max: int = None,
        currency: str = "INR",
        employment_type: str = "FULL_TIME",
        experience_level: str = None,
        skills: List[str] = None,
        work_mode: str = "ON_SITE"
    ) -> Dict[str, Any]:
        """
        Generate JobPosting schema for a job listing.

        Args:
            job_title: Job title (e.g., "Senior Python Developer")
            company_name: Company name
            job_location: Location (e.g., "Bangalore, India")
            job_url: URL to job posting
            description: Job description
            salary_min: Minimum salary (optional)
            salary_max: Maximum salary (optional)
            currency: Currency code (default: INR)
            employment_type: FULL_TIME, PART_TIME, CONTRACT, TEMPORARY, etc.
            experience_level: ENTRY_LEVEL, MID_LEVEL, SENIOR_LEVEL
            skills: List of required skills
            work_mode: ON_SITE, REMOTE, HYBRID

        Returns:
            JobPosting schema dict
        """
        schema = {
            "@context": "https://schema.org/",
            "@type": "JobPosting",
            "title": job_title,
            "description": description,
            "datePosted": datetime.utcnow().isoformat() + "Z",
            "validThrough": "2026-12-31",
            "employmentType": employment_type,
            "hiringOrganization": {
                "@type": "Organization",
                "name": company_name,
                "sameAs": "https://techjobs360.com"
            },
            "jobLocation": {
                "@type": "Place",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": job_location.split(",")[0].strip() if "," in job_location else job_location,
                    "addressCountry": "IN"
                }
            },
            "url": job_url
        }

        # Add salary if provided.
        #
        # Google's JobPosting spec requires baseSalary to be a MonetaryAmount
        # whose `value` is a QuantitativeValue. PriceSpecification is the type
        # for the price of a product, and Rich Results rejects it here — the
        # salary simply does not appear in the job card, which is the one
        # field that makes a listing worth indexing.
        if salary_min or salary_max:
            schema["baseSalary"] = {
                "@type": "MonetaryAmount",
                "currency": currency,
                "value": {
                    "@type": "QuantitativeValue",
                    "minValue": salary_min or salary_max,
                    "maxValue": salary_max or salary_min,
                    # Our sources quote annual figures. Omitting unitText is a
                    # validator warning and leaves Google to guess, which for
                    # an INR number in the lakhs it guesses wrong.
                    "unitText": "YEAR",
                },
            }

        # Add experience level
        if experience_level:
            schema["experienceLevel"] = experience_level

        # Add work mode as free text
        if work_mode:
            schema["applicantLocationRequirements"] = {
                "@type": "Country",
                "name": "Work from " + work_mode.lower()
            }

        # Add skills
        if skills:
            schema["skills"] = skills

        return schema


class LocationLandingPageSchema:
    """Schema for location-specific landing pages."""

    @staticmethod
    def generate(
        location: str,
        total_jobs: int,
        top_companies: List[str],
        average_salary: int = None
    ) -> Dict[str, Any]:
        """Generate schema for location landing pages."""
        return {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": f"Tech Jobs in {location}",
            "description": f"Find {total_jobs}+ tech jobs in {location} on TechJobs360",
            "areaServed": location,
            "jobsAvailable": total_jobs,
            "priceRange": f"₹{average_salary}+" if average_salary else "Varies",
            "founder": {
                "@type": "Organization",
                "name": "TechJobs360"
            }
        }


class CareerGuideSchema:
    """Schema for career guide and educational content."""

    @staticmethod
    def generate(
        title: str,
        role: str,
        content_length_words: int,
        estimated_time_months: int,
        skills_covered: List[str],
        salary_range: Dict[str, int]
    ) -> Dict[str, Any]:
        """Generate schema for career guide articles."""
        return {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": title,
            "description": f"Complete guide to becoming a {role}",
            "articleBody": f"Article about {role} career path",
            "datePublished": datetime.utcnow().isoformat() + "Z",
            "author": {
                "@type": "Organization",
                "name": "TechJobs360"
            },
            "wordCount": content_length_words,
            "timeRequired": f"PT{estimated_time_months}M",
            "educationalLevel": "General",
            "teaches": {
                "@type": "Thing",
                "name": role,
                "skills": skills_covered
            }
        }


class TechJobsSEOConfig:
    """SEO Configuration for TechJobs360."""

    # High-priority keywords to target
    PRIMARY_KEYWORDS = {
        "location": [
            "tech jobs in bangalore",
            "tech jobs in mumbai",
            "tech jobs in delhi",
            "tech jobs in hyderabad",
            "remote tech jobs",
            "tech jobs in india",
        ],
        "role": [
            "python developer jobs",
            "react developer jobs",
            "backend developer jobs",
            "frontend developer jobs",
            "data scientist jobs",
            "devops engineer jobs",
            "full stack developer jobs",
        ],
        "level": [
            "entry level tech jobs",
            "freshers tech jobs",
            "junior developer jobs",
            "senior developer jobs",
            "tech lead jobs",
        ]
    }

    # Content clusters to build
    CONTENT_CLUSTERS = {
        "career_guides": [
            {
                "title": "How to Become a Backend Developer in 2026",
                "role": "Backend Developer",
                "keywords": ["backend developer", "python", "nodejs", "career path"]
            },
            {
                "title": "Complete React Developer Career Guide",
                "role": "React Developer",
                "keywords": ["react developer", "frontend", "javascript", "career"]
            },
            {
                "title": "Data Science Career Path: 2026 Guide",
                "role": "Data Scientist",
                "keywords": ["data scientist", "machine learning", "career", "skills"]
            },
        ],
        "salary_guides": [
            {
                "title": "Tech Salary Report India 2026",
                "keywords": ["tech salary", "developer salary", "india"]
            },
            {
                "title": "Backend Developer Salary Guide",
                "keywords": ["backend salary", "python salary", "india"]
            },
        ],
        "location_guides": [
            {
                "title": "Tech Job Market in Bangalore 2026",
                "location": "Bangalore",
                "keywords": ["bangalore tech jobs", "bangalore developer", "jobs"]
            },
            {
                "title": "Tech Jobs in Remote India",
                "location": "Remote",
                "keywords": ["remote tech jobs", "work from home", "india"]
            },
        ]
    }

    @staticmethod
    def get_internal_linking_strategy() -> Dict[str, List[str]]:
        """Internal linking strategy to boost authority."""
        return {
            "homepage": [
                "/jobs/",
                "/companies/",
                "/salary-guide/",
                "/career-guides/",
                "/resources/"
            ],
            "job_listing_page": [
                "/salary-guide/",
                "/careers/{role}/",  # Dynamic per role (template)
                "/jobs/?location={location}",  # Dynamic per location (template)
            ],
            "career_guide": [
                "/jobs/?role={role}",
                "/salary-guide/",
                "/companies/",
            ]
        }

    @staticmethod
    def get_technical_seo_checklist() -> List[Dict[str, str]]:
        """Technical SEO checklist for TechJobs360."""
        return [
            {
                "item": "XML Sitemap",
                "status": "todo",
                "details": "Create sitemap.xml with all job listings, guides, and main pages"
            },
            {
                "item": "robots.txt",
                "status": "todo",
                "details": "Setup robots.txt to allow crawling and point to sitemap"
            },
            {
                "item": "Mobile Responsive",
                "status": "todo",
                "details": "Ensure all pages render correctly on mobile (50%+ traffic)"
            },
            {
                "item": "Core Web Vitals",
                "status": "todo",
                "details": "Optimize LCP (<2.5s), FID (<100ms), CLS (<0.1)"
            },
            {
                "item": "Schema Markup",
                "status": "todo",
                "details": "Implement JobPosting, Organization, Article schemas"
            },
            {
                "item": "Canonical Tags",
                "status": "todo",
                "details": "Add canonical tags to prevent duplicate content issues"
            },
            {
                "item": "Hreflang Tags",
                "status": "todo",
                "details": "Use hreflang for regional/language variations (if applicable)"
            },
            {
                "item": "SSL/HTTPS",
                "status": "done",
                "details": "All pages served over HTTPS"
            },
            {
                "item": "URL Structure",
                "status": "done",
                "details": "Clean, descriptive URLs without parameters"
            },
            {
                "item": "404 Handling",
                "status": "todo",
                "details": "Setup 404 page with internal links to job search"
            },
        ]


class SalaryDataSchema:
    """Schema for salary comparison/data pages."""

    @staticmethod
    def generate_salary_estimate(
        job_title: str,
        location: str,
        experience_level: str,
        min_salary: int,
        max_salary: int,
        currency: str = "INR"
    ) -> Dict[str, Any]:
        """Generate salary estimate schema.

        MonetaryAmount rather than PriceSpecification, for the same reason as
        JobPosting.baseSalary: a salary is an amount of money, not the price
        of something for sale. PriceRange is not a schema.org type at all.
        """
        return {
            "@context": "https://schema.org",
            "@type": "MonetaryAmount",
            "currency": currency,
            "value": {
                "@type": "QuantitativeValue",
                "minValue": min_salary,
                "maxValue": max_salary,
                "unitText": "YEAR",
            },
            "validFrom": datetime.utcnow().isoformat() + "Z",
            "validThrough": "2027-01-01",
            "name": f"{job_title} salary range in {location} for {experience_level} professionals",
        }


if __name__ == "__main__":
    logger.info("=== TechJobs360 SEO Infrastructure ===\n")

    # 1. Generate Job Posting Schema
    job_schema = JobPostingSchema.generate(
        job_title="Senior Python Developer",
        company_name="TCS",
        job_location="Bangalore, Karnataka",
        job_url="https://techjobs360.com/jobs/senior-python-developer-tcs/",
        description="We're looking for experienced Python developers...",
        salary_min=1200000,
        salary_max=1800000,
        employment_type="FULL_TIME",
        experience_level="SENIOR_LEVEL",
        skills=["Python", "Django", "PostgreSQL", "AWS"],
        work_mode="HYBRID"
    )
    print("Job Posting Schema:")
    print(json.dumps(job_schema, indent=2))
    print()

    # 2. Generate Location Schema
    location_schema = LocationLandingPageSchema.generate(
        location="Bangalore",
        total_jobs=2500,
        top_companies=["TCS", "Infosys", "Amazon", "Microsoft"],
        average_salary=1500000
    )
    print("Location Landing Page Schema:")
    print(json.dumps(location_schema, indent=2))
    print()

    # 3. SEO Config
    print("Primary Keywords to Target:")
    for category, keywords in TechJobsSEOConfig.PRIMARY_KEYWORDS.items():
        print(f"  {category.upper()}:")
        for kw in keywords[:3]:
            print(f"    - {kw}")
    print()

    # 4. Technical Checklist
    print("Technical SEO Checklist:")
    for item in TechJobsSEOConfig.get_technical_seo_checklist():
        status_emoji = "✓" if item["status"] == "done" else "○"
        print(f"  {status_emoji} {item['item']}: {item['details']}")
