#!/usr/bin/env python3
"""Patrol: exit (direct UR proxy egress+ippure) / entrance (root 200 both).
Prints one JSON line; healthy = all ok and exit IP unchanged."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screen as S
HERE = os.path.dirname(os.path.abspath(__file__))

def curl_code(url, timeout=20):
    try:
        p = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                            "-m", str(timeout), url],
                           capture_output=True, text=True, timeout=timeout + 10)
        return int(p.stdout or 0)
    except Exception:
        return 0

def main():
    import glob
    lines = {}
    for fn in sorted(glob.glob(os.path.join(HERE, "line-*.json"))):
        tag = os.path.basename(fn)[5:-5]
        line = json.load(open(fn))
        pcr = line["proxy_config_result"]
        ip, reads = S.egress_test3(pcr["proxy_host"], pcr["http_proxy_port"],
                                   pcr["auth_token"])
        lines[tag] = {"exit_ip": ip, "expected_ip": line["exit_ip"],
                      "exit_ok": ip == line["exit_ip"]}
    out = {"lines": lines,
           "exit_ok": all(v["exit_ok"] for v in lines.values()),
           "cf_entry": curl_code(os.environ.get("ENTRY1_URL", "https://relay.example.com/")),
           "hostly_entry": curl_code(os.environ.get("ENTRY2_URL", "https://relay2.example.net/"))}
    out["healthy"] = bool(out["exit_ok"] and out["cf_entry"] == 200
                          and out["hostly_entry"] == 200)
    print(json.dumps(out))
    return 0 if out["healthy"] else 1

if __name__ == "__main__":
    sys.exit(main())
