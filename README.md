# 📈 买方个股盈利监控台（A股 · 港股 · 日股 · 美股四市场全闭环版 v2.9.1） & 温润墨绿 UI 套件

一套经过 **A 股、港股（HKEX）、日股（东京证券交易所 TSE Prime）与美股（NASDAQ / NYSE / 标普500）** 实战打磨的 AI 编程助手技能套件，兼容 **Antigravity 原生插件**，同时支持 **Claude Code / Cursor / Codex** 等支持 `SKILL.md` 标准的工具。

> 本仓库持续迭代演进（遵循 `APPEND-ONLY` 永久升级日志纪律），现已升级至 **`v2.9.1`**——完整覆盖 **A/港/日/美四市场 1:1 对等架构、独立机器估值硬门禁裁判（`valuation_sanity_gate.py`）、反乐观三情景穿透、项目级 ROIC 校核、量化企业文化与创始人言行对账簿（Say-Do Tracker）、以及四维市场舆情与卖方预期差雷达**。

安装后，只需对你的 AI 编程助手说一句话，就能为任意 **A 股（如 `603871.SH` 嘉友国际）、港股（如 `02498.HK` 速腾聚创）、日股（如 `6479.T` 美蓓亚三美）或美股（如 `HOOD` Robinhood）** 从零搭建或合并整合一套服务**未来 1–2 年个人买方投资决策**的本地监控驾驶舱，彻底告别“满屏 UNKNOWN、跨币种错位、行情滞后、排版杂乱”的半成品看板。

---

## ✨ 套件包含哪两个技能？

| 技能名称 | 定位 | 适用场景 |
| :--- | :--- | :--- |
| **`stock-profit-monitor`**（`v2.9.1`） | **A 股 · 港股 · 日股 · 美股买方盈利、文化言行、舆情预期差与反乐观机器门禁审计规范** | 从零搭建、审计或合并四市场个股（内置 `valuation_sanity_gate.py` 五道机器估值硬门禁、项目级 ROIC 验真、全口径净现金零双重扣减 SOTP、量化企业文化与 Say-Do 对账簿、四维舆情拥挤度与卖方预期差雷达、冻结预测零残差复盘与宿敌对决） |
| **`jiayou-ui-design`**（`v1.1`） | **温润纸感 × 深墨绿 × `1680px` 宽幅工作台 UI 设计语言** | **不限于股票！** 适用于任意 Web 看板、监控台、数据分析台或管理后台的 1:1 统一视觉、防撞侧栏切换舱与深色 SVG 沙盘规范 |

---

## 🎯 v2.9 四市场（A 股 · 港股 · 日股 · 美股）1:1 对等与反乐观物理穿透矩阵

- **v2.9 买方穿透核心能力**：① 季报反推真实隐含 ASP/费率 + **项目/子公司级 ROIC 自下而上验真**；② 损益表二次剥离 FVTPL 浮盈与汇兑 + 附注级超期预付、明股实债、SEC `15c3-3` 客户隔离金排雷；③ **零双重扣减总部等倍 + 全口径净现金（含理财、扣债/股利/签约出资）+ `8%–10%` 贴现 SOTP** + 倒推隐含成长倍数与 5 年分位；④ `Bear / Audited Base / Bull` 三情景期望值 + `5×5` 敏感性与黑天鹅测试；⑤ **量化企业文化体检（拒绝鸡汤）+ 创始人言行一致性对账簿（Say-Do Tracker）**；⑥ **四维市场舆情雷达（卖方一致预期差 + 散户 7 日拥挤度温度计 + 多空裁决 + 雪球专栏 URL 投喂档案）**；⑦ 不可变冻结预测零残差复盘与服务端硬剥离的私密实盘双轨账本。

| 买方研究模块 | A 股（沪深北） | 港股（HKEX / 港股通） | 日股（TSE Prime / 日经225） | 美股（NASDAQ / NYSE / 标普500） |
| :--- | :--- | :--- | :--- | :--- |
| **实时行情与 60 日 K 线** | 腾讯报价（`[46]` PB / `[67][68]` 52W / `[72]` 股本）+ 大宗期货 + `fqkline` | 腾讯报价（`[58]` PB / `[69]` 股本）+ `fqkline` | 东财东证专线（`176.XXXX`）批量报价 + `250日/60日` 日线 | 腾讯美股报价（`[51]` PB / `[62][63]` 总股本·流通盘 / `[67]` 盘前盘后）+ `BTC`现货 + `usfqkline`（`.OQ/.N`） |
| **跨币种汇率桥接** | 原币 `CNY` + 境外高占比接入 `USD/CNY` 与 OCI | `HKD/CNY` & `USD/CNY` 实时折算防错位 | `100JPY/CNY` & `USD/JPY` 对比预算汇率 | 原币 `USD` 实时桥接 `USD/CNY`（支持顶栏 `$M / $亿 / ¥亿` 动态切换） |
| **股本与会计制式** | 总股本 & 差异化分红基数；CAS 附注排雷 | 扣除《月报表》库存股；Non-IFRS 穿透 | **`3月期`财年**标注；扣除自己株式；IFRS 商誉体检 | `10-Q/10-K` `Class A+B` 稀释股本 + 可转债 `Capped Call`；剥离 `15c3-3` 客户隔离金与 Non-GAAP 剔除坏账 |
| **官方一手披露直链** | 东财公告 PDF（`pdf.dfcfw.com` + `SHA-256`） | **港交所披露易（`hkexnews.hk`）**官方 PDF | **东京证交所 TDnet** 日英双语官方 PDF | **美国证监会 SEC EDGAR** 免Key官方 JSON/XBRL（`10-K/10-Q/8-K/DEF 14A`）+ 本机 `SHA-256` PDF |
| **`❖ 治理结构` 专版** | 实控人减持锚、回购非注销、超期预付暗哨、T+2 变动 | WVR 核查、回购 vs SBC、**14A 章关联暗哨**、SDI | 并购纪律、**总还原 vs 役员报酬**、**政策保有株卖出し** | **Dual-Class `10x` 表决权**、联创 `10b5-1` 减持 vs **独董 `Form 4 Code P` 现金抄底**、回购净缩股与国会监管法案 |
| **`◎ 筹码结构` 专版** | 股东户数 `gdrs`、日度两融、大宗交易、北向与公募 | 开曼信托去重、**港股通南向**、日度沽空、公募重仓 | 四阵营、**东证周度信用買残・売残**、**JPX 空头 `>0.5%`** | **标普500三巨头被动锁仓**、**FINRA 法定双周卖空残高与回补天数**、`13F/13G` 十大股东与 `ARKF/IAI` ETF 同配 |
| **交易时段自动守护** | `09:15–11:35` / `12:55–15:05` | `09:00–12:05` / `13:00–16:15` | 北京时间 `08:00–10:35` / `11:30–14:35` | **`America/New_York` `09:25–16:10 ET`**（自动夏冬令时 + 周六凌晨北京时间防休市误判） |

---

## 🏗 多市场统一工作台（Multi-Stock Hub）标准架构

当在同一看板中同时研究跨市场多支个股时，本规范采用**单端口原生 SPA 共享网关 + 同市场 `<slug>` 防碰撞模块 + 分标的物理隔离仓**设计（严禁 `<iframe>` 拼装导致内外排雷割裂）：

```text
data/
  hub_auth.sqlite3               # 全局共享管理员登录、CSRF 与局域网免登录只读安全开关
  stocks/
    02498.HK/                    # 港股独立数据仓（SQLite底稿、行情缓存、历史快照、披露易PDF）
    6479.T/                      # 日股独立数据仓（SQLite底稿、行情缓存、历史快照、TDnet PDF）
    603871.SH/                   # A股独立数据仓（SQLite底稿、冻结预测复盘、行情缓存、上交所PDF）
    HOOD/                        # 美股独立数据仓（SQLite底稿、零残差预测复盘、SEC EDGAR与Form 4缓存、10-K/10-Q PDF）
```

- **零第三方依赖**：后端纯 Python 标准库（`http.server` / `sqlite3` / `urllib.request` / `Decimal`，兼容 macOS 系统签名 `/usr/bin/python3` Python 3.9+），前端纯原生 HTML/CSS/JS + 深色原生 SVG 作战沙盘（支持地理走廊与 `5×` 战术放大镜）。
- **局域网免登录只读与隐私硬隔离**：支持 `--host 0.0.0.0` 同局域网手机/平板免密只读看盘，后端对一切未登录 `POST` 写接口硬拦截返回 `401`，并自动隐藏个人实盘持仓账本与敏感审计日志。

---

## 🚀 一键安装

```bash
git clone https://github.com/zhizhongxiaonus-sketch/stock-profit-monitor-skill.git
cd stock-profit-monitor-skill

# 1. 安装为 Antigravity 全局原生插件（默认，推荐）
./install.sh

# 2. 或安装到指定项目工作区的 .agents/skills/
./install.sh --target workspace /path/to/your-project

# 3. 也支持安装到 Claude Code / Codex / Antigravity 独立技能目录
./install.sh --target claude
./install.sh --target codex
./install.sh --target antigravity-skills
```

---

## 💬 激活示例提示词

- 「用 `stock-profit-monitor` 为 `HOOD`（Robinhood）搭建美股买方监控台，穿透 SEC 15c3-3 客户隔离金、Form 4 内部人买卖、倒推隐含 PS 与季报零残差复盘，并整合进现有多市场工作台」
- 「用 `stock-profit-monitor` 为 `603871.SH`（嘉友国际）搭建 A 股买方盈利、物理运量、倒推隐含 PE 与冻结预测复盘监控台，并整合进现有多市场工作台」
- 「用 `stock-profit-monitor` 为 `6479.T`（美蓓亚三美）搭建日股买方盈利、现金流、治理与筹码监控台，并整合进现有多市场工作台」
- 「用 `stock-profit-monitor` 为 `02498.HK`（速腾聚创）搭建一套港股买方盈利与筹码监控台」
- 「用 `jiayou-ui-design` 统一我这个 Web 看板的温润纸感深墨绿宽幅版面风格」

---

## 📜 永久升级日志（Append-Only）

每次迭代的触发背景、新增铁律、标杆校准对照与工程避坑均永久追加保存，绝不覆盖历史版本：
- 完整演进档案：[CHANGELOG.md](./CHANGELOG.md)（同时镜像同步至 [skills/stock-profit-monitor/references/CHANGELOG.md](./skills/stock-profit-monitor/references/CHANGELOG.md)）

---

## 🙏 致谢与开源协议

- 上游原项目：[hyfg1024-dot/stock-profit-monitor-skill](https://github.com/hyfg1024-dot/stock-profit-monitor-skill)
- 开源协议：[MIT License](./LICENSE)
