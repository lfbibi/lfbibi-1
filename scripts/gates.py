#!/usr/bin/env python3
"""Four-gate tier classification per owner's 2026-12-15 spec.

Gates: IPPure / Scamalytics / IP2Location / Cloudflare coefficient,
plus ip-api hosting/proxy and blacklist vetoes.
Tiers (IPPure & Scamalytics ceiling, CF ceiling):
  珍藏 <=10, CF<=30 | 合格 <=20, CF<=70 | 扩容 <=35, CF<=85 | 超低端 <=50, CF<=90
Missing measurement != dirty: unknown scores yield verdict 'unknown'
(measurement failure recorded separately), never a rejection.
Known vetoes (datacenter / proxy / blacklist / non-residential when
required) reject outright regardless of scores.
"""
TIERS = [
    ("珍藏", 10, 30),
    ("合格", 20, 70),
    ("扩容", 35, 85),
    ("超低端", 50, 90),
]


def classify(ippure=None, scamalytics=None, cf=None, ip2_is_proxy=None,
             ip_api_hosting=None, ip_api_proxy=None, blacklist_hits=None,
             is_residential=None, require_residential=True):
    """Return dict: verdict in {tier name, 'reject', 'unknown'}, reasons list."""
    reasons = []
    if ip_api_hosting:
        reasons.append("ip-api hosting=true 机房一票否决")
    if ip_api_proxy:
        reasons.append("ip-api proxy=true 一票否决")
    if ip2_is_proxy:
        reasons.append("IP2Location is_proxy=true 一票否决")
    if blacklist_hits:
        reasons.append(f"黑名单命中 {blacklist_hits} 一票否决")
    if require_residential and is_residential is False:
        reasons.append("IPPure isResidential=false 非真家宽")
    if reasons:
        return {"verdict": "reject", "tier": None, "reasons": reasons}

    missing = [name for name, val in
               [("IPPure", ippure), ("Scamalytics", scamalytics), ("CF系数", cf),
                ("IP2Location", ip2_is_proxy)]
               if val is None]
    if missing:
        return {"verdict": "unknown", "tier": None,
                "reasons": [f"查不到: {', '.join(missing)}（测量缺失，不判脏）"]}

    for name, score_cap, cf_cap in TIERS:
        if ippure <= score_cap and scamalytics <= score_cap and cf <= cf_cap:
            return {"verdict": name, "tier": name,
                    "reasons": [f"IPPure={ippure} Scam={scamalytics} CF={cf}"]}
    return {"verdict": "reject", "tier": None,
            "reasons": [f"超超低端上限 IPPure={ippure} Scam={scamalytics} CF={cf}"]}


if __name__ == "__main__":
    cases = [
        (dict(ippure=0, scamalytics=0, cf=10, ip2_is_proxy=False,
              ip_api_hosting=False, ip_api_proxy=False, is_residential=True), "珍藏"),
        (dict(ippure=15, scamalytics=18, cf=60, ip2_is_proxy=False,
              ip_api_hosting=False, ip_api_proxy=False, is_residential=True), "合格"),
        (dict(ippure=30, scamalytics=10, cf=80, ip2_is_proxy=False,
              ip_api_hosting=False, ip_api_proxy=False, is_residential=True), "扩容"),
        (dict(ippure=45, scamalytics=50, cf=90, ip2_is_proxy=False,
              ip_api_hosting=False, ip_api_proxy=False, is_residential=True), "超低端"),
        (dict(ippure=51, scamalytics=10, cf=10, ip2_is_proxy=False,
              ip_api_hosting=False, ip_api_proxy=False, is_residential=True), "reject"),
        (dict(ippure=5, scamalytics=5, cf=20, ip2_is_proxy=False,
              ip_api_hosting=True, ip_api_proxy=False, is_residential=True), "reject"),
        (dict(ippure=None, scamalytics=5, cf=20, ip2_is_proxy=False,
              ip_api_hosting=False, ip_api_proxy=False, is_residential=True), "unknown"),
        (dict(ippure=5, scamalytics=5, cf=None, ip2_is_proxy=False,
              ip_api_hosting=False, ip_api_proxy=False, is_residential=True), "unknown"),
    ]
    for kw, want in cases:
        got = classify(**kw)["verdict"]
        assert got == want, (kw, want, got)
    print("gates selftest ok", len(cases))
