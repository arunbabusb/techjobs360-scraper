/**
 * Single-Column High-Scoring Tech ATS Resume Builder & Live Score Engine
 */
const ResumeBuilder = {
  sampleData: {
    fullName: "Aditya Sharma",
    role: "Full-Stack Software Engineer | 2026 Batch",
    email: "aditya.sharma.dev@gmail.com",
    phone: "+91 98765 43210",
    location: "Bengaluru, India",
    linkedin: "linkedin.com/in/adityadev",
    github: "github.com/adityasharma-code",
    summary: "Aspiring Software Engineer with a solid foundation in Data Structures, Algorithms, and Distributed Systems. Built scalable REST microservices handling 10k+ requests/min and contributed to open-source React ecosystems.",
    skills: "Languages: Java, C++, Python, TypeScript, SQL\nFrameworks: React.js, Next.js, Node.js, Spring Boot, FastAPI\nDatabases & Cloud: PostgreSQL, MongoDB, Redis, Docker, AWS (S3, EC2)",
    experience: "Software Engineering Intern | TechFin Solutions (Jan 2025 – Present)\n• Architected automated payment webhook ingestion pipeline using Redis Queue and Node.js, reducing processing latency by 35%.\n• Optimized PostgreSQL queries with composite indexes, cutting average query execution time from 240ms to 45ms.\n• Implemented robust unit and integration testing suite using Jest with 92% code coverage.",
    projects: "Distributed Task Scheduler & Queue System\n• Engineered a resilient distributed job queue in Go & Redis with exponential backoff retry policies.\n• Designed interactive dashboard in React with real-time WebSocket metrics monitoring 500+ worker threads.\n\nAI Code Review Assistant\n• Integrated OpenAI/Gemini API to perform automated static code analysis on GitHub pull requests.\n• Starred by 250+ developers on GitHub with 1,200+ monthly active API calls.",
    education: "B.Tech in Computer Science & Engineering (2022 – 2026)\nNational Institute of Technology (NIT) | CGPA: 8.8 / 10.0"
  },

  calculateAtsScore(data) {
    let score = 50; // Base score for filling essential sections
    const hints = [];

    // Check Metrics & Numbers in Experience/Projects
    const hasNumbers = /\d+%|\d+k|\d+ms|\d+\+/i.test(data.experience + data.projects);
    if (hasNumbers) {
      score += 15;
    } else {
      hints.push("Add quantifiable metrics (e.g. 'reduced latency by 35%', 'processed 10k+ requests').");
    }

    // Check Action Verbs (Engineered, Architected, Optimized, Built, Implemented)
    const actionVerbs = /(architected|engineered|optimized|developed|implemented|designed|built|scaled|streamlined)/i;
    if (actionVerbs.test(data.experience + data.projects)) {
      score += 15;
    } else {
      hints.push("Use strong engineering action verbs (Architected, Engineered, Optimized).");
    }

    // Check Cloud/Database Keywords
    const hasTech = /(aws|docker|redis|postgresql|sql|kubernetes|system design)/i.test(data.skills);
    if (hasTech) {
      score += 10;
    } else {
      hints.push("Include modern infrastructure keywords (Docker, Redis, SQL, AWS).");
    }

    // Length check
    if (data.summary && data.summary.length > 80) {
      score += 10;
    } else {
      hints.push("Flesh out your professional summary (aim for 2-3 impactful sentences).");
    }

    score = Math.min(100, score);
    return { score, hints };
  },

  renderUI(containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;

    container.innerHTML = `
      <div class="tj-tool-card">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 1rem; margin-bottom: 1.75rem;">
          <div>
            <h2 style="font-size: 1.6rem; margin-bottom: 0.4rem;">📄 100% ATS Single-Column Tech Resume Builder</h2>
            <p>Construct an algorithm-friendly tech resume engineered to pass MNC ATS screeners (Workday, Greenhouse, Taleo).</p>
          </div>
          <div style="display: flex; gap: 0.75rem;">
            <button id="prefill-resume-btn" class="tj-nav-btn" style="background: var(--bg-surface-subtle); border: 1px solid var(--border-strong);">⚡ Load Sample Tech Profile</button>
            <button id="print-resume-btn" class="tj-search-btn">🖨️ Export PDF / Print</button>
          </div>
        </div>

        <div class="tj-resume-grid">
          <!-- Editor Controls -->
          <div>
            <div class="tj-ats-score-meter">
              <div class="tj-ats-score-num" id="ats-score-display">90%</div>
              <div>
                <div style="font-weight: 700; color: var(--text-primary);">ATS Compatibility Rating</div>
                <div style="font-size: 0.82rem; color: var(--text-secondary);" id="ats-score-feedback">Optimized for tech screeners with high keyword alignment.</div>
              </div>
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">Full Name & Target Role</label>
              <input type="text" id="res-input-name" class="tj-form-input" style="margin-bottom: 0.5rem;" placeholder="Your Name" />
              <input type="text" id="res-input-role" class="tj-form-input" placeholder="e.g. SDE-1 / Full-Stack Engineer" />
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">Contact Details (Email, Phone, Location, GitHub)</label>
              <input type="text" id="res-input-contact" class="tj-form-input" placeholder="Email | Phone | Location | GitHub | LinkedIn" />
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">Professional Summary</label>
              <textarea id="res-input-summary" class="tj-form-input" rows="3" placeholder="Brief technical summary..."></textarea>
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">Technical Skills (Group by Languages, Frameworks, Cloud)</label>
              <textarea id="res-input-skills" class="tj-form-input" rows="3"></textarea>
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">Experience / Internships</label>
              <textarea id="res-input-exp" class="tj-form-input" rows="4"></textarea>
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">Projects (Bullet points with metrics)</label>
              <textarea id="res-input-projects" class="tj-form-input" rows="4"></textarea>
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">Education & Batch</label>
              <textarea id="res-input-edu" class="tj-form-input" rows="2"></textarea>
            </div>
          </div>

          <!-- Live Resume Sheet Preview -->
          <div>
            <div class="tj-resume-preview-sheet" id="live-resume-sheet">
              <div style="text-align: center; border-bottom: 2px solid #0F172A; padding-bottom: 1rem; margin-bottom: 1.25rem;">
                <h1 style="font-size: 1.75rem; font-weight: 800; color: #0F172A; margin-bottom: 0.2rem;" id="prev-name">Aditya Sharma</h1>
                <div style="font-size: 0.95rem; font-weight: 600; color: #334155; margin-bottom: 0.4rem;" id="prev-role">Full-Stack Software Engineer | 2026 Batch</div>
                <div style="font-size: 0.82rem; color: #475569;" id="prev-contact">aditya.dev@gmail.com • +91 98765 43210 • Bengaluru • github.com/adityadev</div>
              </div>

              <div style="margin-bottom: 1rem;">
                <h3 style="font-size: 0.95rem; font-weight: 800; text-transform: uppercase; border-bottom: 1px solid #CBD5E1; color: #0F172A; margin-bottom: 0.4rem;">Summary</h3>
                <p style="font-size: 0.85rem; color: #334155; line-height: 1.5;" id="prev-summary"></p>
              </div>

              <div style="margin-bottom: 1rem;">
                <h3 style="font-size: 0.95rem; font-weight: 800; text-transform: uppercase; border-bottom: 1px solid #CBD5E1; color: #0F172A; margin-bottom: 0.4rem;">Technical Skills</h3>
                <div style="font-size: 0.85rem; color: #334155; white-space: pre-line;" id="prev-skills"></div>
              </div>

              <div style="margin-bottom: 1rem;">
                <h3 style="font-size: 0.95rem; font-weight: 800; text-transform: uppercase; border-bottom: 1px solid #CBD5E1; color: #0F172A; margin-bottom: 0.4rem;">Work Experience</h3>
                <div style="font-size: 0.85rem; color: #334155; white-space: pre-line;" id="prev-exp"></div>
              </div>

              <div style="margin-bottom: 1rem;">
                <h3 style="font-size: 0.95rem; font-weight: 800; text-transform: uppercase; border-bottom: 1px solid #CBD5E1; color: #0F172A; margin-bottom: 0.4rem;">Projects</h3>
                <div style="font-size: 0.85rem; color: #334155; white-space: pre-line;" id="prev-projects"></div>
              </div>

              <div>
                <h3 style="font-size: 0.95rem; font-weight: 800; text-transform: uppercase; border-bottom: 1px solid #CBD5E1; color: #0F172A; margin-bottom: 0.4rem;">Education</h3>
                <div style="font-size: 0.85rem; color: #334155; white-space: pre-line;" id="prev-edu"></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;

    // Bind inputs to live preview
    const nameIn = document.getElementById('res-input-name');
    const roleIn = document.getElementById('res-input-role');
    const contactIn = document.getElementById('res-input-contact');
    const summaryIn = document.getElementById('res-input-summary');
    const skillsIn = document.getElementById('res-input-skills');
    const expIn = document.getElementById('res-input-exp');
    const projIn = document.getElementById('res-input-projects');
    const eduIn = document.getElementById('res-input-edu');

    const updatePreview = () => {
      document.getElementById('prev-name').innerText = nameIn.value || "Your Name";
      document.getElementById('prev-role').innerText = roleIn.value || "Target Role";
      document.getElementById('prev-contact').innerText = contactIn.value || "Email • Phone • Location";
      document.getElementById('prev-summary').innerText = summaryIn.value;
      document.getElementById('prev-skills').innerText = skillsIn.value;
      document.getElementById('prev-exp').innerText = expIn.value;
      document.getElementById('prev-projects').innerText = projIn.value;
      document.getElementById('prev-edu').innerText = eduIn.value;

      const evalData = {
        experience: expIn.value,
        projects: projIn.value,
        skills: skillsIn.value,
        summary: summaryIn.value
      };

      const { score, hints } = this.calculateAtsScore(evalData);
      document.getElementById('ats-score-display').innerText = `${score}%`;
      document.getElementById('ats-score-feedback').innerText = hints.length > 0 
        ? `Tip: ${hints[0]}` 
        : "Excellent keyword and metric density!";
    };

    const loadSample = () => {
      nameIn.value = this.sampleData.fullName;
      roleIn.value = this.sampleData.role;
      contactIn.value = `${this.sampleData.email} • ${this.sampleData.phone} • ${this.sampleData.location} • ${this.sampleData.github}`;
      summaryIn.value = this.sampleData.summary;
      skillsIn.value = this.sampleData.skills;
      expIn.value = this.sampleData.experience;
      projIn.value = this.sampleData.projects;
      eduIn.value = this.sampleData.education;
      updatePreview();
    };

    [nameIn, roleIn, contactIn, summaryIn, skillsIn, expIn, projIn, eduIn].forEach(input => {
      input.addEventListener('input', updatePreview);
    });

    document.getElementById('prefill-resume-btn').addEventListener('click', loadSample);
    document.getElementById('print-resume-btn').addEventListener('click', () => {
      window.print();
    });

    loadSample();
  }
};
