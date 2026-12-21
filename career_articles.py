#!/usr/bin/env python3
"""One career article a day for TechJobs360, written with Gemini.

Arun, 22 Nov 2026: "the articles i want is about careers, job etc, just like
how avoltium has articles ... not job articles, because you already have jobs
in techjobs360.com". Jobs now go to /jobs/ only (techjobs360_pipeline.py);
this fills the blog with guides a job seeker comes back for: pay and offers,
interviews, skills roadmaps, CVs and job search, switching careers, AI
careers, life at work. Written for tech job seekers worldwide, in plain English.

Each run: picks the next topic in rotation (one cluster after another, never
a topic already published), drafts it, checks it (length, structure, no
invented figures), finds a free licensed photo (Pexels/Pixabay, credited) or
draws a light title card, and publishes it under Career Guide.

Once a day: a run on a day that already has a career article does nothing,
unless --force. --dry-run writes career_preview.html and publishes nothing.

Env: TECHJOBS_WP_URL, TECHJOBS_WP_USERNAME, TECHJOBS_WP_APP_PASSWORD,
GEMINI_API_KEY, optional PEXELS_API_KEY / PIXABAY_API_KEY.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import io
import json
import os
import re
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request

WP_URL = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").strip().rstrip("/")
USER = os.getenv("TECHJOBS_WP_USERNAME", "")
PASS = os.getenv("TECHJOBS_WP_APP_PASSWORD", "")
GEMINI = "".join(os.getenv("GEMINI_API_KEY", "").split())   # stray spaces or line breaks from pasting
CAREER_GUIDE = 245
UA = "Mozilla/5.0 (compatible; TechJobs360-career-articles/1.0)"
MODELS = ["gemini-flash-latest", "gemini-pro-latest", "gemini-3.6-flash", "gemini-flash-lite-latest"]

# cluster -> (category name, slug, [(title, search phrase, photo query)])
TOPICS = {
    "pay": ("Salary & Offers", "salary-offers", [
        ("How to Negotiate a Tech Job Offer Without Losing It", "negotiate tech job offer", "job offer handshake"),
        ("CTC vs In-Hand Salary: Reading a Tech Offer Letter Line by Line", "ctc vs in hand salary", "offer letter document"),
        ("Variable Pay, ESOPs and RSUs Explained for Tech Employees", "esop rsu explained", "stock options paperwork"),
        ("How to Ask for a Raise at Your Appraisal: A Practical Script", "how to ask for a raise appraisal", "performance review meeting"),
        ("Notice Periods and Buyouts: How They Work and When to Ask", "notice period buyout", "office resignation letter"),
        ("Switching Jobs for a Hike: When It Pays and When It Doesn't", "job switch salary hike", "career decision laptop"),
    ]),
    "interview": ("Interview Prep", "interview-prep", [
        ("How to Prepare for a Software Engineering Interview in 6 Weeks", "software engineer interview preparation", "coding interview whiteboard"),
        ("System Design Interviews: A Beginner's Framework That Works", "system design interview framework", "architecture diagram whiteboard"),
        ("Behavioural Interviews: Answering With the STAR Method", "star method interview answers", "job interview conversation"),
        ("Data Structures and Algorithms: What Interviewers Really Test", "dsa interview preparation", "programmer laptop code"),
        ("How to Answer 'Tell Me About Yourself' in a Tech Interview", "tell me about yourself answer", "candidate interview smiling"),
        ("Questions to Ask the Interviewer (and Ones to Avoid)", "questions to ask interviewer", "interview panel meeting"),
    ]),
    "skills": ("Skills & Roadmaps", "skills-roadmaps", [
        ("Backend Developer Roadmap: Skills to Learn, in Order", "backend developer roadmap", "developer server code"),
        ("Cloud Engineer Roadmap: From Basics to AWS or Azure Certification", "cloud engineer roadmap", "cloud computing data center"),
        ("DevOps Engineer Roadmap for Beginners", "devops roadmap beginners", "devops engineer monitors"),
        ("Data Analyst to Data Scientist: The Skills Gap and How to Close It", "data analyst to data scientist", "data analytics dashboard"),
        ("Which Programming Language Should You Learn First for a Job?", "best programming language for jobs", "programming books laptop"),
        ("Tech Certifications That Help Your Job Search (and Ones That Don't)", "best tech certifications jobs", "online course certificate"),
    ]),
    "search": ("Job Search & CV", "job-search-cv", [
        ("How to Write a Tech CV That Passes ATS Screening", "ats friendly resume tech", "resume writing desk"),
        ("LinkedIn Profile Tips That Get Recruiters to Message You", "linkedin profile tips recruiters", "professional networking laptop"),
        ("How to Find Hidden Tech Jobs Before They Are Advertised", "hidden job market tech", "networking event conversation"),
        ("Referrals: How to Ask for One Without Being Awkward", "how to ask for referral", "colleagues coffee chat"),
        ("Cover Letters for Tech Jobs: When They Matter and How to Write One", "cover letter tech jobs", "writing letter laptop"),
        ("Spotting Fake Job Offers and Recruitment Scams", "fake job offer scam", "online scam warning laptop"),
    ]),
    "switch": ("Career Switch & Freshers", "career-switch-freshers", [
        ("Moving From Service Companies to Product Companies", "service to product company switch", "modern office team"),
        ("Getting Your First Tech Job as a Fresher Without Campus Placement", "fresher job without campus placement", "graduate job search"),
        ("Switching From Non-IT to IT: A Realistic Plan", "non it to it career switch", "career change learning"),
        ("Career Gap? How to Explain It and Get Back Into Tech", "career gap explanation", "returning to work laptop"),
        ("Moving From Testing to Development: A Step-by-Step Path", "qa to developer career", "software testing screen"),
        ("Internships That Turn Into Offers: What Interns Do Differently", "internship to full time offer", "intern office mentor"),
    ]),
    "ai": ("AI Careers", "ai-careers", [
        ("How to Start a Career in AI and Machine Learning", "career in ai machine learning", "artificial intelligence technology"),
        ("Prompt Engineering as a Skill: Who Needs It and How to Learn It", "prompt engineering skill", "person using ai chatbot"),
        ("Will AI Replace Software Developers? What Actually Changes", "will ai replace developers", "developer with ai assistant"),
        ("Machine Learning Engineer vs Data Scientist: Which Role Fits You", "ml engineer vs data scientist", "data science team"),
        ("Using AI Tools to Prepare for Interviews, Without Cheating Yourself", "ai tools interview preparation", "laptop ai study"),
        ("AI Training and Evaluation Work: Remote Jobs for Experts Explained", "ai training jobs remote", "remote work home office"),
    ]),
    "work": ("Life at Work", "life-at-work", [
        ("Your First 90 Days in a New Tech Job", "first 90 days new job", "new employee onboarding"),
        ("Remote, Hybrid or Office: Choosing the Right Setup for Your Career", "remote vs hybrid work", "home office desk"),
        ("How to Get Promoted From Engineer to Senior Engineer", "promotion to senior engineer", "team lead meeting"),
        ("Avoiding Burnout in Tech: Practical Habits That Help", "avoid burnout tech jobs", "calm workspace plants"),
        ("Moving Into Management: Is the Tech Lead Role for You?", "tech lead role", "team leader presentation"),
        ("Working for a Startup vs an MNC: An Honest Comparison", "startup vs mnc", "startup office team"),
    ]),
}
ORDER = ["pay", "interview", "skills", "search", "switch", "ai", "work"]


def _auth():
    return "Basic " + base64.b64encode(f"{USER}:{PASS}".encode()).decode()


def wp(method, route, body=None, raw=None, headers=None, params=None):
    url = f"{WP_URL}/?rest_route=/wp/v2/{route}" + ("&" + urllib.parse.urlencode(params) if params else "")
    h = {"Authorization": _auth(), "User-Agent": UA}
    data = None
    if raw is not None:
        data = raw
        h.update(headers or {})
    elif body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode())


def fetch(url, timeout=30, headers=None):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except Exception:
        return None


def published_titles():
    titles, page = [], 1
    while page < 20:
        try:
            rows = wp("GET", "posts", params={"categories": CAREER_GUIDE, "per_page": 100, "page": page,
                                              "_fields": "title,date", "status": "publish"})
        except urllib.error.HTTPError:
            break
        titles += rows
        if len(rows) < 100:
            break
        page += 1
    return titles


def norm(title):
    """WordPress stores titles with curly quotes ("Beginner&#8217;s"); TOPICS use straight ones.
    Without this a topic with an apostrophe never counted as published and was posted again every day."""
    t = html.unescape(title).replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return " ".join(t.split()).lower()


def pick_topic(posts, force_title=""):
    done = {norm(p["title"]["rendered"]) for p in posts}
    if force_title:
        for cl in ORDER:
            for t in TOPICS[cl][2]:
                if t[0].lower() == force_title.lower():
                    return cl, t
        return "work", (force_title, force_title.lower(), "office team laptop")
    # The cluster after the one last published, skipping clusters with nothing left.
    last = None
    for p in sorted(posts, key=lambda p: p["date"], reverse=True):
        t = norm(p["title"]["rendered"])
        last = next((cl for cl in ORDER if any(norm(x[0]) == t for x in TOPICS[cl][2])), None)
        if last:
            break
    start = (ORDER.index(last) + 1) if last else 0
    for i in range(len(ORDER)):
        cl = ORDER[(start + i) % len(ORDER)]
        left = [t for t in TOPICS[cl][2] if norm(t[0]) not in done]
        if left:
            return cl, left[0]
    return None, None


PROMPT = """You are a senior tech recruiter and career coach writing for TechJobs360.com,
a job site for software and engineering job seekers worldwide. Write one article for a
global audience: where practice differs by country (pay, notice periods, visas, taxes),
say so briefly and give examples from several regions (for example the US, UK and Europe,
India and Asia) instead of assuming one country.

TITLE: {title}
SEARCH PHRASE: {phrase}

WRITING STYLE: PLAIN ENGLISH, PRACTICAL, IN DEPTH
- Write for a working engineer or a final-year student. Sentences of 12-20 words.
  Paragraphs of 2-4 sentences. Use "you". Explain any jargon the first time.
- Concrete and practical: steps, scripts the reader can say, checklists, worked examples.
- No filler ("in today's fast-paced world", "delve", "unlock", "game-changer").
- 1,500-2,000 words.

HONESTY RULES (strict)
- Do NOT invent statistics, survey results, percentages, salary numbers or quotes.
- For pay, say what drives it and how to check current ranges (Glassdoor, LinkedIn Salary,
  Levels.fyi, regional sites such as AmbitionBox, the company's own offer), not made-up figures.
- Laws and taxes: describe them in general terms and tell the reader to check the
  current rules in their own country (the tax authority, the employer's HR policy). No specific rates.
- Do not name or rank specific companies as good or bad employers.

STRUCTURE (HTML only, no markdown, no <html>/<body>, no inline styles, no scripts)
1. <p> opening paragraph (3-4 sentences) that states who this is for and what they get.
2. <div class="tj-key"><strong>Key points</strong><ul>4-5 <li></ul></div>
3. 5-7 <h2> sections with <h3> where useful, lists, and at least one <table>
   (a checklist, a comparison or a plan) with <thead>.
4. <h2>Common mistakes</h2> with a <ul>.
5. <h2>FAQ</h2> with 4 <h3> questions, each answered in a <p>.
6. A final <p> that points the reader to browse current openings on TechJobs360 at
   <a href="/jobs/">/jobs/</a>.

Return only the article body HTML.
"""


def gemini(prompt):
    for model in MODELS:
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?"
               + urllib.parse.urlencode({"key": GEMINI}))
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                           "generationConfig": {"temperature": 0.6, "maxOutputTokens": 8192}}).encode()
        try:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=240) as r:
                out = json.loads(r.read())
            text = out["candidates"][0]["content"]["parts"][0]["text"]
            print(f"Draft by {model}.")
            return text, model
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode("utf-8", "replace")
            msg = re.sub(r"\s+", " ", msg)[:200]
            print(f"  {model}: HTTP {e.code} {msg}")
        except Exception as e:
            print(f"  {model}: {type(e).__name__}")
    return "", ""


def clean(text):
    text = re.sub(r"^```(?:html)?\s*|\s*```$", "", text.strip())
    text = re.sub(r"<(script|style|iframe)\b.*?</\1>", "", text, flags=re.S | re.I)
    text = re.sub(r"\sstyle=\"[^\"]*\"", "", text)
    text = re.sub(r"</?(html|body|head)[^>]*>", "", text, flags=re.I)
    return text.strip()


def check(body):
    words = len(re.sub(r"<[^>]+>", " ", body).split())
    problems = []
    if words < 1200:
        problems.append(f"only {words} words")
    if body.count("<h2") < 5:
        problems.append("fewer than 5 sections")
    if "<table" not in body:
        problems.append("no table")
    pct = re.findall(r"\b\d{1,3}(?:\.\d+)?\s?%", re.sub(r"<[^>]+>", " ", body))
    if len(pct) > 3:   # a hike example is fine; a page of percentages is invented data
        problems.append(f"{len(pct)} percentages (possible invented statistics)")
    # Only the writer talking about itself ("As an AI language model, I...").
    # Articles about AI careers name "large language models" and "AI engineers"
    # legitimately; the old pattern refused every prompt-engineering draft (17-20 Dec).
    if re.search(r"\bas an ai(?: language)? (?:model|assistant)\b|\bas a (?:large )?language model\b"
                 r"|\bi(?:'|\u2019)?m an ai\b|\bi am an ai\b|\bi am a (?:large )?language model\b",
                 re.sub(r"<[^>]+>", " ", body), re.I):
        problems.append("mentions being an AI")
    return words, problems


STYLE = ('<style>.tj-key{background:#f5f3ff;border-left:4px solid #7c3aed;padding:14px 18px;'
         'border-radius:0 8px 8px 0;margin:20px 0}.tj-key ul{margin:8px 0 0}'
         '.entry-content table{width:100%;border-collapse:collapse;margin:18px 0}'
         '.entry-content th,.entry-content td{border:1px solid #e2e8f0;padding:10px;text-align:left}'
         '.entry-content thead th{background:#f1f5f9}</style>')


def photo(query):
    """(bytes, credit) from Pexels or Pixabay, or (None, '')."""
    key = "".join((os.getenv("PEXELS_API_KEY") or "").split())
    if key:
        data = fetch("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(
            {"query": query, "per_page": 5, "orientation": "landscape"}), headers={"Authorization": key})
        for ph in (json.loads(data).get("photos", []) if data else []):
            img = fetch(ph["src"].get("large2x") or ph["src"]["large"])
            if img:
                return img, f"Photo by {ph.get('photographer', 'Pexels')} on Pexels."
    key = "".join((os.getenv("PIXABAY_API_KEY") or "").split())
    if key:
        data = fetch("https://pixabay.com/api/?" + urllib.parse.urlencode(
            {"key": key, "q": query, "image_type": "photo", "orientation": "horizontal",
             "safesearch": "true", "per_page": 5, "min_width": 1200}))
        for h in (json.loads(data).get("hits", []) if data else []):
            img = fetch(h.get("largeImageURL") or h["webformatURL"])
            if img:
                return img, f"Image by {h.get('user', 'Pixabay')} from Pixabay."
    return None, ""


def title_card(title, section):
    """A light 1200x675 card: section label and title on white with a purple band."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 675
    im = Image.new("RGB", (W, H), (250, 250, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 24, H], fill=(124, 58, 237))
    d.rectangle([0, H - 70, W, H], fill=(124, 58, 237))

    def font(size, bold=True):
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
        return ImageFont.load_default()
    d.text((80, 80), section.upper(), font=font(30), fill=(124, 58, 237))
    size = 60
    while size > 36:
        lines = textwrap.wrap(title, width=int(1700 / size))
        if len(lines) <= 4:
            break
        size -= 4
    y = 150
    for ln in lines[:4]:
        d.text((80, y), ln, font=font(size), fill=(15, 23, 42))
        y += int(size * 1.25)
    d.text((80, H - 55), "TechJobs360  ·  Career Guide", font=font(28, bold=False), fill=(255, 255, 255))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return buf.getvalue()


def category_id(name, slug):
    rows = wp("GET", "categories", params={"slug": slug, "_fields": "id"})
    if rows:
        return rows[0]["id"]
    return wp("POST", "categories", {"name": name, "slug": slug, "parent": CAREER_GUIDE})["id"]


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:80]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="publish even if one went out today")
    ap.add_argument("--topic", default="")
    args = ap.parse_args()

    if not GEMINI:
        print("GEMINI_API_KEY is not set for this repository; nothing can be written.")
        return 1
    posts = published_titles()
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
    if not (args.force or args.dry_run or args.topic) and any(p["date"][:10] == today for p in posts):
        print("A career article already went out today; nothing to do.")
        return 0
    cluster, topic = pick_topic(posts, args.topic)
    if not topic:
        print("Every topic is published; add more to TOPICS.")
        return 0
    title, phrase, photo_q = topic
    section, section_slug = TOPICS[cluster][0], TOPICS[cluster][1]
    print(f"Topic [{section}]: {title}")

    body, problems = "", ["not drafted"]
    for attempt in range(2):
        text, model = gemini(PROMPT.format(title=title, phrase=phrase))
        body = clean(text)
        words, problems = check(body)
        print(f"Check: {words} words; {', '.join(problems) or 'ok'}")
        if not problems:
            break
    if problems:
        print("Not published: " + "; ".join(problems))
        if args.dry_run and body:
            open("career_preview.html", "w", encoding="utf-8").write(f"<h1>{html.escape(title)}</h1>" + body)
        return 1 if not args.dry_run else 0

    img, credit = photo(photo_q)
    if img is None:
        img, credit = title_card(title, section), ""
        print("Image: title card (no photo key or no photo found).")
    else:
        print(f"Image: {credit}")
    content = STYLE + body + (f'<p class="tj-credit"><small>Cover image: {html.escape(credit)}</small></p>'
                              if credit else "")
    # Disclosure, as Avoltium does on every article (Arun, 22 Nov 2026).
    content += ('<div class="tj-note" style="margin-top:24px;padding:14px 16px;border:1px solid #e2e8f0;'
                'border-radius:10px;background:#f8fafc;font-size:15px"><p style="margin:0"><strong>How this '
                'guide was made:</strong> drafted with the help of AI tools from an outline set by TechJobs360, '
                'then checked automatically for length, structure and figures before publishing. It is general '
                'career information, not legal, tax or financial advice. Spotted a mistake? Email '
                '<a href="mailto:hello@techjobs360.com">hello@techjobs360.com</a>. See our '
                '<a href="/editorial-standards/">editorial standards</a>.</p></div>')
    if args.dry_run:
        open("career_preview.html", "w", encoding="utf-8").write(f"<h1>{html.escape(title)}</h1>" + content)
        open("career_cover.jpg", "wb").write(img)
        print("Dry run: career_preview.html and career_cover.jpg written; nothing published.")
        return 0

    media = wp("POST", "media", raw=img, headers={
        "Content-Type": "image/jpeg", "Content-Disposition": f'attachment; filename="{slugify(title)}.jpg"'})
    wp("POST", f"media/{media['id']}", {"alt_text": title, "caption": credit})
    cats = [CAREER_GUIDE, category_id(section, section_slug)]
    post = wp("POST", "posts", {"title": title, "slug": slugify(title), "content": content,
                                "status": "publish", "categories": cats, "featured_media": media["id"],
                                "excerpt": re.sub(r"<[^>]+>", "", body.split("</p>")[0])[:300]})
    print(f"Published: {post.get('link')}")
    try:
        from techjobs360_pipeline import submit_to_indexnow
        submit_to_indexnow(post.get("link"))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
