#!/usr/bin/env python3
"""Generate subscription YAML + edgetunnel node lines from private lines config.

Usage: gen_subscription.py <lines.json> <entries.json> [out.yaml]
lines.json:   {"lines": {"us1": {"uuid": "...", "path": "/ws-us1", ...}}}
entries.json: {"us1": {"name": "US-Houston-ATT", "hosts": ["relay.example.com",
                        "relay2.example.net"]}}
Private material: output contains UUIDs. Never commit output or inputs.
"""
import json, sys, urllib.parse

def node(name, host, uuid, path):
    return {"name": name, "type": "vless", "server": host, "port": 443,
            "uuid": uuid, "udp": False, "tls": True, "servername": host,
            "network": "ws", "ws-opts": {"path": path, "headers": {"Host": host}}}

def main():
    lines = json.load(open(sys.argv[1]))["lines"]
    entries = json.load(open(sys.argv[2]))
    proxies, names = [], []
    for lid, ent in entries.items():
        line = lines[lid]
        for host in ent["hosts"]:
            nm = f"{ent['name']}@{host}"
            proxies.append(node(nm, host, line["uuid"], line["path"]))
            names.append(nm)
            q = urllib.parse.urlencode({
                "encryption": "none", "security": "tls", "sni": host,
                "type": "ws", "host": host, "path": line["path"]})
            print(f"vless://{line['uuid']}@{host}:443?{q}#{ent['name']}")
    sub = {"proxies": proxies, "proxy-groups": [
        {"name": "🚀速度优先", "type": "url-test", "proxies": names,
         "url": "https://www.gstatic.com/generate_204", "interval": 300,
         "timeout": 6000, "lazy": True},
        {"name": "🏠账号优选", "type": "url-test", "proxies": names,
         "url": "https://www.gstatic.com/generate_204", "interval": 300,
         "timeout": 6000, "lazy": True},
        {"name": "🌐全部家宽", "type": "select", "proxies": names}],
        "rules": [
            "DOMAIN-SUFFIX,openai.com,🏠账号优选",
            "DOMAIN-SUFFIX,chatgpt.com,🏠账号优选",
            "DOMAIN-SUFFIX,claude.ai,🏠账号优选",
            "DOMAIN-SUFFIX,anthropic.com,🏠账号优选",
            "DOMAIN-SUFFIX,x.com,🏠账号优选",
            "DOMAIN-SUFFIX,twitter.com,🏠账号优选",
            "GEOIP,CN,DIRECT", "MATCH,🚀速度优先"]}
    if len(sys.argv) > 3:
        import yaml
        with open(sys.argv[3], "w") as f:
            yaml.safe_dump(sub, f, allow_unicode=True, sort_keys=False)

if __name__ == "__main__":
    main()
