# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
#     "beautifulsoup4",
#     "lxml",
#     "feedparser",
# ]
# ///
import os
import requests
import feedparser
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import urllib.parse
import time
import random

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# 2 Dec 2026: green-hydrogen news does not belong on TechJobs360 (a tech job
# site whose blog carries career guides). This repo's WP_URL secret points
# there, so refuse rather than publish off-topic posts.
if "techjobs360" in WP_URL.lower():
    print("This bot writes green-hydrogen news for Avoltium; WP_URL is TechJobs360, so nothing is published.")
    raise SystemExit(0)


def _report_gemini_failure(what, response):
    """Say why a Gemini call did not return content.

    Every call used to be wrapped in `if response.status_code == 200:` with no
    else, so a rejected request produced an empty string and no message at all.
    With the API key unset that made the bot walk all ten articles, publish
    nothing, print "Complete!" and exit 0 — a green run with no output and no
    clue why.
    """
    body = (response.text or "")[:300].replace("\n", " ")
    if response.status_code == 200:
        # The call was fine, the answer just was not usable — a normal fallback,
        # not an outage. Saying "HTTP 200" as though it failed would send anyone
        # reading the log after the wrong thing.
        print(f"    [WARN] {what}: response carried no usable content; using the fallback.")
        return
    print(f"    [FAIL] {what}: HTTP {response.status_code} {body}")
    if not GEMINI_API_KEY:
        print("    [FAIL] GEMINI_API_KEY is empty — set the repository secret.")

def get_wp_categories():
    try:
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100")
        if res.status_code == 200:
            return {cat['id']: cat['name'] for cat in res.json()}
    except Exception as e:
        print(f"Failed to fetch categories: {e}")
    return {50: "News"} # Fallback to News category

WP_CATEGORIES = get_wp_categories()

def fetch_rss_urls():
    url_india = 'https://news.google.com/rss/search?q="green+hydrogen"+AND+(India+OR+policy+OR+standards)&hl=en-IN&gl=IN&ceid=IN:en'
    url_global = 'https://news.google.com/rss/search?q="green+hydrogen"+AND+(Europe+OR+US+OR+technology+OR+market)&hl=en-US&gl=US&ceid=US:en'
    feed_india = feedparser.parse(url_india)
    feed_global = feedparser.parse(url_global)
    articles = []
    
    for entry in feed_india.entries[:5]: 
        articles.append({"title": entry.title, "link": entry.link, "summary": entry.get('summary', entry.get('description', '')), "region": "India"})
        
    for entry in feed_global.entries[:5]: 
        articles.append({"title": entry.title, "link": entry.link, "summary": entry.get('summary', entry.get('description', '')), "region": "Global"})
        
    return articles

def scrape_article_text(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.content, 'lxml')
        
        meta_refresh = soup.find('meta', attrs={'http-equiv': 'REFRESH'}) or soup.find('meta', attrs={'http-equiv': 'refresh'})
        if meta_refresh:
            content = meta_refresh.get('content', '')
            if 'URL=' in content.upper():
                actual_url = content[content.upper().find('URL=')+4:]
                response = requests.get(actual_url, headers=headers, timeout=10)
                soup = BeautifulSoup(response.content, 'lxml')
                    
        paragraphs = soup.find_all('p')
        return ' '.join([p.get_text() for p in paragraphs])[:3500]
    except Exception:
        return ""

def generate_ai_image_url(title):
    clean_title = title.split(" - ")[0]
    prompt = f"Editorial documentary photography of {clean_title}, real world industrial facility, natural lighting, professional photojournalism, realistic"
    encoded_prompt = urllib.parse.quote(prompt)
    seed = random.randint(1, 1000000)
    ai_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1200&height=630&nologo=true&seed={seed}"
    print(f"    -> Generated AI Image URL: {ai_url}")
    return ai_url

def upload_image_to_wordpress(image_url):
    if not image_url: return None
    max_retries = 3
    for attempt in range(max_retries):
        try:
            img_response = requests.get(image_url, stream=True, timeout=20)
            if img_response.status_code != 200:
                time.sleep(5)
                continue
            content_type = img_response.headers.get('content-type', 'image/jpeg')
            ext = content_type.split('/')[-1] if '/' in content_type else 'jpg'
            ext = ext.split(';')[0]  
            filename = f"ai_news_image_{int(time.time())}.{ext}"
            media_endpoint = f"{WP_URL}/wp-json/wp/v2/media"
            headers = {"Content-Disposition": f'attachment; filename="{filename}"', "Content-Type": content_type}
            upload_response = requests.post(media_endpoint, auth=(WP_USERNAME, WP_APP_PASSWORD), headers=headers, data=img_response.content)
            if upload_response.status_code in (200, 201):
                return upload_response.json().get('id')
            time.sleep(3)
        except:
            time.sleep(5)
    return None

def generate_deep_dive(title, raw_text):
    prompt = f"""
    You are an expert engineering editor for Avoltium.in, a premium global Green Hydrogen consulting and news platform.
    Write a highly technical, deep-dive, and SEO-optimized news article.
    
    Original Headline: {title}
    
    Instructions:
    1. The article MUST be massive, in-depth, and strictly over 1000 words. Expand heavily on the technical context.
    2. Focus heavily on technical implications, engineering challenges, electrolyzer technology (PEM, Alkaline, SOEC), BOP (Balance of Plant), policies, and market impact.
    3. Format the article in clean HTML for WordPress. Use exactly this structure:
       <h2>Catchy SEO Title Here</h2>
       <p>Introduction paragraph...</p>
       <h3>Technical Breakdown</h3>
       <p>Deep dive text...</p>
       <h3>Market & Economic Impact</h3>
       <p>Text...</p>
       <h3>Future Outlook</h3>
       <p>Text...</p>
    4. Do not include markdown code block backticks.
    5. Write a completely new, catchy, professional SEO title formatted as an <h2> at the very top.
    6. CRITICAL: Do NOT use LaTeX, MathJax, or $ symbols for chemical formulas or equations (e.g. no $\\text{{IrO}}_2$). Use standard text and HTML tags like <sub> and <sup> instead (e.g. IrO<sub>2</sub>).
    
    Raw Scraped Text:
    {raw_text}
    """
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={GEMINI_API_KEY}"
    try:
        response = requests.post(api_url, json={"contents": [{"parts": [{"text": prompt}]}]}, headers={"Content-Type": "application/json"})
        if response.status_code == 200:
            content = response.json()['candidates'][0]['content']['parts'][0]['text']
            if content.startswith("```html"): content = content[7:]
            if content.endswith("```"): content = content[:-3]
            return content.strip()
        _report_gemini_failure("article generation", response)
    except Exception as e:
        print(f"Failed to generate content: {e}")
    return ""

def proofread_article(html_content):
    prompt = f"""
    You are a Senior Editor and Quality Control Expert for a premium engineering publication.
    Your job is to proofread the following HTML article before it gets published.
    
    Instructions:
    1. Fix any grammatical errors, spelling mistakes, or awkward phrasing.
    2. Ensure the tone is highly professional, authoritative, and technical.
    3. Ensure the HTML tags (<h2>, <h3>, <p>, <ul>) are perfectly formatted and not broken.
    4. CRITICAL: Remove ANY LaTeX, MathJax, or $ symbols (e.g. $\\text{{IrO}}_2$) and replace them with standard text and HTML tags like <sub> and <sup> (e.g. IrO<sub>2</sub>).
    5. Do NOT change the core facts. Just polish it to a 10/10 standard.
    6. RETURN ONLY THE CORRECTED HTML. Do not add any conversational text like "Here is the corrected version".
    
    Article to proofread:
    {html_content}
    """
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={GEMINI_API_KEY}"
    try:
        response = requests.post(api_url, json={"contents": [{"parts": [{"text": prompt}]}]}, headers={"Content-Type": "application/json"})
        if response.status_code == 200:
            content = response.json()['candidates'][0]['content']['parts'][0]['text']
            if content.startswith("```html"): content = content[7:]
            if content.endswith("```"): content = content[:-3]
            return content.strip()
        _report_gemini_failure("proofreading", response)
    except Exception as e:
        print(f"Failed to proofread: {e}")
    # Fallback to original content if proofread fails
    return html_content

def determine_categories(title, content):
    categories_text = "\n".join([f"ID {cat_id}: {name}" for cat_id, name in WP_CATEGORIES.items()])
    prompt = f"""
    You are a taxonomy expert for a WordPress news site. 
    Read the following article title and decide which of the available categories it best fits into.
    
    Available Categories:
    {categories_text}
    
    Article Title: {title}
    
    Instructions:
    1. Select the 2-3 most relevant category IDs for this article.
    2. Always include the ID for 'News' as one of them.
    3. Output ONLY a comma-separated list of the numeric IDs (e.g., 50, 42, 12).
    4. Do not output any text other than the numbers.
    """
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={GEMINI_API_KEY}"
    try:
        response = requests.post(api_url, json={"contents": [{"parts": [{"text": prompt}]}]}, headers={"Content-Type": "application/json"})
        if response.status_code == 200:
            text = response.json()['candidates'][0]['content']['parts'][0]['text'].strip()
            # Clean up the response to just get numbers
            ids = [int(x.strip()) for x in text.split(',') if x.strip().isdigit()]
            if ids:
                return ids
        _report_gemini_failure("category selection", response)
    except Exception as e:
        print(f"Failed to determine categories: {e}")
        
    return [50] # Fallback to News category

def publish_to_wordpress(title, content, category_ids, featured_media_id=None):
    endpoint = f"{WP_URL}/wp-json/wp/v2/posts"
    clean_title = title.split(" - ")[0]
    payload = {
        "title": clean_title,
        "content": content,
        "status": "publish", 
        "categories": category_ids 
    }
    
    if featured_media_id:
        payload["featured_media"] = featured_media_id
        
    response = requests.post(
        endpoint,
        auth=(WP_USERNAME, WP_APP_PASSWORD),
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    if response.status_code in (200, 201):
        print(f"-> Published! Link: {response.json().get('link')}")
        return True
    print(f"-> Failed to publish. Status: {response.status_code} {response.text}")
    return False

if __name__ == "__main__":
    print(f"Starting Avoltium Multi-Article Bot (with Proofreader & Auto-Categorization)...")
    print(f"Loaded {len(WP_CATEGORIES)} categories from WordPress.")
    
    articles = fetch_rss_urls()
    if not articles:
        exit(0)
        
    published = 0
    for i, article in enumerate(articles):
        print(f"\nProcessing {i+1}/{len(articles)} [{article['region']}]: {article['title']}")
        
        raw_text = scrape_article_text(article['link'])
        if not raw_text.strip():
            raw_text = article.get('summary', '')
            if not raw_text.strip():
                continue
                
        ai_image_url = generate_ai_image_url(article['title'])
        media_id = upload_image_to_wordpress(ai_image_url)
            
        print("    -> Generating 1000+ word technical article via Gemini...")
        draft_content = generate_deep_dive(article['title'], raw_text)
        
        if draft_content:
            print("    -> Proofreading article...")
            final_content = proofread_article(draft_content)
            
            print("    -> Determining categories...")
            category_ids = determine_categories(article['title'], final_content)
            print(f"    -> Assigned Categories: {category_ids}")
            
            if publish_to_wordpress(article['title'], final_content, category_ids, media_id):
                published += 1
        else:
            print("    -> No article content returned; skipping this story.")

        time.sleep(5)

    # Walking every story and publishing none is a failure, not a quiet success.
    # Reporting it green is what let an unset GEMINI_API_KEY go unnoticed: the
    # workflow passed each day while the site received nothing.
    print(f"\nComplete! Published {published} of {len(articles)} articles.")
    if not published:
        print("::error::Processed every article but published none — see the failures above.")
        exit(1)
