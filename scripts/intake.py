#!/usr/bin/env python3
"""Auth code intake: stdin code -> JWT -> long-lived urn_ key -> creds file.
Usage: intake.py creds2.json  (code on stdin, never argv/logs)
Prints only status + read-only account/proxy summary (no secrets, no hosts)."""
import json, os, sys, urllib.request, urllib.error

BASE = "https://api.bringyour.com"
HERE = os.path.dirname(os.path.abspath(__file__))

def api(path, body=None, token=None, method="POST"):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=30) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}

def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "creds2.json"
    code = sys.stdin.read().strip()
    if not code:
        print(json.dumps({"ok": False, "stage": "empty_code"})); return 1
    st, r = api("/auth/code-login", {"auth_code": code})
    jwt = r.get("by_jwt") or r.get("jwt") or r.get("token")
    if not jwt:
        print(json.dumps({"ok": False, "stage": "code-login", "http": st,
                          "resp_keys": list(r.keys())})); return 1
    creds = {"jwt": jwt}
    st, r = api("/account/api-key", {}, token=jwt)
    key = r.get("api_key") or r.get("key") or r.get("urn_key")
    if key:
        creds["urn_key"] = key
    path = os.path.join(HERE, name)
    with open(path, "w") as f:
        json.dump(creds, f, indent=2)
    os.chmod(path, 0o600)
    tk = creds.get("urn_key") or jwt
    summary = {"ok": True, "creds_file": name, "urn_key": bool(key)}
    st, r = api("/network/proxies", None, token=tk, method="GET")
    proxies = r.get("proxies") or r.get("clients") or []
    summary["proxy_count"] = len(proxies)
    summary["proxy_names"] = [p.get("device_name") or p.get("name") for p in proxies]
    st, r = api("/account", None, token=tk, method="GET")
    summary["account_http"] = st
    summary["account_keys"] = list(r.keys())[:20]
    print(json.dumps(summary, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
