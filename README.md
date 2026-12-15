# 家宽自由 · free-home-line

> 原作者：[@Jonnyhlkw](https://x.com/Jonnyhlkw)（X）

**0 预算，把真家宽出口做成自己随手能用的订阅。**

这套打法跑了两个月：十几个国家的住宅出口常驻在线，手机一份订阅全搞定——日常刷网页走最快的，登账号自动钉纯净家宽，线掉了巡逻自己发现、自己重筛、自己绑回，全程不用人盯。

核心就一句话：**机房 IP 再快也是机房 IP，只有真住宅出口能过风控。** 所以整套系统围着一件事转——持续筛出干净的家宽线，并让它一直活着。

## 三层架构

```
手机/电脑客户端 (FlClash / sing-box)
        │  一份订阅，多组分流
        ▼
┌─────────────────┐   HTTPS CONNECT 拨号   ┌──────────────────┐
│   中转入口层     │ ─────────────────────▶ │   住宅出口层      │
│ 免费 PaaS 入口   │                        │ 真家宽 · 一账号   │
│ 自有域名固定入口 │                        │ 一条活出口        │
└─────────────────┘                        └──────────────────┘
        │
        └──────────────▶ 机房兜底层（免费云节点，日常竞速、账号勿用）
```

- **住宅出口层决定成色**：URnetwork 免费档抽真人共享宽带，一账号钉一条出口。
- **中转入口层决定体验**：免费 PaaS 上跑 VLESS-over-WS 入口，配置远程热更新，出口轮换不用重新部署；入口选离自己近的，延迟优先。
- **机房兜底层决定速度**：免费云节点全是机房 IP，只配日常刷网页竞速，绝不登账号。

## 筛选：四档门，标准不降

候选出口逐个过四道信誉门（IPPure / Scamalytics / IP2Location / Cloudflare 系数），机房 IP、黑名单一票否决。过门分四档：

| 档位 | IPPure | Scamalytics | CF 系数 | 用途 |
|---|---|---|---|---|
| 珍藏 | ≤10 | ≤10 | ≤30 | 注册专用，不进日常 |
| 合格 | ≤20 | ≤20 | ≤70 | 账号活 |
| 扩容 | ≤35 | ≤35 | ≤85 | 日常 + 账号兜底 |
| 超低端 | ≤50 | ≤50 | ≤90 | 只借道，账号活不走 |

CF 系数一门只能在真人浏览器里测：脚本侧 IPPure 接口不返回 CF 分数，浏览器经代理打开 IPPure 页也常被重置。脚本测不到时记「查不到」待手机补测，绝不因此判脏或降档；其余三门脚本可全自动。

铁律：**槽位空着等，也不降标准凑数。** 速度只在同档内排序，不拿速度换纯净。终选多站交叉验证（ASN 归属、真人流量比、泄漏检测），单站分数不算数。

## 订阅：一份订阅，三种活法

- **速度优先**：极速家宽 vs 机房兜底自动测速选快，日常流量走它。
- **账号优选**：合格档优先、扩容兜底，绑回合格线自动切回；AI、X、风控域名（Google/GitHub/支付/验证类）规则钉死家宽组。
- **全部家宽**：每条线逐条列出自己挑，select 组不自动测速，不产生测速洪水。

几个实测踩出来的细节：测速判死给 6 秒（3 秒会误杀家宽链路）；大组测速间隔拉长 + lazy，否则手机被测速流量拖卡；订阅域名本身走直连，否则刷新订阅绕进自己代理 TLS 断裂；Chrome 的 WebRTC/STUN 要单独拦截，否则真实 IP 从 UDP 漏出去。

## 保活：巡逻 + 自愈，不靠人盯

- **出口巡逻**（30 分钟一轮）：每条线双路探测（直连 + Tor 复核），掉线自动重开该国筛选池，重筛绑回后恢复停扫。健康线停扫省资源，死了才动。
- **入口保活**（10 分钟一轮）：免费 PaaS 会睡，定时唤醒；真死自动登录重启，重启后验证 200 才算恢复。
- **绑定巡逻**（1 小时一轮）：零绑先查 bug 不怪运气——查轮次完成率、失败分布，方法问题就改方法。
- **国家轮换**：某国连续 3 轮筛不到合格线，自动换下一个未覆盖国家，标准不降。

## 测量纪律（最容易翻车的地方）

- **测量链路必须大声失败**：信誉测量骑在死出口上会全部静默变「查不到」，候选因测量故障被误杀。测量前先探路径健康，全路径不通就中止门控，绝不拿未测的分数拒候选。
- **VM 延迟 ≠ 手机延迟**：服务器侧测的整链延迟虚高三四倍，只判死活，手机实测才是终审。
- **判死要双路证据**：单路超时先怀疑自己的出口，Tor 复核通了就是测量问题，不是入口真死。

## 失败纪律

- 同一动作失败一次就停，换路线再试，不原样反复重试。
- 同一失败模式出现两次，改方法再跑，不跑第三轮原样。
- 平台真执法（人工点名、封存）整线放弃，绝不换号绕行；纸面禁令可以试打部署验证。
- 实际消费为 0：绑卡可以谈，验卡扣款不行，要证件 KYC 直接放弃。

## 诚实边界

- 志愿者出口会死：对端是真人宽带，对方关机你就掉线。承诺是「快速发现、快速恢复」，不是永不断线。
- 免费档会睡、会改规则、会死：库存分散多平台，单点死了有替补。
- 本项目不提供账号、节点或订阅，只提供方法与工具。用你自己的账号、设备、网络。
- 托管型 AI 助手可能拒绝执行代理搭建类任务，那是平台规则，本项目不绕过。方法论部分对纯手动玩家同样适用。

## 快速开始

1. 跑 `./setup.sh` 检查环境、装 sing-box。
2. 把 `SKILL.md` 装进你的 Agent，或当操作手册读。
3. 住宅层：URnetwork 登录新账号，点一次 **Copy Auth Code** 交给 `scripts/intake.py credsN.json`（代码 5 分钟过期、连点作废上一个，一次只交一个账号），换得长期 key 存凭据文件（`chmod 600`）。然后枚举池子、逐个过门、钉死终选：
   `enum_country.py`（或国家级枚举）→ `CREDS_FILE=credsN.json screen_safe.py <enum.json> <CC> <N> <results.json>` → `finalize_one.py <results.json> <exit_ip> line-<tag>.json`（3+3 稳定 + 25MB 测速）。
4. 入口层：`relay-cf/worker.js` 部署到 Cloudflare 并绑自有域名，`relay-cf/config-worker.js` 私有托管线路配置；或把 `relay-entry/` 部署到任意免费 PaaS 作第二入口。两入口都用 `CONFIG_URL` + `CONFIG_TOKEN` 拉配置，5 分钟热更新。
5. 机房层：按 `references/platform-ledger-template.md` 建台账，验收过 `references/acceptance-checklist.md` 才算交付。

## 目录

```
SKILL.md                        技能本体（Agent 操作手册）
scripts/
  intake.py                     Auth Code 交接 -> 长期 key（凭据文件 600）
  enum_country.py               按城市/国家枚举志愿者池（只读）
  screen_safe.py + gates.py     四门筛选（只删自己建的 proxy）
  finalize_one.py               终选钉死：3+3 稳定 + 25MB 测速
  patrol.py                     出口/入口巡逻（健康静默，异常才报）
  gen_subscription.py           三组订阅 + edgetunnel 节点行生成
relay-cf/
  worker.js                     CF Workers 中继入口（绑自有域名）
  config-worker.js              私有线路配置镜像（token 头校验）
relay-entry/                    中转入口 app（Node + ws，VLESS-over-WS）
references/
  platform-ledger-template.md   平台台账模板（在役/试打/判死）
  acceptance-checklist.md       验收清单
```

## English summary

free-home-line (家宽自由, "residential-line freedom") is a zero-budget playbook for turning real residential exits into a subscription you actually use: screened home-broadband exits (four independent IP-reputation gates, tiered purity standards that never drop to fill a slot) as the core, a free-PaaS VLESS-over-WebSocket relay-entry layer with hot-reloadable config, and datacenter nodes only as a speed fallback — never for accounts. One subscription splits traffic three ways (speed-first racing, account traffic pinned to clean residential lines, every line listed for manual pick), with patrols that detect dead exits, re-screen, and rebind without human babysitting. Honest limits: volunteer exits die, free tiers sleep — the guarantee is fast detection and recovery, never permanence.

## 致谢

免费云平台运营方法论（情报收集、筛选尺子、验收、哨兵保活、轮换制、纸面禁令与真执法的区分）源自 [@404jsh](https://x.com/404jsh) 的公开文章，在此致谢。本仓库在其方法上合并了住宅出口筛选、订阅分流与巡逻自愈的实测经验。

住宅出口来自 [URnetwork](https://ur.io) 的免费档与全球志愿者共享的家庭宽带，抽卡与钉住出口的入门路线参考了 [@auauo_0](https://x.com/auauo_0) 的 URnetwork 抽卡教程，在此一并致谢。

## License

MIT

## 实测结论（2026-12-15）

现状：七条线已钉死，每线双入口（CF 自有域名 + 免费 PaaS），30 分钟巡逻中——美国×3（AT&T IPPure 5 / AT&T IPPure 5 / Comcast IPPure 5）、香港（HGC，IPPure 6）、英国（BT，IPPure 18，15Mbps）、德国（Telekom，IPPure 0）、泰国（True，IPPure 4，6Mbps）。法国池子虽大（1700+）但 88 个候选零住宅；瑞典/西班牙同样零住宅，全是机房志愿者刷池；日本仅 1 个志愿者，池子涨到 10 个再开线。

- **入口域名**：`*.workers.dev` 在中国大陆经常 Timeout，中继 Worker 必须绑自有域名（如 `relay.<你的域名>`），并可接优选 IP。Hostly 等免费 PaaS 可作第二入口。
- **配置镜像**：`relay-cf/config-worker.js` 私有托管线路配置（`x-config-token` 头校验），中继入口用 `CONFIG_URL` + `CONFIG_TOKEN` 拉取，5 分钟热更新；配置含上游 token 主机名，永不进公开仓库。
- **各国志愿者池实况**（URnetwork 免费档）：美国池最大、住宅多；德国/英国次之（英国 BT 住宅实测 15Mbps，德国 60 个里仅 1 个 Telekom 住宅 IPPure 0）；香港有住宅但带宽小（约 1Mbps）；泰国 True/AIS 住宅纯净且近；法国池子第二大却零住宅；新加坡多为 Oracle 机房志愿者，零住宅；日本仅 1 个志愿者且超时。池子每天变，筛前先枚举。
- **筛选纪律**：国家码大小写对齐（`HK` 非 `hk`）；一账号一出口，换线先删旧 proxy 释放名额；出口会掉线，`scripts/patrol.py` 每 30 分钟巡逻，漂移/掉线重筛同国候选、更新配置与订阅。
- **订阅生成**：`scripts/gen_subscription.py` 从私有线路配置生成三组订阅（速度优先/账号优选/全部家宽）与 edgetunnel 节点行，输出含 UUID，勿公开。
