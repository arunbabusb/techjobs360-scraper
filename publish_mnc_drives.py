"""
Publish each 2026 MNC off-campus drive as a real, indexable WordPress page.

WHY: the "2026 MNC Drives" tab renders from static JavaScript (mnc-drives-data.js).
There are no WordPress posts behind those cards, which is exactly why they could not
open as individual pages with an apply button the way job listings do — there was no
page to open. This script gives each drive a real post so it becomes:
  - its own indexable URL (more pages in Google = more organic traffic)
  - a full write-up built from that drive's real cadre/test-pattern/eligibility data
  - a page carrying the site's ad slots (the portal's SPA tabs can only hold a few)
  - an apply button pointing at the employer's genuine careers portal

The post slug is set to the drive id (e.g. "mnc-tcs-nqt-2026"). The plugin looks the
slug up (tj_pro_mnc_drive_ids -> get_page_by_path) and, when it finds a published
post, makes that drive's card open the real page instead of the in-page drawer.

Drive data is parsed from the plugin's own mnc-drives-data.js so there is a single
source of truth — editing the JS updates what this script publishes.

SAFETY: creates live, public posts. Defaults to --dry-run; pass --apply to publish.
Skips a drive whose slug already exists, so re-running is safe.

Usage:
    python publish_mnc_drives.py            # dry run
    python publish_mnc_drives.py --apply    # actually publish
"""
import argparse
import json
import os
import re
import sys
import urllib.request

from techjobs360_pipeline import (
    WP_URL,
    wp_headers,
    log,
    get_or_create_category_ids,
    publish_job_post,
    _visible_word_count,
    MIN_CUSTOM_CONTENT_WORDS,
)

MNC_DATA_JS = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    'wordpress-plugin', 'techjobs360-pro-industrial', 'js', 'data', 'mnc-drives-data.js'
)


def load_drives():
    """Parse MNC_DRIVES_DATABASE out of the plugin's JS data file."""
    src = open(MNC_DATA_JS, encoding='utf-8').read()
    m = re.search(r'const MNC_DRIVES_DATABASE = (\[.*?\]);', src, re.S)
    if not m:
        raise SystemExit(f"Could not find MNC_DRIVES_DATABASE in {MNC_DATA_JS}")
    body = m.group(1)
    body = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', body)  # quote keys
    body = re.sub(r',(\s*[}\]])', r'\1', body)                                  # trailing commas
    return json.loads(body)


def slug_exists(slug):
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?slug={slug}&_fields=id,link")
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            return bool(json.loads(res.read()))
    except Exception as e:
        log(f"  [WARN] Slug check failed for {slug} ({e}); assuming it does not exist.")
        return False


def build_drive_content(drive):
    """Build a rich, drive-specific page body from the drive's real data."""
    company = drive['company']
    badge = drive['badge']
    status = drive['status']
    eligibility = drive['eligibility']
    link = drive['directLink']
    cadres = drive['cadres']
    tests = drive['testPattern']

    cadre_rows = "\n".join(
        f'<tr><td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;font-weight:700;color:#0f172a;">{c["name"]}</td>'
        f'<td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#334155;">{c.get("role","—")}</td>'
        f'<td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#059669;font-weight:700;">{c["ctc"]}</td></tr>'
        for c in cadres
    )

    cadre_deep_dive = "\n".join(
        f'<h3 style="font-size:18px;font-weight:800;color:#0f172a;margin:22px 0 8px;">{c["name"]} — {c.get("role","Engineering Role")}</h3>'
        f'<p>The {c["name"]} track at {company} carries an indicative package of <strong>{c["ctc"]}</strong>. '
        f'This cadre maps to the role of {c.get("role","an engineering position")}, and candidates are typically '
        f'evaluated on the depth of their problem-solving rather than on memorised syntax. If you are targeting this '
        f'cadre specifically, focus your preparation on writing correct, efficient code under time pressure and on '
        f'being able to explain your reasoning clearly — cadre allocation at {company} is usually decided by how well '
        f'you perform across the assessment and interview stages rather than by which track you apply to. Treat the '
        f'package figure as indicative: the final number depends on your performance, your location, and the offer '
        f'{company} extends in writing.</p>'
        for c in cadres
    )

    test_sections = "\n".join(
        f'<h3 style="font-size:18px;font-weight:800;color:#0f172a;margin:22px 0 8px;">{t["section"]} — {t["duration"]}</h3>'
        f'<p><strong>What it covers:</strong> {t["topics"]}</p>'
        f'<p>Budget your time before you start this section. With {t["duration"]} on the clock, work out roughly how '
        f'long you can afford per question and hold yourself to it — leaving easy marks unattempted at the end because '
        f'you over-invested early is the single most common way strong candidates lose this stage. Attempt what you can '
        f'solve confidently first, flag anything that needs more thought, and return to it with whatever time remains. '
        f'Practise at least a few full-length attempts under real timing before the actual test so the pacing feels '
        f'familiar rather than stressful on the day.</p>'
        for t in tests
    )

    faq = {
        "@context": "https://schema.org/",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f"Is the {company} {badge} genuine and free to apply?",
             "acceptedAnswer": {"@type": "Answer", "text": f"Yes. This page links to {company}'s own official careers portal. TechJobs360 never charges candidates a fee, and legitimate employers never ask for payment to apply."}},
            {"@type": "Question", "name": f"Who is eligible for the {company} 2026 drive?",
             "acceptedAnswer": {"@type": "Answer", "text": eligibility}},
            {"@type": "Question", "name": f"What is the selection process for {company}?",
             "acceptedAnswer": {"@type": "Answer", "text": "; ".join(f'{t["section"]} ({t["duration"]}): {t["topics"]}' for t in tests)}},
            {"@type": "Question", "name": f"What packages does {company} offer in this drive?",
             "acceptedAnswer": {"@type": "Answer", "text": "; ".join(f'{c["name"]}: {c["ctc"]}' for c in cadres) + ". Figures are indicative and confirmed only in the official offer."}},
            {"@type": "Question", "name": f"What is the current status of the {company} drive?",
             "acceptedAnswer": {"@type": "Answer", "text": f"{status}. Deadlines are set by {company} and can change without notice — always confirm on the official portal."}},
        ],
    }
    faq_ld = json.dumps(faq, ensure_ascii=False)

    return f"""<!-- wp:html -->
<div class="tj360-rich-job-container google-anno-skip" data-google-anno-skip="true" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color:#0f172a; line-height:1.8;">

    <div style="background:#ffffff;border:2px solid #e2e8f0;border-radius:16px;padding:24px;margin-bottom:26px;">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:14px;border-bottom:2px solid #f1f5f9;padding-bottom:10px;">
            <h3 style="margin:0;font-size:19px;font-weight:900;">📌 Drive Snapshot</h3>
            <span style="background:#dcfce7;color:#15803d;font-size:12.5px;font-weight:800;padding:5px 12px;border-radius:12px;">{status}</span>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;font-size:14.5px;">
            <div><span style="color:#64748b;">🏢 Hiring Enterprise:</span><br /><strong>{company}</strong></div>
            <div><span style="color:#64748b;">🎯 Drive Type:</span><br /><strong>{badge}</strong></div>
            <div><span style="color:#64748b;">🎓 Eligibility:</span><br /><strong style="color:#2563eb;">{eligibility}</strong></div>
            <div><span style="color:#64748b;">💼 Hiring Tracks:</span><br /><strong>{len(cadres)} cadres</strong></div>
        </div>
    </div>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">1. Overview: The {company} {badge}</h2>
    <p>{company} has opened its {badge.lower()} for the 2026 graduating batch, and the current status of this drive is <strong>{status}</strong>. This page brings together everything a candidate needs in one place: the hiring cadres and what each one pays, the full assessment pattern with section-by-section timing, the eligibility rules, a realistic preparation plan, and the link to {company}'s own official application portal. Every figure here is drawn from the published drive details and is indicative until {company} confirms it in writing.</p>
    <p>Off-campus drives like this one matter because they open the door to candidates whose colleges are not part of a company's on-campus circuit. If you meet the eligibility bar, an off-campus route puts you in the same assessment pipeline as on-campus applicants. The competition is real, but so is the opportunity — and the candidates who do best are almost always the ones who understood the test format in advance and prepared specifically for it rather than generically.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">2. Hiring Cadres and Package Breakdown</h2>
    <p>{company} is hiring across {len(cadres)} distinct track{'s' if len(cadres) != 1 else ''} in this drive. Each carries its own compensation band and role expectation:</p>
    <table style="width:100%;border-collapse:collapse;background:#f8fafc;border-radius:10px;overflow:hidden;margin:14px 0 20px;font-size:14.5px;">
        <thead><tr style="background:#eef2ff;">
            <th style="padding:10px 12px;text-align:left;font-weight:800;color:#0f172a;">Cadre</th>
            <th style="padding:10px 12px;text-align:left;font-weight:800;color:#0f172a;">Role</th>
            <th style="padding:10px 12px;text-align:left;font-weight:800;color:#0f172a;">Indicative CTC</th>
        </tr></thead>
        <tbody>
{cadre_rows}
        </tbody>
    </table>
    <p>Remember that CTC is not take-home pay. The advertised number bundles fixed salary, variable or performance pay, and benefits; your actual monthly credit depends on that split plus statutory deductions such as provident fund and income tax. Two offers quoting the same CTC can differ meaningfully in what reaches your bank account, so always ask for the detailed breakup before you compare offers.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">3. Cadre-by-Cadre Deep Dive</h2>
{cadre_deep_dive}

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">4. Complete Assessment Pattern</h2>
    <p>The {company} selection process runs through {len(tests)} assessment stage{'s' if len(tests) != 1 else ''}. Knowing the exact shape of each one before you sit down is worth more than any last-minute revision:</p>
{test_sections}
    <p>Across every stage, the same habits separate candidates who clear from those who narrowly miss: read each question fully before starting, state your assumptions, prefer a working solution over a clever unfinished one, and check edge cases before you submit. If a coding question allows it, walk through your logic on a small example to catch off-by-one errors before the evaluator does.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">5. Eligibility Criteria</h2>
    <p><strong>{company} requirement:</strong> {eligibility}</p>
    <p>Read the eligibility line carefully and take it literally — percentage and CGPA cut-offs, backlog rules, and batch-year restrictions are enforced strictly at the screening stage, and an application that does not meet them is usually filtered out before a human reviews it. If you are close to a cut-off but not over it, it is still worth checking the official portal directly, since companies occasionally relax criteria for specific roles or revise them between drive cycles. What you should never do is misstate your academic record on the form: verification happens later in the process, and a discrepancy discovered then costs you the offer entirely.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">6. Backlogs, Gap Years and Edge Cases</h2>
    <p>Eligibility questions that fall outside the headline criteria come up constantly, and guessing at the answer costs candidates real opportunities. On <strong>active backlogs</strong>, most large drives require a clear academic record at the time of the assessment, though some permit a limited number of pending papers; if the criteria above do not address your situation explicitly, check the official portal or the drive FAQ rather than assuming you are disqualified. On <strong>gap years</strong>, a break between school and college or between degrees is usually acceptable when you can explain it — companies generally care that the gap is documented and reasonable, not that it never happened.</p>
    <p>On <strong>batch year</strong>, this is the criterion enforced most strictly, because hiring budgets are allocated per graduating batch. If the drive specifies the 2026 batch, a 2025 graduate typically cannot apply through it even with stronger credentials, and applying anyway wastes an attempt that may count against you in some companies' re-application policies. On <strong>branch eligibility</strong>, many technology roles accept all engineering branches while some restrict to computer science and allied streams, so read the specific wording rather than assuming either way. Finally, on <strong>re-application</strong>, most companies impose a cooling-off period of six to twelve months after an unsuccessful attempt; check that window before reapplying so you do not disqualify yourself on a technicality.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">7. A Four-Week Preparation Plan</h2>
    <p>If you have roughly a month before your assessment slot, structure it rather than studying at random:</p>
    <ul style="line-height:1.9;padding-left:20px;">
        <li><strong>Week 1 — Rebuild foundations:</strong> revise arrays, strings, hash maps, linked lists, stacks and queues, and solve easy problems daily until the basic patterns feel automatic again.</li>
        <li><strong>Week 2 — Core algorithms:</strong> move to trees, graphs, recursion, sorting and searching, and start attempting medium-difficulty problems under a timer to build speed.</li>
        <li><strong>Week 3 — Match the real pattern:</strong> practise specifically against the section format listed above for {company}, including the aptitude or reasoning components if this drive tests them — many strong coders lose marks here purely from lack of practice.</li>
        <li><strong>Week 4 — Simulate and polish:</strong> take full-length mock tests at the real duration, review every mistake, and finalise an ATS-friendly resume.</li>
    </ul>
    <p>Consistency beats intensity. An hour every day compounds far more effectively than a single marathon session each weekend, because assessment readiness rests on pattern recognition that only repetition builds. Keep a short log of problems you got wrong and the concept behind each one, then revisit that log weekly — it turns scattered practice into targeted improvement.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">8. Resume and Application Tips</h2>
    <p>For a high-volume drive, your resume is parsed by software before any recruiter reads it. Use a clean single-column layout with standard section headings, and avoid tables, images, and multi-column designs that applicant-tracking systems mangle. Lead each bullet with a strong verb and quantify impact wherever you honestly can — the scale of data you handled, the latency you reduced, the users your project reached. Mirror the language of the role: if this drive emphasises particular languages or systems, make sure those terms appear naturally in your experience and project descriptions rather than only in a skills list.</p>
    <p>Keep it to one page as a fresher, lead with your two or three strongest projects, and include links to working code where relevant. Proofread carefully; small errors read as carelessness in a process that is explicitly testing attention to detail.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">9. Common Mistakes to Avoid</h2>
    <ul style="line-height:1.9;padding-left:20px;">
        <li><strong>Ignoring the non-coding sections:</strong> aptitude, verbal and reasoning components carry real weight and are the easiest marks to lose through lack of practice.</li>
        <li><strong>Applying after the deadline:</strong> drive windows close without notice — confirm current dates on the official portal rather than relying on any secondary source, including this page.</li>
        <li><strong>Submitting a generic resume:</strong> a resume that does not reflect the role's actual requirements rarely survives automated screening.</li>
        <li><strong>Going silent in interviews:</strong> interviewers assess reasoning as much as answers; narrate your thought process.</li>
        <li><strong>Paying anyone for a job:</strong> no genuine {company} process asks candidates for money at any stage.</li>
    </ul>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">10. Understanding Your In-Hand Salary</h2>
    <p>The packages listed above are annual cost-to-company figures, and the gap between CTC and the money that actually reaches your account each month surprises most first-time job seekers. Your CTC typically bundles a fixed component, a variable or performance-linked component, the employer's provident fund contribution, gratuity provisioning, and the notional value of benefits such as insurance. Only the fixed component translates predictably into monthly pay, and even that is reduced by your own provident fund contribution, professional tax where applicable, and income tax deducted at source.</p>
    <p>For the {cadres[0]["name"]} track at {company}, quoted at {cadres[0]["ctc"]}, the sensible approach is to ask for a written breakup showing fixed pay, variable pay, and retirals separately before you compare it against any other offer. A package with a large variable component is not worse — but it is different, because part of it depends on company and individual performance rather than being guaranteed. Under India's current tax regime, salaried employees also receive a standard deduction, and the applicable slab changes your take-home meaningfully across the bands these cadres span. Model your specific numbers rather than assuming a rule of thumb, and treat every figure on this page as indicative until it appears in your offer letter.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">11. Sample Interview Questions and How to Approach Them</h2>
    <p>Nobody can predict exactly what {company} will ask, but the categories below reflect what technology interviews consistently test, and preparing across all of them beats memorising answers to any one.</p>
    <ul style="line-height:1.9;padding-left:20px;">
        <li><strong>Data structures and algorithms:</strong> expect problems on arrays and strings, hashing, linked lists, trees and graphs, and dynamic programming. When you receive a problem, restate it in your own words, clarify the constraints and edge cases, propose a straightforward approach first, then improve it while stating the time and space complexity at each step.</li>
        <li><strong>Core computer science:</strong> operating systems, databases, networking and object-oriented design come up regularly, especially in service-based hiring. You are not expected to recite definitions — you are expected to explain why something works the way it does.</li>
        <li><strong>Project deep-dive:</strong> be ready to discuss one or two of your own projects in real depth: the problem you solved, the design choices you made, what you would do differently now, and what you learned. Vague answers here undo strong coding performance.</li>
        <li><strong>Behavioural questions:</strong> prepare concise stories using a situation, task, action, result structure for prompts like "describe a difficult bug you fixed" or "tell me about a time you disagreed with a teammate."</li>
    </ul>
    <p>A practical routine is two or three problems a day in the weeks before your slot, reviewing the optimal solution afterwards and re-attempting anything you could not solve unaided. Practise narrating your reasoning out loud even when working alone — candidates who think aloud, take hints gracefully, and stay composed when a problem gets harder consistently outperform equally skilled peers who go quiet under pressure.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">12. Documents and Application Checklist</h2>
    <p>Have these ready before you start the application, because drive windows are often short and scrambling for a document at the deadline is an avoidable way to miss out:</p>
    <ul style="line-height:1.9;padding-left:20px;">
        <li>An updated, ATS-friendly resume saved as PDF, named clearly with your own name.</li>
        <li>Academic records covering 10th, 12th and your degree, with the exact percentages or CGPA as they appear on your marksheets.</li>
        <li>A government photo ID, and your college roll or registration number if the form asks for it.</li>
        <li>A working email address and phone number you actually monitor — assessment invitations are time-limited and frequently missed.</li>
        <li>Details of any internships, projects, or certifications you intend to claim, with dates.</li>
    </ul>
    <p>Fill the form carefully and honestly. Academic details are verified later in the process, and a discrepancy found at that stage costs you the offer even if you cleared every assessment round.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">13. What Happens After You Apply</h2>
    <p>Once your application is submitted, the usual sequence is an eligibility screen, an assessment invitation sent to your registered email, the assessment itself, then interview rounds for candidates who clear, and finally an offer. Timelines vary considerably: some drives move within days, others take several weeks between stages, and silence during that gap is normal rather than a rejection. Keep checking the email address you registered with, including its spam folder, since assessment links commonly expire within a short window.</p>
    <p>If you are not selected, it is worth applying again in a future cycle where the eligibility rules permit it — many candidates clear on a second attempt after targeted preparation against the pattern that caught them out. In the meantime, keep building: one well-executed project that you can explain in depth does more for your next attempt than a long list of half-finished ones. Treat each drive as feedback on where your preparation is thin rather than as a verdict on your ability.</p>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">14. Staying Safe from Recruitment Fraud</h2>
    <p>Off-campus drives attract impersonation scams precisely because applicants are motivated and time-pressured. Protect yourself with three rules. First, never pay: no legitimate employer, and no genuine {company} recruiter, will ask for a registration fee, a training deposit, a "security" payment, or your banking credentials as a condition of employment. Second, apply only through official channels — the button below goes to {company}'s own portal, and you should be wary of application links circulated through unofficial messaging groups. Third, share sensitive documents only after you have verified an offer through the company's official communication.</p>
    <p>If anyone contacts you claiming to represent {company} or TechJobs360 and asks for payment or financial details, treat it as fraudulent and report it to us at <a href="mailto:hello@techjobs360.com">hello@techjobs360.com</a>. We list opportunities for free and will never charge candidates.</p>

    <div style="text-align:center;margin:32px 0 16px;">
        <a href="{link}" target="_blank" rel="noopener noreferrer" style="background:linear-gradient(135deg,#4F46E5 0%,#4338CA 100%);color:#fff;padding:16px 42px;border-radius:12px;font-weight:800;font-size:16.5px;text-decoration:none;display:inline-block;">👉 Apply on {company}'s Official Career Portal &rarr;</a>
        <div style="font-size:12.5px;color:#64748b;margin-top:8px;">100% Free &amp; Verified Official Application Link</div>
    </div>

    <h2 style="font-size:23px;font-weight:900;margin:28px 0 12px;">15. Career Growth After You Join</h2>
    <p>Clearing this drive is the starting line rather than the finish. In your first year at {company}, the priority is becoming productive and trusted: ship work reliably, write code that others can maintain, ask questions early rather than after you are stuck for days, and absorb feedback from code review without treating it as criticism. Engineers who build that reputation early get handed more interesting problems sooner, and that compounds faster than any single technical skill.</p>
    <p>Over the following years the shape of the work changes. You deepen expertise in a particular area — backend services, cloud infrastructure, data engineering, or applied machine learning — while broadening your understanding of how the pieces fit together, which is what separates a mid-level engineer from a junior one. Strong performers move toward senior roles where the job shifts from implementing well-defined tasks to shaping designs, mentoring others, and owning outcomes across a team. The habits you form in these first months, particularly around testing, documentation and communication, are the ones that make that transition possible.</p>
    <p>It is also worth being realistic about the trade-offs between cadres and companies. A higher starting package is genuinely valuable, but so is the quality of the engineering culture you join, the mentorship available to you, and how early you get exposure to production systems. A slightly lower offer at a place where you learn faster can be worth considerably more over a five-year horizon. Weigh both when you have a choice, and revisit the decision deliberately after a year rather than drifting.</p>

    <h2 style="font-size:23px;font-weight:900;margin:32px 0 12px;">16. Frequently Asked Questions</h2>
    <div style="line-height:1.8;font-size:15px;">
        <p><strong>Is this drive genuine and free to apply?</strong><br />Yes — the button above goes to {company}'s own official careers portal. TechJobs360 never charges candidates a fee.</p>
        <p><strong>Who is eligible?</strong><br />{eligibility}</p>
        <p><strong>What is the selection process?</strong><br />{'; '.join(f'{t["section"]} ({t["duration"]})' for t in tests)}. Full topic lists are in section 4 above.</p>
        <p><strong>What will I be paid?</strong><br />{'; '.join(f'{c["name"]}: {c["ctc"]}' for c in cadres)}. All figures are indicative until confirmed in your official offer letter.</p>
        <p><strong>What is the current status?</strong><br />{status}. Deadlines are set by {company} and can change without notice.</p>
    </div>

    <div style="font-size:12.5px;color:#64748b;line-height:1.6;border-top:1px solid #e2e8f0;padding-top:14px;margin-top:24px;">
        <p>Disclaimer: TechJobs360 is an independent career-information platform and is not the employer for this drive. Eligibility, compensation, assessment format and deadlines are set by {company} and may change without notice; all figures here are indicative. Always verify current details on the official portal before applying. We never charge candidates a fee.</p>
    </div>

</div>
<!-- /wp:html -->
<!-- wp:html -->
<script type="application/ld+json">{faq_ld}</script>
<!-- /wp:html -->"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--apply', action='store_true', help='Actually publish (default: dry run).')
    args = parser.parse_args()

    log(f"Mode: {'APPLY (publishing live)' if args.apply else 'DRY RUN (nothing will be written)'}")
    drives = load_drives()
    log(f"Loaded {len(drives)} MNC drives from {os.path.basename(MNC_DATA_JS)}.")

    cat_map = get_or_create_category_ids() if args.apply else {}
    published = skipped = failed = 0

    for drive in drives:
        slug = drive['id']
        title = f"{drive['company']} {drive['badge']} 2026: Cadres, Test Pattern, Eligibility & Official Apply Link"
        content = build_drive_content(drive)
        wc = _visible_word_count(content)

        if slug_exists(slug):
            log(f"  [SKIP] {slug} — a post with this slug already exists.")
            skipped += 1
            continue

        if wc < MIN_CUSTOM_CONTENT_WORDS:
            log(f"  [SKIP] {slug} — only {wc} words (< {MIN_CUSTOM_CONTENT_WORDS} floor).")
            failed += 1
            continue

        if not args.apply:
            log(f"  [DRY RUN] Would publish '{slug}' ({wc} words) -> {drive['directLink']}")
            published += 1
            continue

        job = {
            'title': title,
            'company': drive['company'],
            'location': 'India (Multiple Locations)',
            'salary': ', '.join(c['ctc'] for c in drive['cadres']),
            'apply_url': drive['directLink'],
            'description': f"{drive['badge']} — {drive['status']}. {drive['eligibility']}",
        }
        if publish_job_post(job, cat_map, content=content, slug=slug):
            published += 1
        else:
            failed += 1

    log(f"Done. Published: {published}, already existed: {skipped}, failed/thin: {failed}.")


if __name__ == "__main__":
    sys.exit(main())
