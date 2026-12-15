#!/usr/bin/env python3
"""Safe screening: never cleanup all proxies; only remove proxies this
run created. Four-gate classify via gates.py. Resumable results file.
Usage: screen_safe.py <enum-file> <country_code> <max_candidates> <results-file>"""
import json, os, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screen as S
import gates

HERE = os.path.dirname(os.path.abspath(__file__))

def ippure_via(host, port, tok):
    px = ["--proxy", f"http://{host}:{port}", "--proxy-user", f"{tok}:"]
    try:
        p = subprocess.run(["curl", "-s", "-m", "25"] + px +
                           ["https://my.ippure.com/v1/info"],
                           capture_output=True, text=True, timeout=40)
        d = json.loads(p.stdout)
        return {"fraud_score": d.get("fraudScore"),
                "is_residential": d.get("isResidential"),
                "is_broadcast": d.get("isBroadcast"),
                "cf_score": d.get("cfScore") or d.get("cloudflareScore"),
                "ip": d.get("ip"), "keys": sorted(d.keys())}
    except Exception as e:
        return {"error": str(e)[:120]}

def ip2location(ip):
    try:
        req = urllib.request.Request(f"https://api.ip2location.io/?ip={ip}",
                                     headers={"User-Agent": S.UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read().decode())
        return {"is_proxy": d.get("is_proxy"), "proxy_type": d.get("proxy_type"),
                "country": d.get("country_code")}
    except Exception as e:
        return {"error": str(e)[:120]}

def main():
    enum_file, cc, max_c, results_file = sys.argv[1], sys.argv[2].upper(), int(sys.argv[3]), sys.argv[4]
    with open(os.path.join(HERE, enum_file)) as f:
        providers = json.load(f)["providers"][:max_c]
    results = []
    rpath = os.path.join(HERE, results_file)
    if os.path.exists(rpath):
        results = json.load(open(rpath))
    done = {r["provider_client_id"] for r in results
            if r.get("verdict") not in ("unstable_or_timeout", "create_failed")}
    for p in providers:
        pid = p["client_id"]
        if pid in done:
            continue
        rec = {"provider_client_id": pid, "tier": p.get("tier"),
               "est_bps": p.get("estimated_bytes_per_second"),
               "source_city": p.get("source_city"), "tested_at": S.now_iso()}
        r = S.create_proxy(pid)
        if r.get("error") or not r.get("client_id"):
            rec["verdict"] = "create_failed"
            rec["error"] = str((r.get("error") or {}).get("message", r))[:160]
            results.append(rec); json.dump(results, open(rpath, "w"), indent=2, ensure_ascii=False)
            print(json.dumps({"pid": pid[:8], "verdict": "create_failed",
                              "error": rec["error"][:80]}), flush=True)
            if "limit" in rec["error"].lower() or "proxy" in rec["error"].lower():
                print(json.dumps({"stop": "possible_plan_limit"}), flush=True)
                break
            continue
        proxy_client = r["client_id"]
        pcr = r["proxy_config_result"]
        try:
            ip, reads = S.egress_test3(pcr["proxy_host"], pcr["http_proxy_port"],
                                       pcr["auth_token"])
            rec["egress_tests"] = reads
            if not ip:
                rec["verdict"] = "unstable_or_timeout"
            else:
                rec["exit_ip"] = ip
                info = S.ip_api(ip)
                rec["ip_api"] = info
                org = ((info.get("org") or "") + " " + (info.get("isp") or "")).lower()
                if info.get("countryCode") != cc:
                    rec["verdict"] = "wrong_country"
                elif info.get("hosting") or any(k in org for k in S.DC_KEYWORDS):
                    rec["verdict"] = "datacenter"
                else:
                    ipd = ippure_via(pcr["proxy_host"], pcr["http_proxy_port"],
                                     pcr["auth_token"])
                    rec["ippure"] = ipd
                    ip2 = ip2location(ip)
                    rec["ip2location"] = ip2
                    sc = S.scamalytics(ip)
                    rec["scamalytics"] = sc
                    cf = None
                    if ipd.get("cf_score") is not None:
                        cf = 100 - ipd["cf_score"]
                    rec["cf_coefficient"] = cf
                    verdict = gates.classify(
                        ippure=ipd.get("fraud_score"),
                        scamalytics=sc.get("fraud_score"),
                        cf=cf,
                        ip2_is_proxy=ip2.get("is_proxy"),
                        ip_api_hosting=info.get("hosting"),
                        ip_api_proxy=info.get("proxy"),
                        blacklist_hits=sc.get("blacklist_hits"),
                        is_residential=ipd.get("is_residential"))
                    rec["gate"] = verdict
                    rec["verdict"] = verdict["verdict"]
        finally:
            S.remove_proxy(proxy_client)
        results.append(rec)
        json.dump(results, open(rpath, "w"), indent=2, ensure_ascii=False)
        print(json.dumps({"city": rec.get("source_city"), "verdict": rec["verdict"],
                          "ip": rec.get("exit_ip"),
                          "isp": (rec.get("ip_api") or {}).get("isp"),
                          "ippure": (rec.get("ippure") or {}).get("fraud_score"),
                          "res": (rec.get("ippure") or {}).get("is_residential"),
                          "scam": (rec.get("scamalytics") or {}).get("fraud_score"),
                          "ip2proxy": (rec.get("ip2location") or {}).get("is_proxy")},
                         ensure_ascii=False), flush=True)
    from collections import Counter
    print(json.dumps({"done": len(results),
                      "verdicts": Counter(r["verdict"] for r in results)},
                     ensure_ascii=False, default=dict))

if __name__ == "__main__":
    main()
