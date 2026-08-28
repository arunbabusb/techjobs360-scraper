import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

title = "Global & Indian Green Hydrogen News Roundup: July 2026"

content = """
<!-- wp:heading -->
<h2>The Green Hydrogen Ecosystem Shifts to Execution in July 2026</h2>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>As we move through July 2026, the green hydrogen sector is witnessing a crucial transition from high-level policy frameworks and MoUs to tangible on-ground execution. Both in India and globally, significant milestones are being reached regarding infrastructure investment, pilot projects, and international cooperation.</p>
<!-- /wp:paragraph -->

<!-- wp:heading {"level":3} -->
<h3>India Highlights: The First Green Hydrogen Train & Certification</h3>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>India’s National Green Hydrogen Mission is accelerating, with July marking key developmental milestones:</p>
<!-- /wp:paragraph -->

<!-- wp:list -->
<ul>
<li><strong>India's First Green Hydrogen Train:</strong> Under the "Hydrogen for Heritage" initiative, the Indian government flagged off the country’s first hydrogen-powered passenger train on July 17, 2026, in Jind, Haryana. The train features a retrofitted Hydrogen-Electric Multiple Unit (HEMU) utilizing advanced fuel cell technology and lithium battery propulsion, a massive step in decarbonizing non-electrified rail routes.</li>
<li><strong>Launch of the Green Hydrogen Certification Scheme:</strong> A vital regulatory milestone was achieved with the introduction of a national certification framework. This scheme allows for the precise measurement of greenhouse gas intensity, ensuring the traceability and premium value of Indian-produced green hydrogen for both domestic off-takers and lucrative export markets.</li>
<li><strong>Strategic AEM Partnerships:</strong> July saw an uptick in strategic partnerships focused on localization, particularly around Anion Exchange Membrane (AEM) electrolyser manufacturing and advanced solid-state hydrogen storage systems.</li>
</ul>
<!-- /wp:list -->

<!-- wp:heading {"level":3} -->
<h3>Global Highlights: Massive European Investments & The IEA Review</h3>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>The global landscape is equally dynamic, characterized by major financial green lights and critical industry gatherings.</p>
<!-- /wp:paragraph -->

<!-- wp:list -->
<ul>
<li><strong>Austrian Mega-Projects:</strong> The European Investment Bank (EIB) approved a massive €450 million loan to OMV for a flagship 140 MW green hydrogen project in Bruck an der Leitha, Austria. This facility will replace fossil-based hydrogen at the Schwechat refinery, reducing CO2 emissions by up to 150,000 tonnes annually. Concurrently, ANDRITZ and RAG Austria commenced construction on what will become Austria's largest green hydrogen production facility, tackling seasonal energy storage via surplus solar.</li>
<li><strong>World Hydrogen Energy Summit 2026:</strong> Held in early July under the theme "Cleaner and Zero Emission Fuel for a Sustainable Green Economy," global leaders convened to discuss the trajectory of an industry projected to hit a $12–$15 trillion valuation by 2050.</li>
<li><strong>IEA Global Hydrogen Review Warnings:</strong> The recently published International Energy Agency (IEA) review for 2026 highlighted that while energy security concerns are driving adoption, the industry faces hurdles. The report warned that a significant portion of global production capacity risks missing 2030 targets if Final Investment Decisions (FIDs) are delayed beyond early 2027.</li>
</ul>
<!-- /wp:list -->

<!-- wp:paragraph -->
<p><strong>Avoltium's Take:</strong> The recurring theme for Q3 2026 is <em>"Final Investment Decision (FID) pressure."</em> Projects that secure financing and finalize their Balance of Plant (BoP) engineering now will dominate the supply chain in the coming decade. As the Indian certification scheme rolls out, we expect to see a surge in export-oriented green ammonia projects taking flight.</p>
<!-- /wp:paragraph -->
"""

endpoint = f"{WP_URL}/wp-json/wp/v2/posts"

payload = {
    "title": title,
    "content": content,
    "status": "draft",
    "categories": [1] # Default category
}

print(f"Posting to {endpoint} as {WP_USERNAME}...")
response = requests.post(
    endpoint,
    auth=(WP_USERNAME, WP_APP_PASSWORD),
    json=payload,
    headers={"Content-Type": "application/json"}
)

if response.status_code in (200, 201):
    data = response.json()
    print("Success! Draft created.")
    print("Link:", data.get("link"))
    print("Edit Link:", data.get("link").replace("?p=", "wp-admin/post.php?post=") + "&action=edit")
else:
    print(f"Failed. Status: {response.status_code}")
    print(response.text)
