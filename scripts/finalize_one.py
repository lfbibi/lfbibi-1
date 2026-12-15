#!/usr/bin/env python3
"""Finalize one candidate: recreate pinned proxy, egress 3+3 stability,
IPPure page via Scrapling (CF coefficient), 25MB speed. Keeps proxy on
success (writes line-us.json 600, no secrets printed), removes on failure.
Usage: finalize_one.py <results-file> <exit_ip>"""
import json, os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screen as S

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    results = json.load(open(os.path.join(HERE, sys.argv[1])))
    rec = next(r for r in results if r.get("exit_ip") == sys.argv[2])
    pid = rec["provider_client_id"]
    r = S.create_proxy(pid)
    if r.get("error") or not r.get("client_id"):
        print(json.dumps({"ok": False, "stage": "create",
                          "error": str((r.get("error") or {}).get("message", r))[:160]}))
        return 1
    proxy_client, pcr = r["client_id"], r["proxy_config_result"]
    host, port, tok = pcr["proxy_host"], pcr["http_proxy_port"], pcr["auth_token"]
    ip1, reads1 = S.egress_test3(host, port, tok)
    print(json.dumps({"egress_round1": reads1}), flush=True)
    time.sleep(20)
    ip2, reads2 = S.egress_test3(host, port, tok)
    print(json.dumps({"egress_round2": reads2}), flush=True)
    stable = ip1 and ip1 == ip2 == sys.argv[2]
    # IPPure page through proxy for CF coefficient
    cf_info = {}
    try:
        from scrapling.fetchers import StealthyFetcher
        page = StealthyFetcher.fetch(
            "https://ippure.com/",
            proxy={"server": f"http://{host}:{port}", "username": tok, "password": ""},
            headless=True, network_idle=True, timeout=180000, retries=1)
        text = page.get_all_text(separator=" ") if hasattr(page, "get_all_text") else ""
        if not text:
            text = " ".join(page.css("body *::text").getall())
        cf_info["status"] = page.status
        for label, key in [("纯净度", "purity_pct"), ("真人", "human_pct"),
                           ("Cloudflare", "cf_raw"), ("风控", "risk_raw")]:
            m = re.search(label + r"[^\d%]{0,40}(\d+(?:\.\d+)?)\s*%?", text)
            if m:
                cf_info[key] = float(m.group(1))
        cf_info["text_head"] = re.sub(r"\s+", " ", text)[:1500]
    except Exception as e:
        cf_info["error"] = str(e)[:250]
    print(json.dumps({"ippure_page": {k: v for k, v in cf_info.items()
                                      if k != "text_head"}}, ensure_ascii=False), flush=True)
    with open(os.path.join(HERE, "ippure-page-us.txt"), "w") as f:
        f.write(cf_info.get("text_head", ""))
    # 25MB speed + latency
    px = ["--proxy", f"http://{host}:{port}", "--proxy-user", f"{tok}:"]
    lat = []
    for _ in range(3):
        t0 = time.time()
        try:
            subprocess.run(["curl", "-s", "-m", "20"] + px +
                           ["https://www.gstatic.com/generate_204"],
                           capture_output=True, timeout=25)
            lat.append(round((time.time() - t0) * 1000))
        except Exception:
            lat.append(None)
    mbps = None
    try:
        out = subprocess.run(["curl", "-s", "-m", "90"] + px + ["-o", "/dev/null",
                              "-w", "%{speed_download}",
                              "https://speed.cloudflare.com/__down?bytes=25000000"],
                             capture_output=True, text=True, timeout=100)
        mbps = round(float(out.stdout) * 8 / 1e6, 2)
    except Exception:
        pass
    print(json.dumps({"stable": stable, "latency_ms": lat, "mbps_25mb": mbps}),
          flush=True)
    if stable:
        line = {"provider_client_id": pid, "proxy_client_id": proxy_client,
                "exit_ip": ip1, "city": rec.get("source_city"),
                "isp": (rec.get("ip_api") or {}).get("isp"),
                "ippure": (rec.get("ippure") or {}).get("fraud_score"),
                "scamalytics": (rec.get("scamalytics") or {}).get("fraud_score"),
                "cf_info": {k: v for k, v in cf_info.items() if k != "text_head"},
                "latency_ms": lat, "mbps_25mb": mbps,
                "proxy_config_result": pcr, "pinned_at": S.now_iso()}
        path = os.path.join(HERE, sys.argv[3] if len(sys.argv) > 3 else "line-us.json")
        with open(path, "w") as f:
            json.dump(line, f, indent=2, ensure_ascii=False)
        os.chmod(path, 0o600)
        print(json.dumps({"ok": True, "kept_proxy": True, "line_file": os.path.basename(path)}))
    else:
        S.remove_proxy(proxy_client)
        print(json.dumps({"ok": False, "stage": "unstable", "kept_proxy": False}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
