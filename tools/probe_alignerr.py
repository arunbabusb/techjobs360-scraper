import json, urllib.request, urllib.error, collections
for url in ("https://boards-api.greenhouse.io/v1/boards/alignerr/jobs?content=true",
            "https://boards-api.greenhouse.io/v1/boards/alignerr/jobs"):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        d = json.loads(urllib.request.urlopen(req, timeout=60).read())
        jobs = d.get("jobs", [])
        print(url, "->", len(jobs), "jobs")
        locs = collections.Counter((j.get("location") or {}).get("name", "") for j in jobs)
        print("locations:", locs.most_common(25))
        for j in jobs[:4]:
            c = j.get("content", "")
            print(" -", j["id"], j["title"], "|", (j.get("location") or {}).get("name"), "|", j.get("absolute_url"), "|", [x.get("name") for x in j.get("departments", [])], "|", c[:160].replace("\n", " "))
        break
    except urllib.error.HTTPError as e:
        print(url, "HTTP", e.code)
    except Exception as e:
        print(url, type(e).__name__, e)
