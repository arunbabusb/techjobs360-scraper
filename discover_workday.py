"""Find Workday career sites of core-engineering employers (mechanical, manufacturing,
process, civil, electrical, energy, automotive) and merge the ones with India roles
into ats_companies.json. A tenant/site is a guess; the probe decides what is real."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

import ats_scraper as a

# (registry name, display name, workday tenant, extra site-name guesses)
TENANTS = [
    ("cummins", "Cummins", "cummins", ["Cummins", "Cummins_External"]),
    ("caterpillar", "Caterpillar", "cat", ["CaterpillarCareers"]),
    ("honeywell", "Honeywell", "honeywell", ["Honeywell"]),
    ("jci", "Johnson Controls", "jci", ["JCI"]),
    ("emerson", "Emerson", "emerson", ["emersoncareers", "Emerson"]),
    ("schneider", "Schneider Electric", "se", ["se", "SchneiderElectric"]),
    ("danfoss", "Danfoss", "danfoss", ["Danfoss_Jobs", "Danfoss"]),
    ("gevernova", "GE Vernova", "gevernova", ["vernova_externalsite", "GE_Vernova_External"]),
    ("bakerhughes", "Baker Hughes", "bakerhughes", ["BakerHughes"]),
    ("slb", "SLB", "slb", ["slb", "SLB_External"]),
    ("xylem", "Xylem", "xylem", ["xylemcareers", "Xylem"]),
    ("thermofisher", "Thermo Fisher Scientific", "thermofisher", ["ThermoFisherCareers"]),
    ("danaher", "Danaher", "danaher", ["DanaherJobs"]),
    ("carrier", "Carrier", "carrier", ["jobs", "Carrier"]),
    ("trane", "Trane Technologies", "tranetechnologies", ["External", "TraneTechnologies"]),
    ("eaton", "Eaton", "eaton", ["eaton", "Eaton"]),
    ("ford", "Ford", "ford", ["Ford", "FordCareers"]),
    ("gm", "General Motors", "generalmotors", ["Careers_GM"]),
    ("tesla", "Tesla", "tesla", ["Tesla"]),
    ("deere", "John Deere", "johndeere", ["JohnDeere"]),
    ("agco", "AGCO", "agco", ["AGCO_Careers"]),
    ("paccar", "PACCAR", "paccar", ["PACCAR"]),
    ("volvo", "Volvo Group", "volvogroup", ["ExternalCareers_GB", "VolvoGroup"]),
    ("magna", "Magna", "magna", ["Magna", "Magna_External"]),
    ("aptiv", "Aptiv", "aptiv", ["APTIV_CAREERS"]),
    ("borgwarner", "BorgWarner", "borgwarner", ["BorgWarner"]),
    ("lear", "Lear", "lear", ["Lear", "Lear_Careers"]),
    ("garrett", "Garrett Motion", "garrettmotion", ["Garrett"]),
    ("parker", "Parker Hannifin", "parker", ["Parker"]),
    ("dover", "Dover", "dover", ["Dover"]),
    ("flowserve", "Flowserve", "flowserve", ["Flowserve", "FlowserveCareers"]),
    ("sulzer", "Sulzer", "sulzer", ["Sulzer"]),
    ("weir", "Weir", "weir", ["WeirCareers", "Weir"]),
    ("ingersollrand", "Ingersoll Rand", "irco", ["IngersollRand", "IR"]),
    ("atlascopco", "Atlas Copco", "atlascopcogroup", ["AtlasCopco"]),
    ("kennametal", "Kennametal", "kennametal", ["Kennametal"]),
    ("timken", "Timken", "timken", ["Timken"]),
    ("rockwell", "Rockwell Automation", "rockwellautomation", ["External_Rockwell_Automation", "Rockwell"]),
    ("wabtec", "Wabtec", "wabtec", ["WabtecCareers", "Wabtec"]),
    ("fluor", "Fluor", "fluor", ["fluor"]),
    ("jacobs", "Jacobs", "jacobs", ["Jacobs"]),
    ("kbr", "KBR", "kbr", ["KBR_Careers"]),
    ("worley", "Worley", "worley", ["worley"]),
    ("aecom", "AECOM", "aecom", ["AECOM"]),
    ("linde", "Linde", "linde", ["Linde", "Linde_External"]),
    ("airproducts", "Air Products", "airproducts", ["AP0001", "AirProducts"]),
    ("vestas", "Vestas", "vestas", ["Vestas_External", "Vestas"]),
    ("rtx", "RTX", "rtx", ["RTX_Careers", "External"]),
    ("collins", "Collins Aerospace", "rtx", ["RTX_Careers"]),
    ("boeing", "Boeing", "boeing", ["EXTERNAL_CAREERS"]),
    ("moog", "Moog", "moog", ["Moog"]),
    ("woodward", "Woodward", "woodward", ["WoodwardJobs", "Woodward"]),
    ("3m", "3M", "3m", ["Search"]),
    ("ecolab", "Ecolab", "ecolab", ["Ecolab_External"]),
    ("dupont", "DuPont", "dupont", ["Dupont_Careers"]),
    ("whirlpool", "Whirlpool", "whirlpool", ["whirlpool"]),
    ("stanley", "Stanley Black & Decker", "sbdinc", ["Stanley_Black_Decker"]),
    ("tataelxsi", "Tata Elxsi", "tataelxsi", ["Careers"]),
]
WD = ["wd1", "wd3", "wd5", "wd12", "wd103", "wd501"]
GENERIC = ["External", "Careers", "ExternalCareerSite", "jobs", "External_Career_Site"]


def probe(entry):
    name, disp, tenant, sites = entry
    for site in sites + [tenant, tenant + "careers"] + GENERIC:
        for wd in WD:
            token = f"{tenant}.{wd}.myworkdayjobs.com/{tenant}/{site}"
            try:
                raw = a._fetch_workday(token)
            except Exception:
                continue
            if raw is None:
                continue
            india = [r for r in raw if a.is_india_or_remote(r.get("location", ""))]
            tech = [r for r in india if a.classify_domain(r.get("title", ""))]
            return {"name": name, "display_name": disp, "ats": "workday", "token": token,
                    "_total_jobs": len(raw), "_india_tech_jobs": len(tech)}
    return None


def main():
    found = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        futs = {pool.submit(probe, e): e for e in TENANTS}
        for f in as_completed(futs):
            try:
                r = f.result()
            except Exception as e:
                a.log(f"  ERR {futs[f][0]}: {e}")
                continue
            if r:
                a.log(f"  FOUND {r['name']:<14} {r['token']}  {r['_total_jobs']} jobs, {r['_india_tech_jobs']} India/remote")
                found.append(r)
            else:
                a.log(f"  none  {futs[f][0]}")
    useful = [r for r in found if r["_india_tech_jobs"] > 0]
    path = "ats_companies.json"
    reg = json.load(open(path, encoding="utf-8"))
    have = {(e["ats"], e["token"]) for e in reg}
    have_names = {e.get("name") for e in reg}
    added = [r for r in useful if (r["ats"], r["token"]) not in have and r["name"] not in have_names]
    reg.extend(added)
    json.dump(reg, open(path, "w", encoding="utf-8"), indent=2)
    a.log(f"\nWorkday: {len(found)} live, {len(useful)} with India roles, {len(added)} added. Registry now {len(reg)}.")


if __name__ == "__main__":
    main()
