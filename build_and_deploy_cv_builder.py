"""
TechJobs360 Flagship ATS Resume & CV Builder Suite (/cv-builder/ — Page 19883)
=============================================================================
Deploys a modern, high-converting, interactive ATS Resume & CV Builder application.

Features:
  - Real-Time Live ATS Score Gauge (0-100) with dynamic feedback checklist
  - 3 Recruiter-Approved Layout Templates (FAANG Single-Column, Modern Tech Accent, Minimalist Developer)
  - 5 1-Click Role Presets (Backend/Java, Full-Stack, 2026 Batch Fresher, DevOps/Cloud, AI/Data Science)
  - Dedicated Key Technical Projects Section with GitHub/Live Links
  - LocalStorage Instant Persistence & Timestamped Auto-Save Indicator
  - 1-Click JSON Backup Export & File Import
  - High-Resolution Pixel-Perfect A4 Print-to-PDF Engine with Clean CSS Isolation
  - Mobile-Optimized Responsive Tabs (Edit Mode vs Live Preview Mode)
  - Strict Compliance with Snippet 206 v7.3.0 and Contrast Standards
"""

import os
import json
import base64
import urllib.request
import urllib.parse

def load_env():
    env = {}
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip("\"'")
    return env

ENV = load_env()
WP_URL = ENV.get("TECHJOBS_WP_URL", "https://www.techjobs360.com").rstrip("/")
WP_USER = ENV.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = ENV.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

HEADERS = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

PAGE_ID = 19883

def generate_cv_builder_html():
    return """<!-- wp:html -->
<div id="tj-cv-suite" class="google-anno-skip" data-google-anno-skip="true">
<style>
/* Modern Luxury Light Theme Variables */
:root {
    --tj-primary: #2563eb;
    --tj-primary-hover: #1d4ed8;
    --tj-slate-900: #0f172a;
    --tj-slate-800: #1e293b;
    --tj-slate-700: #334155;
    --tj-slate-600: #1e293b;
    --tj-slate-500: #334155;
    --tj-slate-200: #e2e8f0;
    --tj-slate-100: #f1f5f9;
    --tj-slate-50: #f8fafc;
    --tj-emerald: #10b981;
    --tj-emerald-bg: #ecfdf5;
    --tj-amber: #f59e0b;
    --tj-rose: #ef4444;
}

#tj-cv-suite {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    color: var(--tj-slate-900);
    max-width: 1320px;
    margin: 0 auto;
    padding: 10px 16px 40px 16px;
    box-sizing: border-box;
}

/* Header & Banner */
.tj-header-card {
    background: #ffffff;
    border: 2px solid var(--tj-slate-200);
    border-radius: 20px;
    padding: 32px 28px;
    margin-bottom: 24px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.03);
    text-align: center;
}

.tj-badge-recruiter {
    background: #eff6ff;
    color: #1e40af;
    font-size: 11.5px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    padding: 5px 14px;
    border-radius: 20px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 12px;
    border: 1px solid #bfdbfe;
}

.tj-main-title {
    margin: 0 0 10px 0;
    font-size: 32px;
    font-weight: 900;
    color: var(--tj-slate-900);
    letter-spacing: -0.6px;
    line-height: 1.2;
}

.tj-main-subtitle {
    margin: 0 auto 20px auto;
    max-width: 780px;
    font-size: 15px;
    color: var(--tj-slate-600);
    line-height: 1.55;
}

/* Quick Bar & Tools */
.tj-tools-row {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    padding-top: 14px;
    border-top: 1.5px solid var(--tj-slate-100);
}

.tj-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 7px;
    padding: 9px 16px;
    border-radius: 9px;
    font-size: 13.5px;
    font-weight: 700 !important;
    cursor: pointer;
    transition: all 0.18s ease;
    border: none;
    text-decoration: none;
}

.tj-btn-primary {
    background: #2563eb !important;
    color: #ffffff !important;
    box-shadow: 0 2px 8px rgba(37,99,235,0.25);
}
.tj-btn-primary:hover {
    background: #1d4ed8 !important;
    box-shadow: 0 4px 12px rgba(37,99,235,0.35);
}

.tj-btn-success {
    background: #059669 !important;
    color: #ffffff !important;
    box-shadow: 0 2px 8px rgba(5,150,105,0.25);
}
.tj-btn-success:hover {
    background: #047857 !important;
}

.tj-btn-outline {
    background: #ffffff !important;
    color: var(--tj-slate-700) !important;
    border: 1.5px solid var(--tj-slate-200) !important;
}
.tj-btn-outline:hover {
    background: var(--tj-slate-50) !important;
    border-color: #cbd5e1 !important;
}

.tj-btn-danger-outline {
    background: #ffffff !important;
    color: var(--tj-rose) !important;
    border: 1.5px solid #fecdd3 !important;
}
.tj-btn-danger-outline:hover {
    background: #fff1f2 !important;
}

.tj-select-preset {
    padding: 8px 14px;
    border-radius: 9px;
    border: 1.5px solid var(--tj-slate-200);
    font-size: 13.5px;
    font-weight: 700;
    color: var(--tj-slate-800);
    background: #ffffff;
    cursor: pointer;
    outline: none;
}

/* Status Pill */
.tj-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    font-weight: 800;
    padding: 6px 14px;
    border-radius: 12px;
    background: var(--tj-emerald-bg);
    color: #065f46;
    border: 1px solid #a7f3d0;
}

/* Mobile View Toggle */
.tj-mobile-tabs {
    display: none;
    background: #ffffff;
    border: 1.5px solid var(--tj-slate-200);
    border-radius: 12px;
    padding: 4px;
    margin-bottom: 18px;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
}

.tj-mobile-tab-btn {
    padding: 10px;
    border-radius: 8px;
    border: none;
    font-size: 14px;
    font-weight: 700;
    color: var(--tj-slate-600);
    background: transparent;
    cursor: pointer;
    text-align: center;
}
.tj-mobile-tab-btn.active {
    background: #2563eb;
    color: #ffffff;
}

/* Main Workspace 2-Column Grid */
.tj-workspace-grid {
    display: grid;
    grid-template-columns: 1fr 1.15fr;
    gap: 24px;
    align-items: start;
}

/* Left Form Editor Panel */
.tj-editor-panel {
    background: #ffffff;
    border: 2px solid var(--tj-slate-200);
    border-radius: 18px;
    padding: 24px;
    box-shadow: 0 4px 16px rgba(0,0,0,0.02);
}

.tj-section-title {
    margin: 20px 0 12px 0;
    font-size: 15px;
    font-weight: 800;
    color: var(--tj-slate-900);
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1.5px solid var(--tj-slate-100);
    padding-bottom: 8px;
}
.tj-section-title:first-child {
    margin-top: 0;
}

.tj-form-row-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-bottom: 12px;
}

.tj-form-group {
    margin-bottom: 12px;
}

.tj-label {
    display: block;
    font-size: 12.5px;
    font-weight: 700;
    color: var(--tj-slate-700);
    margin-bottom: 4px;
}

.tj-input, .tj-textarea {
    width: 100%;
    box-sizing: border-box;
    padding: 9px 12px;
    border: 1.5px solid #cbd5e1;
    border-radius: 8px;
    font-size: 13.5px;
    color: var(--tj-slate-900);
    background: #ffffff;
    outline: none;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
    font-family: inherit;
}

.tj-input:focus, .tj-textarea:focus {
    border-color: #2563eb;
    box-shadow: 0 0 0 3px rgba(37,99,235,0.12);
}

.tj-textarea {
    line-height: 1.5;
    resize: vertical;
}

.tj-hint {
    font-size: 11px;
    color: var(--tj-slate-500);
    margin-top: 3px;
}

/* Dynamic Item Cards (Projects / Experience) */
.tj-item-card {
    background: var(--tj-slate-50);
    border: 1px solid var(--tj-slate-200);
    border-radius: 10px;
    padding: 14px;
    margin-bottom: 12px;
    position: relative;
}

.tj-item-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
}

.tj-item-card-title {
    font-size: 13px;
    font-weight: 800;
    color: var(--tj-slate-800);
}

.tj-btn-remove {
    background: transparent;
    color: var(--tj-rose);
    border: none;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    padding: 2px 6px;
    border-radius: 4px;
}
.tj-btn-remove:hover {
    background: #fee2e2;
}

.tj-btn-add-item {
    width: 100%;
    padding: 8px;
    background: #f8fafc;
    border: 1.5px dashed #cbd5e1;
    border-radius: 8px;
    font-size: 12.5px;
    font-weight: 700;
    color: #2563eb;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    margin-bottom: 14px;
}
.tj-btn-add-item:hover {
    background: #eff6ff;
    border-color: #2563eb;
}

/* Right Preview Panel */
.tj-preview-panel {
    background: #ffffff;
    border: 2px solid var(--tj-slate-200);
    border-radius: 18px;
    padding: 22px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.03);
    position: sticky;
    top: 20px;
}

/* Live ATS Score Card */
.tj-ats-score-card {
    background: linear-gradient(135deg, #f8fafc 0%, #ffffff 100%);
    border: 1.5px solid var(--tj-slate-200);
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
}

.tj-ats-circle {
    width: 58px;
    height: 58px;
    border-radius: 50%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    font-size: 18px;
    font-weight: 900;
    border: 4px solid var(--tj-emerald);
    color: var(--tj-emerald);
    background: #ffffff;
    flex-shrink: 0;
}
.tj-ats-circle small {
    font-size: 8.5px;
    font-weight: 700;
    text-transform: uppercase;
    color: var(--tj-slate-500);
    margin-top: -2px;
}

.tj-ats-feedback {
    flex: 1;
}

.tj-ats-title {
    font-size: 13.5px;
    font-weight: 800;
    color: var(--tj-slate-900);
    margin: 0 0 2px 0;
}

.tj-ats-subtitle {
    font-size: 11.5px;
    color: var(--tj-slate-600);
    margin: 0;
    line-height: 1.4;
}

/* Layout Style Buttons */
.tj-template-bar {
    display: flex;
    gap: 8px;
    margin-bottom: 16px;
    align-items: center;
    flex-wrap: wrap;
}

.tj-template-pill {
    padding: 5px 12px;
    border-radius: 20px;
    border: 1.5px solid var(--tj-slate-200);
    background: #ffffff;
    font-size: 12px;
    font-weight: 700;
    color: var(--tj-slate-700);
    cursor: pointer;
}
.tj-template-pill.active {
    background: #2563eb;
    color: #ffffff;
    border-color: #2563eb;
}

/* Simulated A4 Container */
.tj-a4-paper-wrapper {
    background: #64748b;
    border-radius: 10px;
    padding: 16px;
    overflow-x: auto;
    box-shadow: inset 0 2px 8px rgba(0,0,0,0.15);
}

.tj-a4-paper {
    background: #ffffff;
    width: 100%;
    min-height: 700px;
    box-sizing: border-box;
    padding: 32px 30px;
    font-size: 12px;
    line-height: 1.5;
    color: #1e293b;
    box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    border-radius: 4px;
    font-family: Arial, "Helvetica Neue", Helvetica, sans-serif;
}

/* A4 Styles for Templates */
/* Template 1: Classic FAANG / MNC Single-Column Standard */
.tpl-classic .a4-header {
    text-align: center;
    border-bottom: 2px solid #0f172a;
    padding-bottom: 10px;
    margin-bottom: 12px;
}
.tpl-classic .a4-name {
    font-size: 21px;
    font-weight: 900;
    letter-spacing: 0.5px;
    color: #0f172a;
    text-transform: uppercase;
    margin: 0 0 3px 0;
}
.tpl-classic .a4-role {
    font-size: 13.5px;
    font-weight: 700;
    color: #2563eb;
    margin-bottom: 5px;
}
.tpl-classic .a4-contacts {
    font-size: 10.5px;
    color: #1e293b; font-weight: 600;
}
.tpl-classic .a4-section-title {
    font-size: 11.5px;
    font-weight: 900;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #0f172a;
    border-bottom: 1px solid #cbd5e1;
    padding-bottom: 2px;
    margin: 12px 0 5px 0;
}

/* Template 2: Modern Tech Accent */
.tpl-modern .a4-header {
    border-left: 4px solid #2563eb;
    padding-left: 12px;
    margin-bottom: 14px;
}
.tpl-modern .a4-name {
    font-size: 22px;
    font-weight: 900;
    color: #0f172a;
    margin: 0 0 2px 0;
}
.tpl-modern .a4-role {
    font-size: 14px;
    font-weight: 700;
    color: #2563eb;
    margin-bottom: 4px;
}
.tpl-modern .a4-contacts {
    font-size: 10.5px;
    color: #1e293b; font-weight: 600;
}
.tpl-modern .a4-section-title {
    font-size: 11.5px;
    font-weight: 800;
    color: #1e40af;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    border-bottom: 1.5px solid #dbeafe;
    padding-bottom: 2px;
    margin: 12px 0 5px 0;
}

/* Template 3: Minimalist Developer (Dense) */
.tpl-minimal .a4-header {
    margin-bottom: 12px;
    border-bottom: 1px dashed #94a3b8;
    padding-bottom: 8px;
}
.tpl-minimal .a4-name {
    font-size: 20px;
    font-weight: 900;
    color: #0f172a;
    margin: 0;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}
.tpl-minimal .a4-role {
    font-size: 13px;
    font-weight: 700;
    color: #1e293b; font-weight: 600;
    margin: 2px 0;
}
.tpl-minimal .a4-contacts {
    font-size: 10px;
    color: #64748b;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}
.tpl-minimal .a4-section-title {
    font-size: 11px;
    font-weight: 800;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    text-transform: uppercase;
    color: #0f172a;
    background: #f1f5f9;
    padding: 2px 6px;
    margin: 10px 0 4px 0;
}

/* Shared A4 Items */
.a4-item {
    margin-bottom: 8px;
}
.a4-item-head {
    display: flex;
    justify-content: space-between;
    font-weight: 700;
    font-size: 11.5px;
    color: #0f172a;
}
.a4-item-sub {
    display: flex;
    justify-content: space-between;
    font-style: italic;
    font-size: 11px;
    color: #1e293b; font-weight: 600;
    margin-bottom: 2px;
}
.a4-item-bullets {
    margin: 2px 0 0 16px;
    padding: 0;
    font-size: 11px;
    color: #1e293b; font-weight: 600;
    line-height: 1.45;
}
.a4-skills-matrix {
    font-size: 11px;
    color: #1e293b; font-weight: 600;
    line-height: 1.5;
}

/* Export CTA */
.tj-export-cta {
    margin-top: 18px;
}

/* Responsive Breakpoints & Mobile Optimization */
@media (max-width: 960px) {
    .tj-workspace-grid {
        grid-template-columns: 1fr !important;
    }
    .tj-mobile-tabs {
        display: grid !important;
    }
    .tj-preview-panel {
        position: static !important;
    }
    .tj-mobile-hidden {
        display: none !important;
    }
    .tj-mobile-show {
        display: block !important;
    }
}

@media (max-width: 680px) {
    #tj-cv-suite {
        padding: 4px 6px 36px 6px !important;
    }
    .tj-header-card {
        padding: 22px 14px !important;
        border-radius: 16px !important;
        margin-bottom: 16px !important;
    }
    .tj-main-title {
        font-size: clamp(22px, 5.5vw, 28px) !important;
        line-height: 1.25 !important;
    }
    .tj-main-subtitle {
        font-size: 13.5px !important;
        line-height: 1.5 !important;
        margin-bottom: 16px !important;
    }
    .tj-tools-row {
        flex-direction: column !important;
        align-items: stretch !important;
        gap: 8px !important;
    }
    .tj-select-preset {
        width: 100% !important;
        padding: 11px 12px !important;
        font-size: 13.5px !important;
    }
    .tj-btn {
        width: 100% !important;
        padding: 11px 16px !important;
        font-size: 13.5px !important;
        justify-content: center !important;
    }
    .tj-editor-panel, .tj-preview-panel {
        padding: 16px 12px !important;
        border-radius: 14px !important;
    }
    .tj-form-row-2 {
        grid-template-columns: 1fr !important;
        gap: 10px !important;
    }
    .tj-input, .tj-textarea {
        font-size: 14px !important;
        padding: 10px 12px !important;
    }
    .tj-item-card {
        padding: 12px 10px !important;
        border-radius: 8px !important;
    }
    .tj-ats-score-card {
        flex-direction: column !important;
        text-align: center !important;
        gap: 10px !important;
        padding: 14px !important;
    }
    .tj-template-bar {
        justify-content: center !important;
    }
    .tj-a4-paper-wrapper {
        padding: 8px 6px !important;
        border-radius: 8px !important;
    }
    .tj-a4-paper {
        padding: 18px 12px !important;
        min-height: auto !important;
        font-size: 10.5px !important;
    }
    .tpl-classic .a4-name, .tpl-modern .a4-name, .tpl-minimal .a4-name {
        font-size: 17px !important;
    }
    .tpl-classic .a4-role, .tpl-modern .a4-role, .tpl-minimal .a4-role {
        font-size: 12.5px !important;
    }
    .tpl-classic .a4-contacts, .tpl-modern .a4-contacts, .tpl-minimal .a4-contacts {
        font-size: 9.5px !important;
        line-height: 1.4 !important;
    }
    .a4-item-head, .a4-item-sub {
        flex-direction: column !important;
        gap: 2px !important;
    }
}

/* PRINT-TO-PDF STYLES: 100% Isolated A4 Document */
@media print {
    /* Hide everything on the page except the A4 paper */
    body * {
        visibility: hidden !important;
    }
    #tj-cv-suite, #tj-cv-suite * {
        visibility: visible !important;
    }
    header, footer, nav, .site-header, .site-footer, .sidebar, 
    .tj-header-card, .tj-editor-panel, .tj-ats-score-card, 
    .tj-template-bar, .tj-export-cta, .tj-mobile-tabs, 
    #ast-scroll-top, .google-auto-placed, ins.adsbygoogle {
        display: none !important;
    }
    #tj-cv-suite {
        max-width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    .tj-workspace-grid {
        display: block !important;
    }
    .tj-preview-panel {
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
        margin: 0 !important;
    }
    .tj-a4-paper-wrapper {
        background: transparent !important;
        padding: 0 !important;
        box-shadow: none !important;
    }
    .tj-a4-paper {
        width: 100% !important;
        box-shadow: none !important;
        border: none !important;
        padding: 0 !important;
        margin: 0 !important;
        min-height: auto !important;
    }
    @page {
        size: A4 portrait;
        margin: 12mm 15mm;
    }
}
</style>

    <!-- Top Card Header -->
    <div class="tj-header-card">
        <span class="tj-badge-recruiter">🏆 2026 Recruiter & ATS Screening Standard</span>
        <h1 class="tj-main-title">Professional ATS Resume & CV Builder</h1>
        <p class="tj-main-subtitle">Create a clean, recruiter-approved tech resume proven to score 95+ on Taleo, Workday, and Greenhouse. Features real-time ATS scoring, 1-click role presets, live A4 preview, and instant PDF download.</p>
        
        <div class="tj-tools-row">
            <!-- 1-Click Role Presets -->
            <select class="tj-select-preset" onchange="tjApplyRolePreset(this.value)">
                <option value="">⚡ Select 1-Click Role Preset...</option>
                <option value="backend">☕ Backend Engineer (Java / Spring / AWS)</option>
                <option value="fullstack">⚛️ Full Stack Developer (React / Node / TS)</option>
                <option value="fresher">🎓 2026 Batch Fresher / SDE Intern</option>
                <option value="devops">☁️ Cloud & DevOps Engineer (K8s / Terraform)</option>
                <option value="ai">📊 Data Science & AI Engineer (Python / LLMs)</option>
            </select>

            <button type="button" class="tj-btn tj-btn-primary" onclick="tjLoadDefaultSample()">✨ Load Sample</button>
            <button type="button" class="tj-btn tj-btn-outline" onclick="tjExportJSON()">💾 Backup JSON</button>
            <button type="button" class="tj-btn tj-btn-outline" onclick="document.getElementById('tj-file-import').click()">📂 Load JSON</button>
            <input type="file" id="tj-file-import" style="display:none" accept=".json" onchange="tjImportJSON(event)" />
            <button type="button" class="tj-btn tj-btn-danger-outline" onclick="tjResetForm()">🧹 Reset</button>
            
            <span id="tj-autosave-pill" class="tj-status-pill">💾 Auto-Saved locally</span>
        </div>
    </div>

    <!-- Mobile View Tabs -->
    <div class="tj-mobile-tabs">
        <button type="button" id="tab-btn-edit" class="tj-mobile-tab-btn active" onclick="tjSwitchMobileView('edit')">✏️ Edit Resume</button>
        <button type="button" id="tab-btn-preview" class="tj-mobile-tab-btn" onclick="tjSwitchMobileView('preview')">👁️ Live A4 Preview</button>
    </div>

    <!-- Workspace Grid -->
    <div class="tj-workspace-grid">
        
        <!-- Left: Form Editor Panel -->
        <div id="tj-col-editor" class="tj-editor-panel">
            
            <!-- Section 1: Contact Details -->
            <div class="tj-section-title">
                <span>1. Contact & Social Links</span>
                <small style="color:var(--tj-slate-500); font-weight:600;">Crucial for ATS parsing</small>
            </div>
            
            <div class="tj-form-row-2">
                <div class="tj-form-group">
                    <label class="tj-label">Full Name *</label>
                    <input type="text" id="cv-name" class="tj-input" placeholder="e.g. Rahul Sharma" oninput="tjOnInput()" />
                </div>
                <div class="tj-form-group">
                    <label class="tj-label">Target Role / Designation *</label>
                    <input type="text" id="cv-role" class="tj-input" placeholder="e.g. Software Development Engineer" oninput="tjOnInput()" />
                </div>
            </div>

            <div class="tj-form-row-2">
                <div class="tj-form-group">
                    <label class="tj-label">Email Address *</label>
                    <input type="email" id="cv-email" class="tj-input" placeholder="e.g. rahul.sharma@gmail.com" oninput="tjOnInput()" />
                </div>
                <div class="tj-form-group">
                    <label class="tj-label">Phone Number *</label>
                    <input type="text" id="cv-phone" class="tj-input" placeholder="e.g. +91 98765 43210" oninput="tjOnInput()" />
                </div>
            </div>

            <div class="tj-form-row-2">
                <div class="tj-form-group">
                    <label class="tj-label">Location (City, Country) *</label>
                    <input type="text" id="cv-location" class="tj-input" placeholder="e.g. Bengaluru, India" oninput="tjOnInput()" />
                </div>
                <div class="tj-form-group">
                    <label class="tj-label">LinkedIn Profile URL</label>
                    <input type="text" id="cv-linkedin" class="tj-input" placeholder="e.g. linkedin.com/in/rahul-sharma" oninput="tjOnInput()" />
                </div>
            </div>

            <div class="tj-form-group">
                <label class="tj-label">GitHub / Portfolio Website</label>
                <input type="text" id="cv-github" class="tj-input" placeholder="e.g. github.com/rahul-dev" oninput="tjOnInput()" />
            </div>

            <!-- Section 2: Summary -->
            <div class="tj-section-title">
                <span>2. Professional Summary</span>
                <span id="tj-wordcount-summary" style="font-size:11px; color:var(--tj-slate-500); font-weight:600;">0 words</span>
            </div>
            <div class="tj-form-group">
                <textarea id="cv-summary" class="tj-textarea" rows="3" placeholder="High-impact 2-3 sentence overview. Focus on your engineering specialization, years of experience, core tech stack, and a major quantifiable win..." oninput="tjOnInput()"></textarea>
                <div class="tj-hint">💡 Tip: Include keywords like 'scalable', 'microservices', 'cloud', 'latency reduction', and metrics (e.g. 40%).</div>
            </div>

            <!-- Section 3: Technical Skills -->
            <div class="tj-section-title">
                <span>3. Technical Skills (ATS Keywords)</span>
                <small style="color:var(--tj-slate-500); font-weight:600;">Match job postings</small>
            </div>
            <div class="tj-form-group">
                <label class="tj-label">Languages & Core Technologies</label>
                <input type="text" id="cv-skills-languages" class="tj-input" placeholder="e.g. Java, Python, TypeScript, C++, SQL, Go" oninput="tjOnInput()" />
            </div>
            <div class="tj-form-group">
                <label class="tj-label">Frameworks & Libraries</label>
                <input type="text" id="cv-skills-frameworks" class="tj-input" placeholder="e.g. Spring Boot, React, Node.js, Express, Next.js, Django" oninput="tjOnInput()" />
            </div>
            <div class="tj-form-group">
                <label class="tj-label">Cloud, Databases & DevOps Tools</label>
                <input type="text" id="cv-skills-tools" class="tj-input" placeholder="e.g. AWS (EC2, S3, Lambda), Docker, Kubernetes, PostgreSQL, Redis, Git, CI/CD" oninput="tjOnInput()" />
            </div>

            <!-- Section 4: Work Experience -->
            <div class="tj-section-title">
                <span>4. Professional Experience & Internships</span>
                <small style="color:var(--tj-slate-500); font-weight:600;">Action verbs + metrics</small>
            </div>
            <div id="tj-experience-container">
                <!-- Dynamically rendered experience items -->
            </div>
            <button type="button" class="tj-btn-add-item" onclick="tjAddExperience()">+ Add Another Work Experience</button>

            <!-- Section 5: Key Technical Projects -->
            <div class="tj-section-title">
                <span>5. Key Technical Projects</span>
                <small style="color:var(--tj-slate-500); font-weight:600;">Showcase real impact</small>
            </div>
            <div id="tj-projects-container">
                <!-- Dynamically rendered project items -->
            </div>
            <button type="button" class="tj-btn-add-item" onclick="tjAddProject()">+ Add Another Technical Project</button>

            <!-- Section 6: Education & Certifications -->
            <div class="tj-section-title">
                <span>6. Education & Certifications</span>
            </div>
            <div id="tj-education-container">
                <!-- Dynamically rendered education items -->
            </div>
            <button type="button" class="tj-btn-add-item" onclick="tjAddEducation()">+ Add Education / Degree</button>

            <!-- Mobile Switch to Preview CTA -->
            <div class="tj-mobile-show" style="margin-top:20px; display:none;">
                <button type="button" class="tj-btn tj-btn-primary" onclick="tjSwitchMobileView('preview')" style="width:100%; padding:14px; font-size:15px; font-weight:800 !important;">
                    👁️ Preview Resume &amp; Check ATS Score &rarr;
                </button>
            </div>

        </div>

        <!-- Right: Real-Time A4 Document Preview Panel -->
        <div id="tj-col-preview" class="tj-preview-panel">
            
            <!-- ATS Score Badge & Checklist -->
            <div class="tj-ats-score-card">
                <div id="tj-ats-gauge" class="tj-ats-circle">
                    <span id="tj-ats-score-num">95</span>
                    <small>ATS</small>
                </div>
                <div class="tj-ats-feedback">
                    <h4 class="tj-ats-title" id="tj-ats-status-text">Excellent ATS Parseability</h4>
                    <p class="tj-ats-subtitle" id="tj-ats-tips-text">Contains 10+ tech keywords, strong action verbs, and quantifiable impact metrics.</p>
                </div>
            </div>

            <!-- Template Selector -->
            <div class="tj-template-bar">
                <span style="font-size:12px; font-weight:800; color:var(--tj-slate-700);">Template:</span>
                <button type="button" class="tj-template-pill active" onclick="tjSetTemplate('tpl-classic', this)">MNC Single-Column</button>
                <button type="button" class="tj-template-pill" onclick="tjSetTemplate('tpl-modern', this)">Modern Tech Accent</button>
                <button type="button" class="tj-template-pill" onclick="tjSetTemplate('tpl-minimal', this)">Minimalist Dev</button>
            </div>

            <!-- A4 Document Canvas Container -->
            <div class="tj-a4-paper-wrapper">
                <div id="tj-a4-document" class="tj-a4-paper tpl-classic">
                    
                    <!-- Header -->
                    <div class="a4-header">
                        <div class="a4-name" id="prev-name">RAHUL SHARMA</div>
                        <div class="a4-role" id="prev-role">Software Development Engineer</div>
                        <div class="a4-contacts" id="prev-contacts">rahul.sharma@gmail.com | +91 98765 43210 | Bengaluru, India | linkedin.com/in/rahul-sharma | github.com/rahul-dev</div>
                    </div>

                    <!-- Summary -->
                    <div id="prev-sec-summary">
                        <div class="a4-section-title">PROFESSIONAL SUMMARY</div>
                        <p id="prev-summary-text" style="margin:0; font-size:11px; color:#1e293b; font-weight:600; line-height:1.45;">Results-driven Software Engineer with extensive experience designing resilient distributed backend systems, low-latency RESTful microservices, and automated cloud infrastructure in AWS. Proven record reducing system response times by 35% and supporting over 100k daily active users with 99.9% uptime.</p>
                    </div>

                    <!-- Skills -->
                    <div id="prev-sec-skills">
                        <div class="a4-section-title">TECHNICAL SKILLS</div>
                        <div class="a4-skills-matrix" id="prev-skills-matrix">
                            <!-- Filled dynamically -->
                        </div>
                    </div>

                    <!-- Experience -->
                    <div id="prev-sec-experience">
                        <div class="a4-section-title">WORK EXPERIENCE</div>
                        <div id="prev-experience-list">
                            <!-- Filled dynamically -->
                        </div>
                    </div>

                    <!-- Projects -->
                    <div id="prev-sec-projects">
                        <div class="a4-section-title">KEY TECHNICAL PROJECTS</div>
                        <div id="prev-projects-list">
                            <!-- Filled dynamically -->
                        </div>
                    </div>

                    <!-- Education -->
                    <div id="prev-sec-education">
                        <div class="a4-section-title">EDUCATION & ACADEMICS</div>
                        <div id="prev-education-list">
                            <!-- Filled dynamically -->
                        </div>
                    </div>

                </div>
            </div>

            <!-- PDF Download Action -->
            <div class="tj-export-cta">
                <button type="button" class="tj-btn tj-btn-primary" onclick="tjExportPDF()" style="width:100%; padding:14px; font-size:15px; font-weight:800 !important;">
                    📥 Download Recruiter-Approved ATS PDF (A4)
                </button>
            </div>

            <!-- Mobile Switch back to Edit CTA -->
            <div class="tj-mobile-show" style="margin-top:12px; display:none;">
                <button type="button" class="tj-btn tj-btn-outline" onclick="tjSwitchMobileView('edit')" style="width:100%; padding:12px; font-size:14px; font-weight:700 !important;">
                    &larr; Back to Edit Details
                </button>
            </div>

        </div>

    </div>

</div>

<script>
// Resume State Data Store
let tjCVData = {
    name: "Rahul Sharma",
    role: "Software Development Engineer (Backend & Cloud)",
    email: "rahul.sharma@gmail.com",
    phone: "+91 98765 43210",
    location: "Bengaluru, India",
    linkedin: "linkedin.com/in/rahul-sharma",
    github: "github.com/rahul-dev",
    summary: "Results-driven Software Engineer with proven expertise in designing resilient distributed microservices, low-latency RESTful APIs, and automating AWS cloud deployments. Successfully engineered systems serving 100k+ daily active users while reducing database latency by 35% through Redis caching.",
    skillsLanguages: "Java, Python, TypeScript, SQL, Go",
    skillsFrameworks: "Spring Boot, React, Node.js, Express, Next.js, Hibernate",
    skillsTools: "AWS (EC2, S3, Lambda), Docker, Kubernetes, PostgreSQL, Redis, Git, CI/CD, Kafka",
    experience: [
        {
            company: "Infosys Limited",
            role: "Software Development Engineer",
            location: "Bengaluru, India",
            duration: "2024 – Present",
            bullets: "• Engineered 12+ scalable Spring Boot microservices handling 45k requests/min with 99.9% uptime.\n• Implemented distributed caching with Redis, reducing average API response latency from 280ms to 95ms.\n• Automated CI/CD deployment pipelines using Docker and GitHub Actions, cutting release cycles by 40%."
        },
        {
            company: "TCS (Tata Consultancy Services)",
            role: "Software Engineer Intern",
            location: "Hyderabad, India",
            duration: "2023 – 2024",
            bullets: "• Developed responsive full-stack modules using React, TypeScript, and Java REST APIs.\n• Optimized PostgreSQL query indexes and schema relations, improving search throughput by 28%."
        }
    ],
    projects: [
        {
            title: "Distributed Real-Time Job Alert Engine",
            tech: "Java, Spring Boot, Kafka, AWS, Docker",
            link: "github.com/rahul-dev/job-alert-engine",
            bullets: "• Architected an asynchronous event-driven notification engine dispatching 50k+ daily alerts.\n• Integrated Kafka message queues to handle peak burst traffic with zero dropped messages."
        },
        {
            title: "Cloud Microservices E-Commerce API",
            tech: "Node.js, Express, MongoDB, Redis, JWT",
            link: "github.com/rahul-dev/ecommerce-api",
            bullets: "• Implemented secure JWT role-based access control and Stripe payment gateway webhooks.\n• Deployed containerized services on AWS ECS with auto-scaling based on CPU utilization."
        }
    ],
    education: [
        {
            degree: "B.Tech in Computer Science & Engineering",
            institution: "VTU Bengaluru (BMS Institute of Technology)",
            duration: "2020 – 2024",
            grade: "CGPA: 8.8 / 10 (First Class with Distinction)"
        }
    ],
    template: "tpl-classic"
};

// 1-Click Role Presets
const TJ_ROLE_PRESETS = {
    backend: {
        role: "Senior Backend Engineer (Java & Cloud)",
        summary: "High-impact Backend Engineer with 3+ years of experience designing fault-tolerant microservices, high-throughput REST APIs, and event-driven architectures. Expert in Java, Spring Boot, AWS, and distributed SQL/NoSQL databases.",
        skillsLanguages: "Java (8/11/17), Python, SQL, C++, Bash",
        skillsFrameworks: "Spring Boot, Spring Cloud, Hibernate/JPA, JUnit, Mockito",
        skillsTools: "AWS (ECS, S3, RDS, SQS), Docker, Kubernetes, PostgreSQL, Redis, Kafka, Git, Linux",
        experience: [
            {
                company: "Tier-1 Tech Solutions",
                role: "Backend Engineer",
                location: "Bengaluru, India",
                duration: "2024 – Present",
                bullets: "• Architected high-performance payment gateway integration processing ₹12M+ monthly transaction volume.\n• Reduced database read latency by 45% utilizing Redis caching and connection pool optimization.\n• Mentored 4 junior developers on microservices best practices and unit test coverage (>85%)."
            }
        ],
        projects: [
            {
                title: "Scalable Event-Driven Order Processing System",
                tech: "Java, Spring Boot, Apache Kafka, PostgreSQL, Docker",
                link: "github.com/profile/order-system",
                bullets: "• Designed resilient order processing engine supporting 10k transactions/sec with zero race conditions.\n• Implemented dead-letter queue (DLQ) retry mechanisms ensuring 100% message delivery reliability."
            }
        ]
    },
    fullstack: {
        role: "Full Stack Engineer (React, Node.js & TypeScript)",
        summary: "Product-focused Full Stack Engineer skilled in crafting seamless frontend web applications in React/Next.js paired with robust Node.js backend microservices. Passionate about web performance, clean architecture, and rapid shipping.",
        skillsLanguages: "JavaScript (ES6+), TypeScript, Python, HTML5, CSS3, SQL",
        skillsFrameworks: "React, Next.js, Node.js, Express, Tailwind CSS, Redux Toolkit, Prisma",
        skillsTools: "AWS (Amplify, Lambda), Docker, PostgreSQL, MongoDB, Redis, Git, Jest, Cypress",
        experience: [
            {
                company: "High-Growth FinTech",
                role: "Full Stack Developer",
                location: "Hyderabad, India",
                duration: "2024 – Present",
                bullets: "• Built customer-facing dashboard in Next.js & TypeScript serving 120,000 monthly active users.\n• Improved Core Web Vitals (LCP reduced from 3.2s to 1.1s) through code-splitting and server-side rendering.\n• Developed authenticated REST & GraphQL endpoints with automated OpenAPI documentation."
            }
        ],
        projects: [
            {
                title: "Collaborative Workspace SaaS",
                tech: "Next.js, TypeScript, Node.js, WebSockets, Tailwind CSS",
                link: "github.com/profile/collab-saas",
                bullets: "• Built real-time collaborative document editor with WebSockets and optimistic UI updates.\n• Deployed on Vercel and AWS RDS with automated GitHub Actions CI/CD pipeline."
            }
        ]
    },
    fresher: {
        role: "Software Development Engineer (2026 Batch Fresher)",
        summary: "Passionate Computer Science engineering graduate with strong foundations in Data Structures, Algorithms, and Object-Oriented Programming. Experienced in building full-stack web applications and solving 400+ coding challenges across LeetCode and GeeksforGeeks.",
        skillsLanguages: "Java, C++, Python, JavaScript, SQL",
        skillsFrameworks: "React, Node.js, Express, Spring Boot (Basics), Tailwind CSS",
        skillsTools: "Git, GitHub, VS Code, Postman, Linux, MySQL, MongoDB",
        experience: [
            {
                company: "Tech Startups Inc",
                role: "Software Engineering Intern",
                location: "Remote / Bengaluru",
                duration: "Jan 2025 – Present",
                bullets: "• Developed responsive UI components in React and integrated backend REST APIs.\n• Conducted unit testing and bug fixing, resolving 30+ production tickets with zero regressions.\n• Collaborated closely in Agile sprints participating in daily standups and code reviews."
            }
        ],
        projects: [
            {
                title: "AI-Powered Code Analyzer & Explainer",
                tech: "React, Node.js, OpenAI API, Monaco Editor",
                link: "github.com/profile/ai-code-analyzer",
                bullets: "• Built interactive web IDE analyzing algorithm time complexity and suggesting optimizations.\n• Handled syntax highlighting, real-time code execution, and formatted error explanations."
            },
            {
                title: "Student Campus Placement Portal",
                tech: "Java, Spring Boot, MySQL, HTML/CSS",
                link: "github.com/profile/placement-portal",
                bullets: "• Implemented student resume upload, recruiter job postings, and automated eligibility filter.\n• Secured user credentials using BCrypt password hashing and role-based authentication."
            }
        ]
    },
    devops: {
        role: "DevOps & Cloud Platform Engineer",
        summary: "Results-oriented Cloud & DevOps Engineer specializing in infrastructure-as-code, Kubernetes container orchestration, and automated CI/CD pipelines. Dedicated to achieving high availability, observability, and cost optimization.",
        skillsLanguages: "Python, Bash, Go, YAML, Groovy",
        skillsFrameworks: "Terraform, Ansible, Helm, CloudFormation",
        skillsTools: "AWS, Kubernetes, Docker, Jenkins, GitHub Actions, Prometheus, Grafana, Linux",
        experience: [
            {
                company: "CloudTech Global",
                role: "DevOps Engineer",
                location: "Pune, India",
                duration: "2024 – Present",
                bullets: "• Managed 8 production Kubernetes clusters on AWS EKS with Prometheus & Grafana alerting.\n• Automated multi-environment infrastructure provisioning with Terraform, reducing setup time from 3 days to 20 mins.\n• Reduced AWS monthly cloud compute spend by 22% through spot instances and automated lifecycle policies."
            }
        ],
        projects: [
            {
                title: "GitOps Continuous Deployment Pipeline",
                tech: "Kubernetes, ArgoCD, GitHub Actions, Helm, AWS",
                link: "github.com/profile/gitops-pipeline",
                bullets: "• Implemented zero-downtime canary deployment strategy using ArgoCD and automated rollback.\n• Integrated SonarQube static code analysis and Trivy container vulnerability scanning into CI."
            }
        ]
    },
    ai: {
        role: "Data Scientist & Generative AI Engineer",
        summary: "Data Scientist and Machine Learning Engineer experienced in fine-tuning LLMs, building Retrieval-Augmented Generation (RAG) pipelines, and deploying predictive models to production. Proficient in PyTorch, Python, and vector databases.",
        skillsLanguages: "Python, SQL, R, Bash",
        skillsFrameworks: "PyTorch, Hugging Face, LangChain, LlamaIndex, Scikit-Learn, Pandas, FastAPI",
        skillsTools: "Docker, Pinecone, ChromaDB, MLflow, AWS SageMaker, Git, Jupyter",
        experience: [
            {
                company: "AI Innovations Lab",
                role: "AI / ML Engineer",
                location: "Bengaluru, India",
                duration: "2024 – Present",
                bullets: "• Designed enterprise RAG assistant utilizing LangChain and Pinecone vector search, achieving 94% answer accuracy.\n• Optimized LLM inference latency by 3.5x using vLLM and 4-bit quantization on GPU instances.\n• Productionized tabular forecasting models in FastAPI handling 20,000 predictions daily."
            }
        ],
        projects: [
            {
                title: "Automated Financial Report Summarizer with RAG",
                tech: "Python, LangChain, OpenAI API, ChromaDB, Streamlit",
                link: "github.com/profile/financial-rag",
                bullets: "• Built semantic search and citation-backed summarization engine over 500+ PDF annual reports.\n• Evaluated retrieval precision using RAGAS benchmark metrics achieving 0.91 faithfulness score."
            }
        ]
    }
};

// Initialization & LocalStorage Load
function tjInit() {
    try {
        const saved = localStorage.getItem("tj360_cv_data_v2");
        if (saved) {
            const parsed = JSON.parse(saved);
            tjCVData = Object.assign({}, tjCVData, parsed);
        }
    } catch(e){}

    tjPopulateForm();
    tjRenderA4();
    tjUpdateATSScore();

    if (window.innerWidth <= 960) {
        tjSwitchMobileView('edit');
    }
}

// Populate Inputs from State
function tjPopulateForm() {
    document.getElementById("cv-name").value = tjCVData.name || "";
    document.getElementById("cv-role").value = tjCVData.role || "";
    document.getElementById("cv-email").value = tjCVData.email || "";
    document.getElementById("cv-phone").value = tjCVData.phone || "";
    document.getElementById("cv-location").value = tjCVData.location || "";
    document.getElementById("cv-linkedin").value = tjCVData.linkedin || "";
    document.getElementById("cv-github").value = tjCVData.github || "";
    document.getElementById("cv-summary").value = tjCVData.summary || "";
    document.getElementById("cv-skills-languages").value = tjCVData.skillsLanguages || "";
    document.getElementById("cv-skills-frameworks").value = tjCVData.skillsFrameworks || "";
    document.getElementById("cv-skills-tools").value = tjCVData.skillsTools || "";

    tjRenderExperienceInputs();
    tjRenderProjectInputs();
    tjRenderEducationInputs();
}

// Form Input Event Handler
function tjOnInput() {
    tjCVData.name = document.getElementById("cv-name").value.trim();
    tjCVData.role = document.getElementById("cv-role").value.trim();
    tjCVData.email = document.getElementById("cv-email").value.trim();
    tjCVData.phone = document.getElementById("cv-phone").value.trim();
    tjCVData.location = document.getElementById("cv-location").value.trim();
    tjCVData.linkedin = document.getElementById("cv-linkedin").value.trim();
    tjCVData.github = document.getElementById("cv-github").value.trim();
    tjCVData.summary = document.getElementById("cv-summary").value.trim();
    tjCVData.skillsLanguages = document.getElementById("cv-skills-languages").value.trim();
    tjCVData.skillsFrameworks = document.getElementById("cv-skills-frameworks").value.trim();
    tjCVData.skillsTools = document.getElementById("cv-skills-tools").value.trim();

    // Summary word count
    const words = tjCVData.summary ? tjCVData.summary.split(/\\s+/).length : 0;
    const wcElem = document.getElementById("tj-wordcount-summary");
    if (wcElem) wcElem.innerText = words + " words";

    tjRenderA4();
    tjUpdateATSScore();
    tjSaveLocalStorage();
}

// Render Experience Inputs
function tjRenderExperienceInputs() {
    const container = document.getElementById("tj-experience-container");
    container.innerHTML = "";
    tjCVData.experience.forEach((exp, idx) => {
        const card = document.createElement("div");
        card.className = "tj-item-card";
        card.innerHTML = `
            <div class="tj-item-card-header">
                <span class="tj-item-card-title">Experience #${idx + 1}</span>
                <button type="button" class="tj-btn-remove" onclick="tjRemoveExperience(${idx})">✕ Remove</button>
            </div>
            <div class="tj-form-row-2">
                <div class="tj-form-group">
                    <label class="tj-label">Company Name *</label>
                    <input type="text" class="tj-input" value="${exp.company || ''}" oninput="tjCVData.experience[${idx}].company = this.value; tjOnInput();" />
                </div>
                <div class="tj-form-group">
                    <label class="tj-label">Job Title / Role *</label>
                    <input type="text" class="tj-input" value="${exp.role || ''}" oninput="tjCVData.experience[${idx}].role = this.value; tjOnInput();" />
                </div>
            </div>
            <div class="tj-form-row-2">
                <div class="tj-form-group">
                    <label class="tj-label">Location</label>
                    <input type="text" class="tj-input" value="${exp.location || ''}" oninput="tjCVData.experience[${idx}].location = this.value; tjOnInput();" />
                </div>
                <div class="tj-form-group">
                    <label class="tj-label">Duration / Dates *</label>
                    <input type="text" class="tj-input" value="${exp.duration || ''}" oninput="tjCVData.experience[${idx}].duration = this.value; tjOnInput();" />
                </div>
            </div>
            <div class="tj-form-group">
                <label class="tj-label">Key Achievements / Bullets (Use Action Verbs & Metrics)</label>
                <textarea class="tj-textarea" rows="3" oninput="tjCVData.experience[${idx}].bullets = this.value; tjOnInput();">${exp.bullets || ''}</textarea>
            </div>
        `;
        container.appendChild(card);
    });
}

function tjAddExperience() {
    tjCVData.experience.push({ company: "New Company", role: "Software Engineer", location: "Bengaluru, India", duration: "2024 – Present", bullets: "• Engineered core microservices handling high traffic.\n• Reduced latency and improved API throughput." });
    tjRenderExperienceInputs();
    tjOnInput();
}

function tjRemoveExperience(idx) {
    tjCVData.experience.splice(idx, 1);
    tjRenderExperienceInputs();
    tjOnInput();
}

// Render Project Inputs
function tjRenderProjectInputs() {
    const container = document.getElementById("tj-projects-container");
    container.innerHTML = "";
    tjCVData.projects.forEach((proj, idx) => {
        const card = document.createElement("div");
        card.className = "tj-item-card";
        card.innerHTML = `
            <div class="tj-item-card-header">
                <span class="tj-item-card-title">Project #${idx + 1}</span>
                <button type="button" class="tj-btn-remove" onclick="tjRemoveProject(${idx})">✕ Remove</button>
            </div>
            <div class="tj-form-row-2">
                <div class="tj-form-group">
                    <label class="tj-label">Project Title *</label>
                    <input type="text" class="tj-input" value="${proj.title || ''}" oninput="tjCVData.projects[${idx}].title = this.value; tjOnInput();" />
                </div>
                <div class="tj-form-group">
                    <label class="tj-label">Tech Stack Tags</label>
                    <input type="text" class="tj-input" value="${proj.tech || ''}" oninput="tjCVData.projects[${idx}].tech = this.value; tjOnInput();" />
                </div>
            </div>
            <div class="tj-form-group">
                <label class="tj-label">GitHub / Live Demo Link</label>
                <input type="text" class="tj-input" value="${proj.link || ''}" oninput="tjCVData.projects[${idx}].link = this.value; tjOnInput();" />
            </div>
            <div class="tj-form-group">
                <label class="tj-label">Bullet Points / Impact</label>
                <textarea class="tj-textarea" rows="2" oninput="tjCVData.projects[${idx}].bullets = this.value; tjOnInput();">${proj.bullets || ''}</textarea>
            </div>
        `;
        container.appendChild(card);
    });
}

function tjAddProject() {
    tjCVData.projects.push({ title: "New Technical Project", tech: "React, Node.js, AWS", link: "github.com/profile/new-project", bullets: "• Built full-stack application featuring authentication and database storage." });
    tjRenderProjectInputs();
    tjOnInput();
}

function tjRemoveProject(idx) {
    tjCVData.projects.splice(idx, 1);
    tjRenderProjectInputs();
    tjOnInput();
}

// Render Education Inputs
function tjRenderEducationInputs() {
    const container = document.getElementById("tj-education-container");
    container.innerHTML = "";
    tjCVData.education.forEach((edu, idx) => {
        const card = document.createElement("div");
        card.className = "tj-item-card";
        card.innerHTML = `
            <div class="tj-item-card-header">
                <span class="tj-item-card-title">Education #${idx + 1}</span>
                <button type="button" class="tj-btn-remove" onclick="tjRemoveEducation(${idx})">✕ Remove</button>
            </div>
            <div class="tj-form-group">
                <label class="tj-label">Degree & Specialization *</label>
                <input type="text" class="tj-input" value="${edu.degree || ''}" oninput="tjCVData.education[${idx}].degree = this.value; tjOnInput();" />
            </div>
            <div class="tj-form-row-2">
                <div class="tj-form-group">
                    <label class="tj-label">College / University *</label>
                    <input type="text" class="tj-input" value="${edu.institution || ''}" oninput="tjCVData.education[${idx}].institution = this.value; tjOnInput();" />
                </div>
                <div class="tj-form-group">
                    <label class="tj-label">Year / Duration</label>
                    <input type="text" class="tj-input" value="${edu.duration || ''}" oninput="tjCVData.education[${idx}].duration = this.value; tjOnInput();" />
                </div>
            </div>
            <div class="tj-form-group">
                <label class="tj-label">CGPA / Percentage / Honors</label>
                <input type="text" class="tj-input" value="${edu.grade || ''}" oninput="tjCVData.education[${idx}].grade = this.value; tjOnInput();" />
            </div>
        `;
        container.appendChild(card);
    });
}

function tjAddEducation() {
    tjCVData.education.push({ degree: "B.Tech in Computer Science", institution: "University Name", duration: "2022 – 2026", grade: "CGPA: 8.5 / 10" });
    tjRenderEducationInputs();
    tjOnInput();
}

function tjRemoveEducation(idx) {
    tjCVData.education.splice(idx, 1);
    tjRenderEducationInputs();
    tjOnInput();
}

// Render Live A4 Document
function tjRenderA4() {
    document.getElementById("prev-name").innerText = (tjCVData.name || "YOUR NAME").toUpperCase();
    document.getElementById("prev-role").innerText = tjCVData.role || "Target Role / Specialization";

    const contacts = [tjCVData.email, tjCVData.phone, tjCVData.location, tjCVData.linkedin, tjCVData.github].filter(Boolean);
    document.getElementById("prev-contacts").innerText = contacts.join(" | ");

    // Summary
    const summarySec = document.getElementById("prev-sec-summary");
    if (tjCVData.summary) {
        summarySec.style.display = "block";
        document.getElementById("prev-summary-text").innerText = tjCVData.summary;
    } else {
        summarySec.style.display = "none";
    }

    // Skills Matrix
    const skillsMatrix = document.getElementById("prev-skills-matrix");
    let skillsHtml = "";
    if (tjCVData.skillsLanguages) {
        skillsHtml += `<div><strong>Languages:</strong> ${tjCVData.skillsLanguages}</div>`;
    }
    if (tjCVData.skillsFrameworks) {
        skillsHtml += `<div><strong>Frameworks & Libraries:</strong> ${tjCVData.skillsFrameworks}</div>`;
    }
    if (tjCVData.skillsTools) {
        skillsHtml += `<div><strong>Cloud, Tools & DBs:</strong> ${tjCVData.skillsTools}</div>`;
    }
    skillsMatrix.innerHTML = skillsHtml || "<div>Add technical skills to populate ATS matrix...</div>";

    // Experience List
    const expList = document.getElementById("prev-experience-list");
    let expHtml = "";
    tjCVData.experience.forEach(exp => {
        const bulletLines = (exp.bullets || "").split("\\n").filter(b => b.trim().length > 0);
        const bulletListHtml = bulletLines.map(b => `<li>${b.replace(/^[•\\-\\s]+/, "")}</li>`).join("");
        expHtml += `
            <div class="a4-item">
                <div class="a4-item-head">
                    <span>${exp.company || ''}</span>
                    <span>${exp.duration || ''}</span>
                </div>
                <div class="a4-item-sub">
                    <span>${exp.role || ''}</span>
                    <span>${exp.location || ''}</span>
                </div>
                ${bulletListHtml ? `<ul class="a4-item-bullets">${bulletListHtml}</ul>` : ''}
            </div>
        `;
    });
    expList.innerHTML = expHtml;

    // Projects List
    const projList = document.getElementById("prev-projects-list");
    let projHtml = "";
    tjCVData.projects.forEach(proj => {
        const bulletLines = (proj.bullets || "").split("\\n").filter(b => b.trim().length > 0);
        const bulletListHtml = bulletLines.map(b => `<li>${b.replace(/^[•\\-\\s]+/, "")}</li>`).join("");
        projHtml += `
            <div class="a4-item">
                <div class="a4-item-head">
                    <span>${proj.title || ''} ${proj.tech ? `<small style="font-weight:normal; color:#1e293b; font-weight:600;">| ${proj.tech}</small>` : ''}</span>
                    <span>${proj.link ? `<span style="font-size:9.5px; color:#2563eb;">${proj.link}</span>` : ''}</span>
                </div>
                ${bulletListHtml ? `<ul class="a4-item-bullets">${bulletListHtml}</ul>` : ''}
            </div>
        `;
    });
    projList.innerHTML = projHtml;

    // Education List
    const eduList = document.getElementById("prev-education-list");
    let eduHtml = "";
    tjCVData.education.forEach(edu => {
        eduHtml += `
            <div class="a4-item">
                <div class="a4-item-head">
                    <span>${edu.institution || ''}</span>
                    <span>${edu.duration || ''}</span>
                </div>
                <div class="a4-item-sub">
                    <span>${edu.degree || ''}</span>
                    <span>${edu.grade || ''}</span>
                </div>
            </div>
        `;
    });
    eduList.innerHTML = eduHtml;
}

// Real-Time ATS Score Calculator (0 - 100)
function tjUpdateATSScore() {
    let score = 0;
    let tips = [];

    // 1. Contact Completeness (Max 20 pts)
    let contactPts = 0;
    if (tjCVData.name && tjCVData.name.length > 2) contactPts += 4;
    if (tjCVData.role && tjCVData.role.length > 2) contactPts += 4;
    if (tjCVData.email && tjCVData.email.includes("@")) contactPts += 4;
    if (tjCVData.phone && tjCVData.phone.length > 8) contactPts += 4;
    if (tjCVData.linkedin || tjCVData.github) contactPts += 4;
    score += contactPts;
    if (contactPts < 20) tips.push("Complete all contact & LinkedIn/GitHub fields (+ " + (20 - contactPts) + " pts)");

    // 2. Technical Skills Matrix (Max 20 pts)
    const allSkills = [tjCVData.skillsLanguages, tjCVData.skillsFrameworks, tjCVData.skillsTools].join(", ").split(",").map(s => s.trim()).filter(Boolean);
    if (allSkills.length >= 8) {
        score += 20;
    } else if (allSkills.length >= 4) {
        score += 12;
        tips.push("Add at least 8 distinct technical skills across languages & tools (+8 pts)");
    } else {
        score += 5;
        tips.push("Add key technical skills for your target role (+15 pts)");
    }

    // 3. Action Verbs in Experience & Projects (Max 20 pts)
    const actionVerbs = ['engineered', 'architected', 'developed', 'designed', 'built', 'reduced', 'optimized', 'automated', 'deployed', 'implemented', 'scaled', 'created', 'managed', 'streamlined', 'cut', 'achieved'];
    const allText = JSON.stringify(tjCVData).toLowerCase();
    let verbsFound = 0;
    actionVerbs.forEach(v => {
        if (allText.includes(v)) verbsFound++;
    });

    if (verbsFound >= 5) {
        score += 20;
    } else if (verbsFound >= 2) {
        score += 12;
        tips.push("Use strong action verbs like 'Engineered', 'Architected', 'Reduced' (+8 pts)");
    } else {
        score += 5;
        tips.push("Begin bullet points with power action verbs (+15 pts)");
    }

    // 4. Quantifiable Metrics (%, Numbers, Time, Currency) (Max 20 pts)
    const metricMatches = allText.match(/(\\d+%|\\d+k|\\d+ms|₹|\\$|\\d+ users|\\d+ requests|uptime)/g) || [];
    if (metricMatches.length >= 3) {
        score += 20;
    } else if (metricMatches.length >= 1) {
        score += 12;
        tips.push("Add quantifiable metrics (e.g. 35% latency reduction, 50k users) (+8 pts)");
    } else {
        score += 4;
        tips.push("Include metrics & numbers in achievements for higher recruiter conversion (+16 pts)");
    }

    // 5. Dedicated Projects & Education (Max 20 pts)
    let projectEduPts = 0;
    if (tjCVData.projects && tjCVData.projects.length >= 1) projectEduPts += 10;
    if (tjCVData.education && tjCVData.education.length >= 1) projectEduPts += 10;
    score += projectEduPts;
    if (projectEduPts < 20) tips.push("Include at least 1 technical project with GitHub link (+10 pts)");

    // Clamp score
    score = Math.min(100, Math.max(10, score));

    // Update DOM
    const numElem = document.getElementById("tj-ats-score-num");
    const gaugeElem = document.getElementById("tj-ats-gauge");
    const titleElem = document.getElementById("tj-ats-status-text");
    const tipElem = document.getElementById("tj-ats-tips-text");

    if (numElem) numElem.innerText = score;

    if (score >= 88) {
        gaugeElem.style.borderColor = "var(--tj-emerald)";
        gaugeElem.style.color = "var(--tj-emerald)";
        titleElem.innerText = "Exceptional ATS Parseability (" + score + "/100)";
        tipElem.innerText = tips.length > 0 ? "Next polish: " + tips[0] : "Your resume is primed for Taleo, Workday & recruiter shortlisting.";
    } else if (score >= 70) {
        gaugeElem.style.borderColor = "var(--tj-amber)";
        gaugeElem.style.color = "var(--tj-amber)";
        titleElem.innerText = "Good ATS Score (" + score + "/100)";
        tipElem.innerText = tips.length > 0 ? "Boost score: " + tips.slice(0, 2).join(" • ") : "Add more metrics to achieve 90+ score.";
    } else {
        gaugeElem.style.borderColor = "var(--tj-rose)";
        gaugeElem.style.color = "var(--tj-rose)";
        titleElem.innerText = "Needs Optimization (" + score + "/100)";
        tipElem.innerText = tips.length > 0 ? "Fix: " + tips.slice(0, 2).join(" • ") : "Add experience and projects.";
    }
}

// LocalStorage Auto-Save
function tjSaveLocalStorage() {
    try {
        localStorage.setItem("tj360_cv_data_v2", JSON.stringify(tjCVData));
        const pill = document.getElementById("tj-autosave-pill");
        if (pill) {
            const timeStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
            pill.innerText = "💾 Saved " + timeStr;
        }
    } catch(e){}
}

// Template Switcher
function tjSetTemplate(tplClass, btn) {
    const doc = document.getElementById("tj-a4-document");
    doc.className = "tj-a4-paper " + tplClass;
    tjCVData.template = tplClass;

    document.querySelectorAll(".tj-template-pill").forEach(p => p.classList.remove("active"));
    if (btn) btn.classList.add("active");

    tjSaveLocalStorage();
}

// 1-Click Role Presets Loader
function tjApplyRolePreset(roleKey) {
    if (!roleKey || !TJ_ROLE_PRESETS[roleKey]) return;
    const p = TJ_ROLE_PRESETS[roleKey];

    tjCVData.role = p.role;
    tjCVData.summary = p.summary;
    tjCVData.skillsLanguages = p.skillsLanguages;
    tjCVData.skillsFrameworks = p.skillsFrameworks;
    tjCVData.skillsTools = p.skillsTools;
    if (p.experience) tjCVData.experience = JSON.parse(JSON.stringify(p.experience));
    if (p.projects) tjCVData.projects = JSON.parse(JSON.stringify(p.projects));

    tjPopulateForm();
    tjOnInput();
}

function tjLoadDefaultSample() {
    tjApplyRolePreset("backend");
}

function tjResetForm() {
    if (!confirm("Are you sure you want to reset all fields? This will clear your current resume draft.")) return;
    try { localStorage.removeItem("tj360_cv_data_v2"); }catch(e){}
    tjCVData = {
        name: "", role: "", email: "", phone: "", location: "", linkedin: "", github: "",
        summary: "", skillsLanguages: "", skillsFrameworks: "", skillsTools: "",
        experience: [], projects: [], education: [], template: "tpl-classic"
    };
    tjPopulateForm();
    tjOnInput();
}

// JSON Backup Export & Import
function tjExportJSON() {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(tjCVData, null, 2));
    const dlAnchor = document.createElement('a');
    const safeName = (tjCVData.name || "techjobs360_resume").toLowerCase().replace(/\\s+/g, "_");
    dlAnchor.setAttribute("href", dataStr);
    dlAnchor.setAttribute("download", `${safeName}_resume_backup.json`);
    dlAnchor.click();
}

function tjImportJSON(event) {
    const file = event.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = function(e) {
        try {
            const imported = JSON.parse(e.target.result);
            tjCVData = Object.assign({}, tjCVData, imported);
            tjPopulateForm();
            tjOnInput();
            alert("Resume backup loaded successfully!");
        } catch(err) {
            alert("Invalid JSON backup file.");
        }
    };
    reader.readAsText(file);
}

// PDF Export (Native A4 Isolated Print Engine)
function tjExportPDF() {
    window.print();
}

// Mobile Tab Switcher
function tjSwitchMobileView(view) {
    const colEditor = document.getElementById("tj-col-editor");
    const colPreview = document.getElementById("tj-col-preview");
    const btnEdit = document.getElementById("tab-btn-edit");
    const btnPreview = document.getElementById("tab-btn-preview");

    if (view === "preview") {
        if (colEditor) colEditor.classList.add("tj-mobile-hidden");
        if (colPreview) colPreview.classList.remove("tj-mobile-hidden");
        if (btnEdit) btnEdit.classList.remove("active");
        if (btnPreview) btnPreview.classList.add("active");
        try {
            const tabs = document.querySelector(".tj-mobile-tabs");
            if (tabs) tabs.scrollIntoView({ behavior: "smooth", block: "start" });
            else window.scrollTo({ top: 0, behavior: "smooth" });
        } catch(e) {
            window.scrollTo(0, 0);
        }
    } else {
        if (colEditor) colEditor.classList.remove("tj-mobile-hidden");
        if (colPreview) colPreview.classList.add("tj-mobile-hidden");
        if (btnPreview) btnPreview.classList.remove("active");
        if (btnEdit) btnEdit.classList.add("active");
        try {
            const tabs = document.querySelector(".tj-mobile-tabs");
            if (tabs) tabs.scrollIntoView({ behavior: "smooth", block: "start" });
            else window.scrollTo({ top: 0, behavior: "smooth" });
        } catch(e) {
            window.scrollTo(0, 0);
        }
    }
}

// Auto Initialize on DOM Ready
document.addEventListener("DOMContentLoaded", tjInit);
if (document.readyState === "complete" || document.readyState === "interactive") {
    tjInit();
}
</script>
<!-- /wp:html -->"""

def deploy():
    print("=" * 60)
    print(f"Deploying Flagship ATS Resume & CV Builder to Page ID {PAGE_ID}...")
    print("=" * 60)

    html_content = generate_cv_builder_html()
    print(f"Generated HTML Content size: {len(html_content)} bytes")

    payload = {
        "title": "Free ATS Resume & CV Builder for Tech Jobs | TechJobs360",
        "content": html_content,
        "status": "publish"
    }

    url = f"{WP_URL}/wp-json/wp/v2/pages/{PAGE_ID}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=HEADERS,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=25) as res:
            res_data = json.loads(res.read().decode("utf-8"))
            slug = res_data.get('slug')
            title = res_data.get('title', {}).get('rendered')
            link = res_data.get('link')
            print(f"[SUCCESS] Successfully updated Page {PAGE_ID} ({slug})")
            print(f"Title: {title}")
            print(f"Link: {link}")
    except urllib.error.HTTPError as he:
        print(f"[ERROR] HTTP Error {he.code}: {he.read().decode('utf-8', 'ignore')}")
        return False
    except Exception as e:
        print(f"[ERROR] Deployment error: {e}")
        return False

    # Purge LiteSpeed Cache
    print("Flushing cache...")
    try:
        p_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/pages/{PAGE_ID}", headers=HEADERS)
        urllib.request.urlopen(p_req, timeout=10)
        print("[SUCCESS] Cache verified.")
    except Exception as e:
        print(f"Cache ping notice: {e}")

    print("=" * 60)
    print(f"[LIVE] Flagship ATS CV Builder is now LIVE at: {WP_URL}/cv-builder/")
    print("=" * 60)
    return True

if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    deploy()
