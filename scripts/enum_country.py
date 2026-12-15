#!/usr/bin/env python3
"""Enumerate providers by city for a country. Read-only (no proxy creation).
Usage: enum_country.py creds.json Japan Tokyo Osaka Nagoya ...
Writes enum-<country>.json next to script, prints counts only."""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone

BASE = "https://api.bringyour.com"
HERE = os.path.dirname(os.path.abspath(__file__))

def api(path, body, token):
    req = urllib.request.Request(BASE + path, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, data=json.dumps(body).encode(), timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return {"_http": e.code, **json.loads(e.read().decode())}
        except Exception:
            return {"_http": e.code}

def main():
    creds_file, country, cities = sys.argv[1], sys.argv[2], sys.argv[3:]
    with open(os.path.join(HERE, creds_file)) as f:
        c = json.load(f)
    tk = c.get("urn_key") or c.get("jwt")
    r = api("/network/find-provider-locations", {"query": country}, tk)
    locs = [l for l in r.get("locations", []) if l.get("location_type") == "country"]
    if not locs:
        print(json.dumps({"ok": False, "stage": "country", "keys": list(r.keys())})); return 1
    country_id = locs[0]["location_id"]
    print(json.dumps({"country": country, "pool": locs[0].get("provider_count")}))
    seen, out = set(), []
    for city in cities:
        r = api("/network/find-provider-locations", {"query": city}, tk)
        cands = [l for l in r.get("locations", [])
                 if l.get("location_type") == "city" and l.get("name") == city
                 and (l.get("provider_count") or 0) > 0]
        if not cands:
            print(json.dumps({"city": city, "skip": True})); continue
        loc = max(cands, key=lambda l: l.get("provider_count") or 0)
        city_seen = set()
        for _ in range(3):
            body = {"specs": [{"location_id": loc["location_id"]}], "count": 20,
                    "rank_mode": "quality"}
            if city_seen:
                body["exclude_client_ids"] = sorted(city_seen)
            r = api("/network/find-providers2", body, tk)
            provs = r.get("providers", [])
            new = [p for p in provs if p["client_id"] not in seen]
            for p in provs:
                city_seen.add(p["client_id"])
            for p in new:
                seen.add(p["client_id"]); p["source_city"] = city; out.append(p)
            if not new:
                break
        print(json.dumps({"city": city, "pool": loc.get("provider_count"),
                          "total": len(out)}))
    out.sort(key=lambda p: (p.get("tier", 99), -p.get("estimated_bytes_per_second", 0)))
    fn = os.path.join(HERE, f"enum-{country.lower().replace(' ', '-')}.json")
    with open(fn, "w") as f:
        json.dump({"country": country, "country_location_id": country_id,
                   "providers": out,
                   "enumerated_at": datetime.now(timezone.utc).isoformat()}, f, indent=2)
    tiers = {}
    for p in out:
        tiers[p.get("tier")] = tiers.get(p.get("tier"), 0) + 1
    print(json.dumps({"ok": True, "total": len(out), "tiers": tiers, "file": fn}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
