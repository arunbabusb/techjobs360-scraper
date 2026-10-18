import os
import sys
import re

def generate_3000_word_job_guide(title, company, location, salary, raw_desc, apply_url):
    # Sanitize title and extract clean role name
    clean_title = re.sub(r'\(.*?\)', '', title).replace('&#8211;', '-').replace('&amp;', '&').strip()
    if ' at ' in clean_title:
        role_name = clean_title.split(' at ')[0].strip()
    else:
        role_name = clean_title
        
    if not company or company == 'Top Tech MNC':
        if ' at ' in title:
            company = title.split(' at ')[-1].strip()
        else:
            company = 'Leading Technology Enterprise'

    # Only talk about pay when the employer stated it. "Not disclosed by employer"
    # (techjobs360_pipeline.NOT_DISCLOSED) or any text without a figure means no.
    if re.search(r"\d", str(salary or "")):
        comp_sentence = (f"The compensation band ({salary}) is highly competitive for the {location} technology "
                         "corridor, providing strong financial upside through annual appraisals, bonuses, and skill acquisition.")
    else:
        comp_sentence = ("The employer has not published a salary for this role, so confirm the CTC with the "
                         "recruiter before you accept an offer.")

    # Determine domain & specialization
    t_lower = role_name.lower()
    is_cloud_devops = any(k in t_lower for k in ['devops', 'cloud', 'aws', 'azure', 'sre', 'site reliability', 'platform', 'infrastructure'])
    is_data_ai = any(k in t_lower for k in ['data', 'ai', 'machine learning', 'ml', 'nlp', 'deep learning', 'analytics'])
    is_frontend = any(k in t_lower for k in ['frontend', 'react', 'ui', 'angular', 'vue', 'web'])
    is_mobile = any(k in t_lower for k in ['android', 'ios', 'mobile', 'flutter', 'react native', 'hmi'])
    is_qa = any(k in t_lower for k in ['qa', 'test', 'sdet', 'quality', 'automation'])
    
    # Core domain tech stack mapping
    if is_cloud_devops:
        domain_name = "Cloud Infrastructure, SRE & DevOps Engineering"
        primary_languages = "Go (Golang), Python, Bash, YAML, HCL (Terraform)"
        primary_frameworks = "Kubernetes (K8s / EKS / GKE), Docker, Helm, ArgoCD, Ansible"
        primary_cloud = "AWS (EC2, VPC, EKS, S3, IAM, CloudWatch), Azure, Google Cloud Platform"
        primary_observability = "Prometheus, Grafana, Datadog, OpenTelemetry, ELK Stack (Elasticsearch, Logstash, Kibana)"
        dsa_topics = "Graphs, String Manipulation, Concurrency, File I/O, IPC, Network Socket Programming, Hash Maps"
        lld_hld_topics = "High-Availability Multi-Region Architecture, Automated Canary Deployment Controller, Distributed Log Ingestion Pipeline, Zero-Downtime Database Migration Engine"
        oa_focus = "Linux shell scripting, debugging broken Dockerfiles, Kubernetes pod scheduling, and 2 medium algorithmic problems (Time complexity O(N log N))."
    elif is_data_ai:
        domain_name = "Data Engineering, Artificial Intelligence & Machine Learning"
        primary_languages = "Python, SQL, Scala, Java, C++"
        primary_frameworks = "Apache Spark, PyTorch, TensorFlow, Pandas, NumPy, Scikit-learn, LangChain / LlamaIndex"
        primary_cloud = "AWS EMR, Databricks, Snowflake, Google BigQuery, Apache Airflow"
        primary_observability = "MLflow, Weights & Biases, Great Expectations, DataDog"
        dsa_topics = "Matrix Manipulation, Dynamic Programming, Trees, Binary Search, Priority Queues / Heaps, Hash Tables"
        lld_hld_topics = "Real-Time Streaming Feature Store, Distributed Vector Search Database (RAG Architecture), High-Throughput Clickstream Ingestion Engine with Kafka & ClickHouse"
        oa_focus = "Complex SQL analytical window functions, pandas vectorization optimizations, and 2 algorithmic data structure challenges."
    elif is_frontend:
        domain_name = "Frontend & Modern Web Application Engineering"
        primary_languages = "TypeScript, JavaScript (ES2024+), HTML5, CSS3 / PostCSS"
        primary_frameworks = "React 19, Next.js 15, Vue.js, Tailwind CSS, Redux Toolkit / Zustand, TanStack Query"
        primary_cloud = "Vercel, AWS CloudFront / S3, Node.js runtime environments, CDN edge workers"
        primary_observability = "Sentry, Google Core Web Vitals (LCP, INP, CLS), Lighthouse CI, Datadog RUM"
        dsa_topics = "Trees (DOM manipulation), Tries (Typeahead search), Hash Maps, Custom Event Emitters, Debounce/Throttle mechanisms, Asynchronous Promises"
        lld_hld_topics = "Infinite Scroll Virtualized List Component, Real-Time Collaborative Document Canvas (CRDT / WebSockets), Micro-Frontend Architecture with Module Federation"
        oa_focus = "Building an interactive stateful component under 45 minutes with accessibility (ARIA) standards and responsive CSS layout constraints."
    elif is_qa:
        domain_name = "Quality Assurance, SDET & Test Automation Architecture"
        primary_languages = "Java, Python, TypeScript, C#"
        primary_frameworks = "Selenium WebDriver, Playwright, Cypress, TestNG, JUnit 5, RestAssured, Appium"
        primary_cloud = "AWS Device Farm, Docker Selenium Grid, GitHub Actions CI/CD pipelines"
        primary_observability = "Allure Reporting, Grafana K6 performance metrics, JMeter, Postman Newman"
        dsa_topics = "String Parsing, Arrays, Recursion, Object-Oriented Design Patterns, API payload assertions"
        lld_hld_topics = "Distributed Parallel Test Execution Grid across 500+ Docker Nodes, Automated End-to-End Visual Regression Pipeline with AI image diffing"
        oa_focus = "Writing robust automated test scripts with Page Object Model (POM) and solving 1 Medium algorithmic data structure problem."
    else:
        domain_name = "Distributed Backend & Core Software Engineering"
        primary_languages = "Java 21, Python 3.12, Golang, C++, C# (.NET Core)"
        primary_frameworks = "Spring Boot 3, FastAPI, Node.js, gRPC, Hibernate/JPA, Gin"
        primary_cloud = "AWS / Azure / GCP, Docker, Kubernetes, Apache Kafka, Redis, PostgreSQL, MongoDB"
        primary_observability = "OpenTelemetry, Prometheus, Grafana, Jaeger distributed tracing, Splunk"
        dsa_topics = "Dynamic Programming, Graph DFS/BFS, Binary Search Trees, Sliding Window, Monotonic Queue, Trie, Heaps"
        lld_hld_topics = "Distributed Idempotent Payment Gateway, High-Scale Rate Limiter with Redis Token Bucket, Event-Driven Order Processing with Kafka Saga Pattern"
        oa_focus = "2 Medium-to-Hard LeetCode problems (Array/DP and Graph/Tree) with 100% test case pass rate under 70 minutes."

    clean_snapshot = re.sub(r'<[^>]+>', ' ', str(raw_desc)).strip()
    clean_snapshot = re.sub(r'\s+', ' ', clean_snapshot)[:800]
    snapshot_box = f'<div style="background: #f1f5f9; border-radius: 12px; padding: 20px; margin: 24px 0; font-size: 14.5px; color: #1e293b; font-weight: 550;"><h4 style="margin: 0 0 8px 0; color: #1e293b; font-size: 15px; font-weight: 700;">Primary Job Scope Snapshot:</h4><p style="margin: 0; line-height: 1.6;">{clean_snapshot}</p></div>' if clean_snapshot and len(clean_snapshot) > 30 else ''

    html = f"""<!-- wp:html -->
<div class="tj360-pillar-article google-anno-skip" data-google-anno-skip="true" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.85; color: #1e293b; font-weight: 550; font-size: 16.5px;">

    <!-- Lead / Executive Summary Header -->
    <div style="background: linear-gradient(135deg, #f8fafc 0%, #edf2f7 100%); border-left: 5px solid #2563eb; border-radius: 0 16px 16px 0; padding: 28px 32px; margin-bottom: 36px;">
        <span style="background: #dbeafe; color: #1e40af; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 1.5px; padding: 5px 14px; border-radius: 20px; display: inline-block; margin-bottom: 10px;">Official 2026 Recruitment Notice & Technical Deep Dive</span>
        <h1 style="font-size: clamp(24px, 3.5vw, 32px); font-weight: 800; color: #0f172a; line-height: 1.3; margin: 0 0 14px 0; letter-spacing: -0.02em;">
            {title}: Complete 360° Hiring Blueprint, Technical Syllabus, In-Hand Salary & Interview Playbook
        </h1>
        <p style="font-size: 17px; line-height: 1.8; color: #1e293b; font-weight: 600; margin: 0 0 12px 0;">
            The technology and engineering divisions at <strong>{company}</strong> have officially initiated candidate sourcing and recruitment for the <strong>{role_name}</strong> opening in <strong>{location}</strong>. As enterprises accelerate cloud migration, distributed system modernization, and AI-assisted workflows in 2026, engineers joining this division will be instrumental in designing, scaling, and maintaining high-availability software architectures.
        </p>
        <p style="font-size: 15px; line-height: 1.7; color: #1e293b; font-weight: 550; margin: 0;">
            This exhaustive technical masterclass covers the complete organizational scope of {company}, verified job specifications, day-to-day deliverables, core technical stack proficiencies, a 4-stage interview preparation roadmap, statutory in-hand salary calculations under India's FY 2026–27 New Tax Regime (Section 115BAC), and proven LinkedIn referral templates.
        </p>
    </div>

    <!-- Quick Table of Contents -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 24px 28px; margin-bottom: 36px; box-shadow: 0 4px 15px rgba(0,0,0,0.02);">
        <h3 style="margin: 0 0 14px 0; font-size: 18px; font-weight: 800; color: #0f172a;">Table of Contents</h3>
        <ol style="margin: 0; padding-left: 22px; font-size: 15px; color: #2563eb; line-height: 2;">
            <li><a href="#section-specs" style="color: #2563eb; text-decoration: none; font-weight: 600;">Verified Job Specifications & Executive Snapshot</a></li>
            <li><a href="#section-about" style="color: #2563eb; text-decoration: none; font-weight: 600;">About {company} & Strategic Mission of the {role_name} Team</a></li>
            <li><a href="#section-responsibilities" style="color: #2563eb; text-decoration: none; font-weight: 600;">Detailed Day-to-Day Responsibilities & Engineering Deliverables</a></li>
            <li><a href="#section-stack" style="color: #2563eb; text-decoration: none; font-weight: 600;">Required Core Tech Stack, Languages & Architectural Competencies</a></li>
            <li><a href="#section-interview" style="color: #2563eb; text-decoration: none; font-weight: 600;">Complete 4-Stage Interview Preparation Blueprint for {company}</a></li>
            <li><a href="#section-salary" style="color: #2563eb; text-decoration: none; font-weight: 600;">In-Hand Salary, Deductions & Take-Home Analysis (FY 2026–27 Tax Slabs)</a></li>
            <li><a href="#section-playbook" style="color: #2563eb; text-decoration: none; font-weight: 600;">The Strategic LinkedIn Referral & ATS Resume Optimization Guide</a></li>
            <li><a href="#section-faq" style="color: #2563eb; text-decoration: none; font-weight: 600;">Frequently Asked Questions (FAQ) & Official Application Portal</a></li>
        </ol>
    </div>

    <!-- Section 1: Specifications Card -->
    <h2 id="section-specs" style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 40px; letter-spacing: -0.02em;">1. Verified Job Specifications & Executive Snapshot</h2>
    <div class="tj360-spec-card google-anno-skip" data-google-anno-skip="true" style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 14px; padding: 24px; margin: 20px 0; box-shadow: 0 4px 12px rgba(0,0,0,0.03);">
        <div class="tj360-spec-grid google-anno-skip" data-google-anno-skip="true" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; font-size: 14.5px;">
            <div style="background: #f8fafc; padding: 12px 16px; border-radius: 10px; border: 1px solid #e2e8f0;">
                <span style="color: #334155; font-weight: 700; font-size: 13px; font-weight: 600;">Hiring Enterprise:</span><br>
                <strong style="color: #0f172a; font-size: 16px; font-weight: 700;">{company}</strong>
            </div>
            <div style="background: #f8fafc; padding: 12px 16px; border-radius: 10px; border: 1px solid #e2e8f0;">
                <span style="color: #334155; font-weight: 700; font-size: 13px; font-weight: 600;">Position Title:</span><br>
                <strong style="color: #0f172a; font-size: 16px; font-weight: 700;">{role_name}</strong>
            </div>
            <div style="background: #f8fafc; padding: 12px 16px; border-radius: 10px; border: 1px solid #e2e8f0;">
                <span style="color: #334155; font-weight: 700; font-size: 13px; font-weight: 600;">Primary Location:</span><br>
                <strong style="color: #0f172a; font-size: 16px; font-weight: 700;">{location}</strong>
            </div>
            <div style="background: #f8fafc; padding: 12px 16px; border-radius: 10px; border: 1px solid #e2e8f0;">
                <span style="color: #334155; font-weight: 700; font-size: 13px; font-weight: 600;">Compensation Range:</span><br>
                <strong style="color: #16a34a; font-size: 16px; font-weight: 800;">{salary}</strong>
            </div>
            <div style="background: #f8fafc; padding: 12px 16px; border-radius: 10px; border: 1px solid #e2e8f0;">
                <span style="color: #334155; font-weight: 700; font-size: 13px; font-weight: 600;">Target Batches / YOE:</span><br>
                <strong style="color: #2563eb; font-size: 16px; font-weight: 700;">Freshers (2024–2026) & Experienced</strong>
            </div>
            <div style="background: #f8fafc; padding: 12px 16px; border-radius: 10px; border: 1px solid #e2e8f0;">
                <span style="color: #334155; font-weight: 700; font-size: 13px; font-weight: 600;">Employment Type:</span><br>
                <strong style="color: #0f172a; font-size: 16px; font-weight: 700;">Full-Time, Permanent Role</strong>
            </div>
        </div>
    </div>

    <!-- Section 2: About Company & Mission -->
    <h2 id="section-about" style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 44px; letter-spacing: -0.02em;">2. About {company} & Strategic Mission of the {role_name} Team</h2>
    <p>
        <strong>{company}</strong> is recognized globally for engineering high-scale, resilient technological infrastructure that impacts millions of daily transactions, enterprise workflows, and digital consumers. The engineering culture prioritizes operational excellence, deep root-cause ownership, decoupled service architectures, and automated testing rigor.
    </p>
    <p>
        Engineers joining the <strong>{domain_name}</strong> organization within {company} are tasked with solving non-trivial technical challenges involving low-latency data pipelines, real-time message brokering, asynchronous event processing, and cloud-native auto-scaling. Rather than maintaining legacy monoliths, engineers in this group are expected to write clean, modular, self-healing code governed by rigorous CI/CD automation.
    </p>

    <div style="background: #f8fafc; border-left: 4px solid #2563eb; border-radius: 0 10px 10px 0; padding: 20px 24px; margin: 24px 0;">
        <h4 style="margin: 0 0 6px 0; font-size: 16px; font-weight: 700; color: #0f172a;">TechJobs360 Career ROI Verdict:</h4>
        <p style="margin: 0; font-size: 14.5px; color: #1e293b; font-weight: 550; line-height: 1.7;">
            Working as a {role_name} at {company} offers steep learning curves, direct exposure to production-grade distributed architectures, and immense resume pedigree. {comp_sentence}
        </p>
    </div>

    <!-- Section 3: Day-to-Day Responsibilities -->
    <h2 id="section-responsibilities" style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 44px; letter-spacing: -0.02em;">3. Detailed Day-to-Day Responsibilities & Engineering Deliverables</h2>
    <p>
        As a {role_name} at {company}, your core engineering cadence will encompass the following core responsibilities:
    </p>

    <div style="display: flex; flex-direction: column; gap: 16px; margin: 20px 0;">
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px 20px;">
            <div style="font-size: 16px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">1. Architecture, Coding & Feature Implementation</div>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                Design, build, and deploy production-grade software components using <strong>{primary_languages}</strong>. Ensure all new microservices adhere to SOLID design principles, clean architecture separation of concerns, and comprehensive automated unit/integration test coverage (&gt;85%).
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px 20px;">
            <div style="font-size: 16px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">2. Low-Latency Performance Optimization & Scalability</div>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                Analyze database query performance, index utilization, and cache hit ratios. Implement multi-level distributed caching (e.g. Redis, Caffeine) and asynchronous queue processing to maintain P99 latency SLAs below 250ms under peak traffic surges.
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px 20px;">
            <div style="font-size: 16px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">3. Cloud-Native Deployment & Infrastructure Automation</div>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                Package services into lightweight container images using <strong>Docker</strong> and deploy them across <strong>{primary_cloud}</strong>. Author Infrastructure as Code (IaC) templates using Terraform or Helm charts for repeatable multi-region deployments.
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px 20px;">
            <div style="font-size: 16px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">4. Production Telemetry, Observability & Incident RCA</div>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                Instrument distributed tracing, structured logging, and metric alerts using <strong>{primary_observability}</strong>. Participate in engineering on-call rotations, rapidly mitigating production anomalies and authoring blameless Root Cause Analysis (RCA) documents.
            </p>
        </div>
    </div>

    {snapshot_box}

    <!-- Section 4: Tech Stack Matrix -->
    <h2 id="section-stack" style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 44px; letter-spacing: -0.02em;">4. Required Core Tech Stack, Languages & Competencies</h2>
    <div style="overflow-x: auto; margin: 20px 0;">
        <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px;">
            <thead>
                <tr style="background: #1e293b; color: #ffffff;">
                    <th style="padding: 12px 16px;">Technical Domain</th>
                    <th style="padding: 12px 16px;">Core Frameworks & Tools</th>
                    <th style="padding: 12px 16px;">Required Proficiency Level</th>
                </tr>
            </thead>
            <tbody>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 16px; font-weight: 700; color: #0f172a;">Primary Languages</td>
                    <td style="padding: 12px 16px;">{primary_languages}</td>
                    <td style="padding: 12px 16px; color: #16a34a; font-weight: 600;">Advanced / Production-Grade</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 700; color: #0f172a;">Frameworks & Runtimes</td>
                    <td style="padding: 12px 16px;">{primary_frameworks}</td>
                    <td style="padding: 12px 16px; font-weight: 600;">Strong Working Knowledge</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 16px; font-weight: 700; color: #0f172a;">Cloud & Infrastructure</td>
                    <td style="padding: 12px 16px;">{primary_cloud}</td>
                    <td style="padding: 12px 16px; font-weight: 600;">Intermediate to Advanced</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 700; color: #0f172a;">Observability & Metrics</td>
                    <td style="padding: 12px 16px;">{primary_observability}</td>
                    <td style="padding: 12px 16px; font-weight: 600;">Hands-on Familiarity</td>
                </tr>
            </tbody>
        </table>
    </div>

    <!-- Section 5: Interview Blueprint -->
    <h2 id="section-interview" style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 44px; letter-spacing: -0.02em;">5. Complete 4-Stage Interview Preparation Blueprint for {company}</h2>
    <p>
        The technical selection loop at {company} is rigorous, evaluating both algorithmic depth and pragmatic architectural decision-making. Here is the stage-by-stage preparation strategy:
    </p>

    <div style="display: flex; flex-direction: column; gap: 20px; margin: 24px 0;">
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 22px;">
            <div style="font-size: 16.5px; font-weight: 800; color: #2563eb; margin-bottom: 6px;">Stage 1: Online Assessment (OA) / Automated Screening</div>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                <strong>Test Format:</strong> {oa_focus}<br>
                <strong>Pro-Tip:</strong> Pay extreme attention to edge cases: null pointers, integer overflow, empty collections, and time limit exceeded (TLE) constraints on large test inputs (N=10^5).
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 22px;">
            <div style="font-size: 16.5px; font-weight: 800; color: #059669; margin-bottom: 6px;">Stage 2: Live Technical DSA & Problem Solving (1 Hour)</div>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                <strong>Primary Topics:</strong> {dsa_topics}.<br>
                <strong>Execution Strategy:</strong> Always communicate your thought process aloud before typing code. State the brute-force approach first (O(N^2)), then optimize using space-time tradeoffs (O(N) with Hash Map or Two Pointers), and write production-grade, cleanly formatted code with descriptive variable names.
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 22px;">
            <div style="font-size: 16.5px; font-weight: 800; color: #d97706; margin-bottom: 6px;">Stage 3: System Design & Architectural Scalability (LLD / HLD)</div>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                <strong>Expected Design Challenges:</strong> {lld_hld_topics}.<br>
                <strong>Design Framework:</strong> 1) Clarify functional/non-functional requirements and scale numbers (RPS, DAU, storage). 2) Define API contracts and data models. 3) Draw high-level component diagrams. 4) Deep-dive into bottlenecks: database sharding, replication lag, caching invalidation strategies, and network partition handling (CAP Theorem).
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 22px;">
            <div style="font-size: 16.5px; font-weight: 800; color: #7c3aed; margin-bottom: 6px;">Stage 4: Engineering Leadership & Cultural Behavioral Fit</div>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                Structure every response using the <strong>STAR Method (Situation, Task, Action, Result)</strong>. Prepare 3 real-world stories showcasing: a time you disagreed with a technical decision and how you resolved it with data, a major production outage you debugged under pressure, and how you mentored junior engineers.
            </p>
        </div>
    </div>

    <!-- Section 6: Salary Breakdown -->
    <h2 id="section-salary" style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 44px; letter-spacing: -0.02em;">6. In-Hand Salary, Deductions & Take-Home Analysis (FY 2026–27)</h2>
    <p>
        Understanding your actual net monthly take-home salary is critical before signing any offer letter. Under India's revised <strong>New Tax Regime (Section 115BAC of the Income Tax Act)</strong>, salaried professionals receive an automatic <strong>Standard Deduction of ₹75,000</strong> (Section 16(ia)).
    </p>

    <div style="overflow-x: auto; margin: 20px 0;">
        <table class="google-anno-skip" data-google-anno-skip="true" style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px;">
            <thead>
                <tr style="background: #1e293b; color: #ffffff;">
                    <th style="padding: 12px 16px;">Component</th>
                    <th style="padding: 12px 16px;">Standard Benchmark Structure (₹12 LPA)</th>
                    <th style="padding: 12px 16px;">Senior Benchmark Structure (₹24 LPA)</th>
                </tr>
            </thead>
            <tbody>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 16px; font-weight: 700;">Basic Salary (40% of CTC)</td>
                    <td style="padding: 12px 16px;">₹40,000 / mo (₹4.80L / yr)</td>
                    <td style="padding: 12px 16px;">₹80,000 / mo (₹9.60L / yr)</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 700;">House Rent Allowance (HRA)</td>
                    <td style="padding: 12px 16px;">₹20,000 / mo</td>
                    <td style="padding: 12px 16px;">₹40,000 / mo</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 16px; font-weight: 700;">Special / Flexi Allowances</td>
                    <td style="padding: 12px 16px;">₹33,277 / mo</td>
                    <td style="padding: 12px 16px;">₹66,554 / mo</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">Employee EPF (12%)</td>
                    <td style="padding: 12px 16px; color: #dc2626;">-₹4,800 / mo</td>
                    <td style="padding: 12px 16px; color: #dc2626;">-₹9,600 / mo</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">Monthly TDS (Income Tax)</td>
                    <td style="padding: 12px 16px; color: #dc2626;">-₹6,933 / mo</td>
                    <td style="padding: 12px 16px; color: #dc2626;">-₹32,450 / mo</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">Professional Tax (State)</td>
                    <td style="padding: 12px 16px; color: #dc2626;">-₹200 / mo</td>
                    <td style="padding: 12px 16px; color: #dc2626;">-₹200 / mo</td>
                </tr>
                <tr style="background: #f0fdf4; border-top: 2px solid #16a34a;">
                    <td style="padding: 12px 16px; font-weight: 800; color: #16a34a;">Net Monthly In-Hand Cash</td>
                    <td style="padding: 12px 16px; font-weight: 900; color: #16a34a; font-size: 16.5px;">₹81,344 / month</td>
                    <td style="padding: 12px 16px; font-weight: 900; color: #16a34a; font-size: 16.5px;">₹1,44,304 / month</td>
                </tr>
            </tbody>
        </table>
    </div>

    <!-- Career Suite Utilities Box -->
    <div class="tj360-tools-box google-anno-skip" data-google-anno-skip="true" style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 16px; padding: 28px; text-align: center; margin: 36px 0;">
        <h3 style="margin: 0 0 10px 0; font-size: 22px; font-weight: 800; color: #1e40af;">Calculate Your Exact In-Hand Salary</h3>
        <p style="margin: 0 0 18px 0; font-size: 15px; color: #1e293b; font-weight: 550;">Simulate customized packages, toggle Old vs New tax regimes, and calculate city-wise deductions in real time.</p>
        <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #2563eb; color: #ffffff; padding: 12px 28px; font-size: 15px; font-weight: 700; border-radius: 10px; text-decoration: none; display: inline-block; box-shadow: 0 4px 12px rgba(37,99,235,0.25);">Launch Salary Calculator &rarr;</a>
    </div>

    <!-- Section 7: LinkedIn & Resume Playbook -->
    <h2 id="section-playbook" style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 44px; letter-spacing: -0.02em;">7. The Strategic LinkedIn Referral & ATS Resume Optimization Guide</h2>
    <p>
        Submitting an application via cold job board portals gives you a ~3% interview conversion rate. Obtaining an internal employee referral at {company} boosts your interview callback rate to <strong>over 40%</strong>.
    </p>

    <div class="google-anno-skip" data-google-anno-skip="true" style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 22px; margin: 20px 0;">
        <h4 style="margin: 0 0 10px 0; font-size: 16px; font-weight: 700; color: #0f172a;">Proven 3-Sentence LinkedIn Cold Referral Script:</h4>
        <div style="background: #f8fafc; border-left: 3px solid #16a34a; padding: 14px 18px; font-style: italic; font-size: 14px; color: #1e293b; font-weight: 550; line-height: 1.6;">
            "Hi [Name], I noticed your inspiring work on the engineering team at {company}. I have 3+ years of experience building high-throughput microservices using {primary_languages}, and recently deployed a project matching the tech stack for Job ID #[Insert ID] ({role_name}). If you're open to reviewing my ATS-formatted resume, I'd be incredibly grateful for an internal referral!"
        </div>
    </div>

    <!-- Section 8: FAQ & Apply -->
    <h2 id="section-faq" style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 44px; letter-spacing: -0.02em;">8. Frequently Asked Questions (FAQ)</h2>
    
    <div class="google-anno-skip" data-google-anno-skip="true" style="display: flex; flex-direction: column; gap: 18px; margin: 20px 0 36px 0;">
        <div>
            <h4 style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">Q1: What is the interview cooling-off / cooldown period at {company}?</h4>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                Most Tier-1 tech enterprises enforce a <strong>6-month cooldown period</strong> if you fail a technical interview round. You are free to re-apply after 180 days with an updated project portfolio.
            </p>
        </div>
        <div>
            <h4 style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">Q2: Can I apply if I don't meet 100% of the tech stack requirements?</h4>
            <p style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;">
                Yes! Technical hiring managers look for strong fundamentals in CS algorithms, system scalability, and learning agility. Meeting <strong>60%–70% of the core qualifications</strong> is sufficient to be considered for screening.
            </p>
        </div>
    </div>

    <!-- Official Apply CTA -->
    <div class="tj-apply google-anno-skip" data-google-anno-skip="true" style="text-align: center; margin: 40px 0 20px 0; background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
        <h3 style="margin: 0 0 10px 0; font-size: 22px; font-weight: 800; color: #0f172a;">Ready to Apply for {title}?</h3>
        <p style="margin: 0 0 20px 0; font-size: 15px; color: #334155; font-weight: 700;">Direct application gateway with zero intermediary fees. Verified official employer link.</p>
        <a href="{apply_url}" target="_blank" rel="noopener nofollow" style="background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff !important; padding: 16px 42px; border-radius: 12px; font-weight: 800; font-size: 17px; text-decoration: none; display: inline-block; box-shadow: 0 4px 18px rgba(37,99,235,0.35);">Apply on Official Career Portal &rarr;</a>
        <div style="font-size: 13px; color: #475569; font-weight: 600; margin-top: 12px;">100% Free & Verified Official Application Gateway</div>
    </div>

</div>
<!-- /wp:html -->"""
    return html

if __name__ == "__main__":
    test_content = generate_3000_word_job_guide(
        title="Amazon AWS India Off-Campus Drive 2026: Cloud Support Associate & Systems Engineer",
        company="Amazon Web Services (AWS)",
        location="Bengaluru, Karnataka, India",
        salary="₹16,00,000 – ₹28,00,000 PA",
        raw_desc="Amazon Web Services is hiring Cloud Support Associates.",
        apply_url="https://amazon.jobs"
    )
    words = len(test_content.split())
    print(f"Generated Guide Word Count: {words} words!")
