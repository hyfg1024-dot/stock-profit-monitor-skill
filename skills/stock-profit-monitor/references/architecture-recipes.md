# 买方个股监控台 · 架构与代码配方参考（Architecture Recipes v2.8 · 四市场物理深度 & 反乐观全闭环版）

本文件提供经实战真机验证的 **A 股、港股、日股（TSE）与美股（NASDAQ / NYSE）零依赖公开数据抓取**、美国证监会 SEC EDGAR 官方 JSON/XBRL/Form 4 XML 直连、跨币种汇率与 BTC/大宗商品高频温度计桥接、反乐观三情景与倒推隐含估值校准、多股同市场命名防碰撞存储、冻结预测零残差复盘、局域网只读隐私硬拦截及核心部署配方。

---

## 1. 国内环境最稳的零依赖公开行情与监管披露接口组合（纯标准库 `urllib.request`）

严禁直连美版 Yahoo Finance API（极易 `HTTP 429`）或在国内 TLS 握手超时的 Stooq，以及返回 `405/403` 的 Kabutan/IRBank。以下接口全部经本机实测秒级响应：

### 1.1 实时股票报价：A股 / 港股 / 美股（腾讯 `qt.gtimg.cn`）+ 日股（东财东证专线 `MktNum=176`）
- **A 股 / 港股 / 美股（`http://qt.gtimg.cn/q=sh603871,hk02498,usHSAI`）**：
  - **严格注意三市场字段索引差异（高频踩坑点！）**：
    - **A 股**：`PB` 在 **`[46]`**；**`[48]` 是跌停价（绝非 52 周低点！）**；**52 周最高在 `[67]`、52 周最低在 `[68]`、总股本在 `[72]`**；
    - **港股**：`[46]` 是英文名，**港股 `PB` 在 `[58]`、已发行股数（不含库存股）在 `[69]`**；
    - **美股（如 `usHOOD,usIBKR,usSCHW,usCOIN`）**：`[2]` 为带交易所后缀代码（纳斯达克 `HOOD.OQ` / 纽交所 `SCHW.N`），`[35]` 为币种 `USD`，**`[47]` 为 TTM EPS、`[48]/[49]` 为 52 周最高/最低价、`PB` 在 `[51]`、总股本（Class A + Class B）在 `[62]`、流通股本（Class A Float）在 `[63]`、盘前/盘后实时价在 `[67]`**！（*避坑*：东财美股 `push2.eastmoney.com` `105.XXX` 在国内环境极易被服务端主动断开连接，美股实时报价与同业批量比价统一采用腾讯 `qt.gtimg.cn/q=usHOOD,...`，`<0.2s` 极速稳定！）
- **日股批量实时报价（东方财富东京证券交易所专线 `MktNum=176`，`<0.25s`）**：
  - **URL**（务必携带请求头 `Referer: https://quote.eastmoney.com/`）：
    `https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2&secids=176.6479,176.6594,176.6981,176.6762,176.6481,176.6861,176.6723&fields=f12,f14,f2,f3,f4,f9,f15,f16,f17,f18,f20,f23`
  - **字段映射**：`f12` 四位日股代码（如 `6479`）、`f14` 中文名称（`美蓓亚三美`）、`f2` 最新日元现价（`JPY`）、`f3` 涨跌幅%、`f4` 涨跌额、`f9` 动态 PE、`f15` 最高、`f16` 最低、`f17` 今开、`f18` 昨收、`f20` 总市值（日元）、`f23` PB。
  - *注意*：单股接口 `api/qt/stock/get` 易断连，务必统一使用批量接口 `ulist.np/get`（同时拉取主股 + 6 支日股同业对标）！若极端网络波动，可用 `https://finance.yahoo.co.jp/quote/6479.T` 静态 HTML 作为备援。

### 1.2 前复权 60 日日 K 线（A/港股腾讯 `fqkline` + 美股腾讯 `usfqkline` + 日股东财 `push2his`）
- **A 股 / 港股**：`https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=hk02498,day,,,60,qfq`（兼容读取 `qfqday` 或 `day`）。
- **美股（⚠️ 专用路径与交易所后缀避坑！）**：
  - **URL**：`https://web.ifzq.gtimg.cn/appstock/app/usfqkline/get?param=usHOOD.OQ,day,,,60,qfq`
  - *高频踩坑点*：① 路径必须用 **`usfqkline/get`**（而非 `fqkline/get`）；② 标的参数必须带交易所后缀（纳斯达克 `.OQ`、纽交所 `.N`、美交所 `.AM`，可直接取自腾讯实时报价第 `[2]` 字段 `HOOD.OQ`）！
- **日股（东证前复权日 K 线）**：
  - **URL**（带 `Referer: https://quote.eastmoney.com/`）：
    `https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=176.6479&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56&klt=101&fqt=1&lmt=60&end=20500101`
  - `data['klines']` 每项为 `"YYYY-MM-DD,open,close,high,low,vol"` 字符串；同时可从近 250 日 K 线计算精确 52 周最高/最低价。

### 1.3 实时跨币种汇率与国内大宗期货桥接（港元 · 日元 · 美元 · 人民币 · 焦煤等）
- **新浪实时外汇（带 `Referer: https://finance.sina.com.cn`）**：
  `http://hq.sinajs.cn/list=fx_shkdcny,fx_susdcny,fx_sjpycny,fx_susdjpy`
  - `fx_shkdcny`：`1 HKD -> CNY`（如 `0.8515`）；
  - `fx_sjpycny`：`1 JPY -> CNY`（如 `0.041513`，即每 `100 日元 ≈ 4.1513 人民币`）；
  - `fx_susdjpy`：`1 USD -> JPY`（如 `160.35`，用于对比日企官方下半期汇率假设 `USD/JPY 155`）。
- **新浪国内大宗商品期货主力连续（带 `Referer: https://finance.sina.com.cn`）**：
  `http://hq.sinajs.cn/list=nf_JM0`（大商所焦煤主力连续，用于煤炭/跨境物流标的外部高频景气温度计；同类可替换 `nf_J0` 焦炭、`nf_CU0` 沪铜等；返回逗号分隔串，`[8]` 为最新价、`[10]`/`[5]` 为昨结算价，用于实时计算涨跌幅）。
- **免 Key JSON 汇率与加密货币现货温度计**：`https://open.er-api.com/v6/latest/JPY` / `HKD`；美股加密关联券商/金融科技股（如 `HOOD` / `COIN`）高频温度计直连 Coinbase 免 Key 公共现货接口 `https://api.coinbase.com/v2/prices/BTC-USD/spot` 与 `ETH-USD/spot`（`<0.3s`），并以腾讯 `usIBIT`（贝莱德比特币 ETF）及 `usTLT`（20年+美债 ETF）作为零依赖备援。

### 1.4 三市场一手官方公告 PDF 直链
- **A 股**：东财公告中心 `https://np-anotice-stock.eastmoney.com/api/security/ann?sr=-1&page_size=20&page_index=1&ann_type=A&client_source=web&stock_list=603871` → 取 `art_code` 拼出官方 PDF CDN 直链 **`https://pdf.dfcfw.com/pdf/H2_{art_code}_1.pdf`**（可直接一键下载留证并做 `SHA-256` 锁库）。
- **港股**：港交所披露易官方直连 `www1.hkexnews.hk/search/titleSearchServlet.do?...&stockId={stock_id}&lang=zh`（拼接 `https://www1.hkexnews.hk{FILE_LINK}` 直达官方繁体中文 PDF）。
- **日股（东证 TDnet 适时开示官方 PDF 直链 + 公司官网 IR 双源）**：
  1. **东证 TDnet 实时披露与官方 PDF 直链**（Yahoo!ファイナンス适时开示页，免登录静态 HTML 直含 PDF CDN 地址）：
     `https://finance.yahoo.co.jp/quote/6479.T/disclosure`
     正则提取 `<a href="(https://finance-frontend-pc-dist\.west\.edge\.storage-yahoo\.jp/disclosure/\d+/[A-Za-z0-9]+\.pdf)"[^>]*>(.*?)</a>` 及对应披露日期，涵盖日英双语《決算短信》《自己株式の取得状況》《株式の売出し / 売出価格決定》等全部东证一手 PDF！
  2. **公司官网 IR 新闻流**：如 `https://www.minebeamitsumi.com/corp/investors/` 或英文 IR 页提取最新官方简报与演示材料 PDF。
- **中日英三语公告情绪自动打标**：
  - `减持|減持|配售|売出し|下方修正|減損|訴訟|诉讼|警告|风险|風險|贷款|貸款|終止|终止` → `risk`；
  - `分红|派息|増配|配当|回购|購回|自己株式の取得|自己株式消却|上方修正|増益|過去最高|中标|激励|決算短信|業績` → `positive`。

### 1.5 A 股专属治理与季中高频筹码通道（全实机验证零依赖）
1. **股东户数、十大股东与机构持仓（`emweb` PC_HSF10）**：
   - `https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/PageAjax?code=SH603871`（直出 `gdrs` 股东户数与户均持股、`sdgd` / `sdltgd` 十大股东、`jjcg` / `jgcc` 基金与机构持仓）。
2. **董监高名单、薪酬与 T+2 增减持变动**：
   - `https://emweb.securities.eastmoney.com/PC_HSF10/CompanyManagement/PageAjax?code=SH603871`（直出 `gglb` 董监高名单薪酬与 `cgbd` 高管股份增减持暗哨）。
3. **日度两融余额与融资净买入（⚠️ 表名易错点！）**：
   - `https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_WEB_RZRQ_GGMX&columns=ALL&pageNumber=1&pageSize=30&sortColumns=DATE&sortTypes=-1&filter=(SCODE="603871")`
   - *注意*：正确表名为 **`RPTA_WEB_RZRQ_GGMX`**（含字母 `A`），误写成 `RPT_WEB_RZRQ_GGMX` 会返回空结果！
4. **大宗交易、历年分红、滚动十大股东与北向沪深股通**：
   - `datacenter-web.eastmoney.com/api/data/v1/get` 分别查 `reportName=RPT_DATA_BLOCKTRADE`（大宗交易）、`RPT_SHAREBONUS_DET`（分红送转）、`RPT_MUTUAL_HOLDSTOCKNORTH_STA`（北向持股）；滚动十大股东查 `datacenter.eastmoney.com/securities/api/data/v1/get?reportName=RPT_F10_EH_HOLDERS`。
5. **公募重仓跨股同配透视（天天基金 `jjcc`）**：
   - `http://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code=<fund_code>&topline=10&year=&month=`（携带 `Referer: http://fundf10.eastmoney.com/`），解析重仓股占净值比，辨识主力公募基金经理的行业持仓风格与调仓意图。

### 1.6 日股专属治理与季中高频筹码通道（对等港股 SDI / 港股通 / 沽空）
1. **东证周度信用取引残高（`東証信用買残 / 売残 / 信用倍率`）**：
   - **URL**：`https://finance.yahoo.co.jp/quote/6479.T/margin`（静态 `<table>` 直出最近数周数据：`[日付, 売残, 買残, 売残増減, 買残増減, 信用倍率]`）。
   - **买方信号判读**：常态下蓝筹制造业信用买残远大于卖残（信用倍率 `10x–70x`）；当公司公告「政策保有株売出し（老股配售）」定价窗口期时，套利对冲资金借券做空锁定配售价差，会导致 **`信用売残` 单周暴增、信用倍率骤降至 `1x–2x`**，而在交割日（受渡日）后迅速平仓恢复常态！
2. **JPX 法定机关投资者空売り残高（`>0.5%` 强制报告与平仓追踪）**：
   - **URL**：`https://karauri.net/6479/`（解析 JPX 每日法定空头报告汇总表：`[計算日, 空売り者(外资投行名), 残高割合%, 増減率, 残高数量(株), 増減量, 備考]`）。
   - **买方信号判读**：重点识别外资投行（如 Morgan Stanley MUFG、Barclays、Goldman Sachs）是在持续加空，还是在事件定价后大幅减空触发 **`報告義務消失`（降至 `<0.5%` 法定披露线以下，代表空头回补完毕）**！

### 1.7 美股（SEC EDGAR / NASDAQ / NYSE）专属官方财报、治理与筹码通道（100% 免 Key 官方标准库直连）
1. **美国证监会 SEC EDGAR 官方实时披露流（`10-K / 10-Q / 8-K / DEF 14A / SC 13G / Form 144`）**：
   - **URL**：`https://data.sec.gov/submissions/CIK{10位补零CIK}.json`（例如 Robinhood 为 `CIK0001783879.json`，宿敌 Coinbase 为 `CIK0001679788.json`）。
   - **强制请求头避坑（⚠️ 否则必返 `HTTP 403`！）**：SEC 官方规范强制要求携带声明式 `User-Agent: AppName/Version (contact@email.com)` 及 `Accept-Encoding: identity`，绝对禁止使用默认 `Python-urllib` 或空 UA！
   - **拼接一手原件直链**：去横杠 `acc_nodash = accessionNumber.replace("-", "")` → `https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_nodash}/{primaryDocument}`；可用本机无头 Chrome `--headless=new --print-to-pdf` 将核心 `10-K / 10-Q / DEF 14A / 8-K / Form 4` 固化为本地 PDF 并做 `SHA-256` 锁库。
2. **SEC EDGAR 官方 US GAAP XBRL 全量财务事实库**：
   - **URL**：`https://data.sec.gov/api/xbrl/companyfacts/CIK0001783879.json`（零误差直取历年/历季 `Revenues`、`NetIncomeLoss`、`AllocatedShareBasedCompensationExpense`、`CashAndSecuritiesSegregatedUnderFederalAndOtherRegulations`、`ConvertibleDebtNoncurrent` 等官方审计科目）。
3. **SEC Form 4 董事与高管 T+2 内部人交易 XML 实时解析器（标准库 `xml.etree.ElementTree`）**：
   - **避坑要点**：`submissions` 返回的 `primaryDocument` 常带样式前缀 `xslF345X06/wk-form4_xxx.xml`，抓取原始 XML 时须取 `doc.split("/")[-1]` 剥离 `xslF345X06/` 目录前缀，并校验 `<issuerTradingSymbol>HOOD</issuerTradingSymbol>`（排除公司作为大股东申报参股基金的 Form 4）！
   - **买方信号判读**：重点区分 **`Code P`（公开市场自掏真金白银买入，极强抄底铁底信号，如独董 Micky Malka `$62.35` 买 `$1,500万`）**、**`Code C+S`（双层股权创始人 10 票 Class B 转 1 票 Class A 按 `10b5-1` 计划减持）** 与 **`Code M/F`（员工 RSU 归属自动卖股代扣个税，中性非看空）**。
4. **美股金融/券商股资产负债表与 Non-GAAP 排雷铁律**：
   - 必须从现金流量表期末现金中 **100% 剥离 SEC Rule `15c3-3` 客户法定隔离资金（Segregated Cash & Securities）**，并扣除零息可转债本金与券商子公司法定最低监管净资本（Minimum Net Capital）；
   - 严查管理层 `Adjusted EBITDA / Adjusted OpEx` 是否剔除了高速增长的 **信用卡/融资信用损失拨备（Provision for Credit Losses）**，以及资产端是否挂有大额分年冲减收入的 **递延客户入金匹配补贴（Deferred Customer Match Incentives）**。

---

## 2. 四市场交易时段判定（含美东夏/冬令时与周六凌晨防误判）与多股模块化守护架构

```python
from zoneinfo import ZoneInfo
NY_TZ = ZoneInfo("America/New_York")

def is_trading_session(now_dt, market: str = "HK") -> bool:
    """Market-aware trading session check (US EST/EDT DST-aware vs HKEX vs TSE Japan vs A-share)."""
    mkt = market.upper()
    if mkt == "US":
        # ⚠️ 必须在判断北京时间 weekday >= 5 之前先转换至美东时区！
        # 否则美东周五下午收盘段（对应北京时间周六 00:00-05:10）会被误判为周末休市！
        et = now_dt.astimezone(NY_TZ)
        return (et.weekday() < 5) and (925 <= et.hour * 100 + et.minute <= 1610)
    now_cn = now_dt.astimezone(CN_TZ)
    if now_cn.weekday() >= 5:
        return False
    hm = now_cn.hour * 100 + now_cn.minute
    if mkt == "HK":
        return (900 <= hm <= 1205) or (1300 <= hm <= 1615)
    if mkt == "JP":
        return (800 <= hm <= 1035) or (1130 <= hm <= 1435)
    return (915 <= hm <= 1135) or (1255 <= hm <= 1505)
```

### 多市场统一工作台物理隔离与防碰撞架构（v2.7 强制标准）
```text
app/
  stocks/                        # 各股独立插件注册，同市场多股严禁共用通用文件名！
  jy_seed_data.py                # 603871.SH 嘉友国际专属底稿（绝不叫 cn_seed_data.py）
  jy_market_feed.py              # 603871.SH 嘉友国际专属行情与筹码抓取
  sanhua_seed_data.py            # 同市场另一支 A 股（如 002050.SZ）独立前缀，彻底杜绝并发覆盖
data/
  hub_auth.sqlite3               # 全局共享管理员账号、会话 Cookie、CSRF 与局域网免登录只读开关
  stocks/
    02498.HK/
      monitor.sqlite3            # 速腾聚创独立财务事实表、SOTP 参数、周录防抖与晨报
      market_cache.json          # 港股快慢双通道缓存
      market_history.jsonl       # 港股日度历史沉淀
      filings/*.pdf              # 港交所披露易官方 PDF 原件
    6479.T/
      monitor.sqlite3            # 美蓓亚三美独立财务事实表、事业部 EV/OP SOTP 参数、周录与晨报
      market_cache.json          # 日股快慢双通道缓存（东证行情+日元汇率+TDnet+信用残+JPX机构空头）
      market_history.jsonl       # 日股日度历史沉淀
      filings/*.pdf              # 东证 TDnet 決算短信/補足資料/売出し公告 PDF 原件
    603871.SH/
      monitor.sqlite3            # 嘉友国际独立财务事实表、贴现SOTP、冻结预测复盘、周录与晨报
      market_cache.json          # A股快慢双通道缓存（腾讯报价+大商所JM0+东财公告+两融+户数）
      market_history.jsonl       # A股日度历史沉淀
      filings/*.pdf              # 上交所一手财报与公告 PDF 原件（带 SHA-256 指纹）
```
- **同市场多股防碰撞三原则**：
  1. **后端专属 `<stock_slug>` 前缀**：同市场接入第 2 支个股起，一律用标的简拼命名（如 `jy_`、`sanhua_`、`maotai_`），严禁使用 `cn_seed_data.py` / `hk_seed_data.py` 等泛化模块名；
  2. **前端精确标的路由**：渲染个股专属模块时一律判断 `UI.state.active_stock === "603871.SH"`，严禁按 `market === "A"` 粗粒度分流；同时严禁用 `<iframe>` 嵌套拼装多股外壳，所有高优先级排雷与 PDF 证据必须在当前原生 SPA 内闭环；
  3. **单测非排他断言**：校验 `/api/stocks` 注册表时使用 `self.assertIn("603871.SH", ids)` 成员包含断言，避免同仓库并行新增标的互相打断单测。

---

## 3. 严苛买方三情景 SOTP、倒推隐含估值与零残差复盘配方（v2.7 融合升级）

1. **隐含单价与二级物理效应校验**：
   - `implied_asp = segment_revenue / segment_units`，预测期 ASP 不得无故高于最近两季真实隐含均价；
   - 物理工艺切换须做二级吨位对冲测算（如矿山冶炼厂投产将精矿变粗铜导致出境货重 `-46.6%`，但衍生硫酸返程运量 `+47.5 万吨/年`），并建立单车/单线月周转弹性模型。
2. **损益与附注二次穿透公式**：
   - 硬科技成长股：`core_operating_profit = underlying_gross_profit - (rd_exp + sm_exp + ga_exp)`（剥离 `FVTPL` 理财/参股公允价值浮盈与政府补助）；
   - 盈利蓝筹/跨境物流/日股复合体：`core_net_profit = parent_net_profit - (non_op_fvtpl_gain + non_core_fx_gain) * (1 - effective_tax_rate)`，同步输出 `core_pe = price / (core_net_profit / shares_excl_treasury)`；
   - 附注暗哨强制台账化：超 1 年预付款余额与占比、归入应付债券的明股实债/可回售优先股、外币折算 OCI 累计损益、已宣告未派发应付股利。
3. **远期贴现、总部等倍扣减与动态净现金双扣减**：
   - 总部未分配费用倍数 `hq_mult` 对齐正向业务分部加权倍数 `sum(seg_ev) / sum(seg_op)`；
   - 远期公允价值贴现：`present_fair_px = forward_fair_px / ((1 + ke) ** discount_years)`（`ke` 取 `8%–10%`）；
   - 未盈利标的：`usable_net_cash = max(0, broad_net_cash - forward_12m_cash_burn) * haircut_ratio`（`haircut_ratio` 取 `0.50–0.70`）；
   - 盈利高分红/资本开支扩张标的：`usable_net_cash = max(0, net_cash - declared_dividends - committed_12m_capex) * haircut_ratio`。
4. **倒推隐含成长倍数（Reverse-Implied Valuation）+ 5 年历史分位**：
   - `implied_growth_mcap = current_mcap - mature_segment_np * conservative_mature_pe`
   - `implied_growth_pe = implied_growth_mcap / growth_segment_forward_np`（例：扣除中蒙成熟盘 `8.5x PE` 后，反推现价仅隐含非洲成长业务 `12.14x 2027E` / `8.96x 2028E` PE）；
   - 同步计算 `PE(TTM)` 与股息率近 5 年历史分位（`5Y Percentile`），并输出 **`5×5` 核心利润 × 倍数敏感性矩阵** 及 **3–4 项行业专属黑天鹅单因子/戴维斯双杀压力测试**。
5. **三情景期望价值**：`expected_px = p_bear * bear_px + p_base * audited_base_px + p_bull * bull_px`（满足 `p_bear + p_base + p_bull == 1.0`）。
6. **不可变盈利预测冻结快照 & 季报零残差复盘（Forecast-vs-Actual Reconciliation）**：
   - 全流程金额计算使用 Python `Decimal` 杜绝浮点漂移；
   - 季报披露前冻结 `forecast_snapshot`（记录版本时间戳、`SHA-256` 指纹及审核态 `agent_checked` vs `human_approved`）；
   - 季报披露后逐科目输出归因桥：`revenue_delta -> gp_delta -> opex_delta -> fx_nonop_delta -> tax_minority_delta -> np_delta`，并强制断言 **`unexplained_residual == Decimal("0")`**。
7. **局域网只读隐私硬隔离（管理员实盘账本保护）**：
   - 当 `/api/state` 检测到未登录局域网只读访问时，后端除对所有 `POST` 写路由硬返回 `401` 外，必须剥离 `personal_position`（实盘成本、持仓股数、分批止盈与 `-20%` 复核计划）及敏感操作审计日志，严禁仅靠前端 CSS 隐藏！

---

## 4. macOS `LaunchAgent` 部署避坑铁律（Desktop 目录 TCC 权限）
- 若工作目录位于 `~/Desktop/...`，macOS `launchd` 直接执行未 Apple 系统签名的第三方二进制（如 `~/.local/bin/python3` uv Python）会触发 TCC 静默挂起。
- **标准解法**：`LaunchAgent` 调用 `/bin/zsh run-server.zsh` 守护脚本，默认优先使用 Apple 系统签名 `/usr/bin/python3`（注意保持代码兼容 Python 3.9：`from __future__ import annotations`，避免运行期 `match/case` 或 `isinstance(x, a | b)`），并用 `/usr/bin/python3 -m unittest` 双重校验单测通过！

---

## 9. 四维市场舆情、卖方研报一致预期与单对象容错隔离配方（`v2.9.0`）

针对传统大券商自有 App 留言区封闭于私有客户端且水帖居多的现实边界，采用**零登录公开 Web 接口 + 过滤水帖 + 人工深度专栏投喂**组合拳（严禁破解滑块/验证码，且社区讨论绝不混入 SQLite 财报事实库）：

1. **头部券商卖方研报与一致预期直连（东方财富研报中心，纯 JSON 免 Key）**
   - URL：`https://reportapi.eastmoney.com/report/list?industryCode=*&pageSize=15&industry=*&rating=&ratingChange=&beginTime=2025-01-01&endTime=2027-12-31&pageNo=1&fields=&qType=0&orgCode=&code={stock_code}&rcode=`（请求头 `Referer: https://data.eastmoney.com/`）
   - 核心字段：`publishDate`、`orgSName`（券商名）、`emRatingName`（评级）、`title`、`researcher`、`predictThisYearEps`、`predictNextYearEps`、`predictNextTwoYearEps`、`infoCode`（原文直链 `https://data.eastmoney.com/report/zw_stock.jshtml?infocode={infoCode}`）。
   - 按“当年每家券商仅取最新一篇”去重求平均 `EPS × 总股本`，即得客观**卖方一致归母净利预期**，直接与买方反乐观模型对比预期差。
2. **东财股吧近 7 日散户拥挤度温度计与实质热议过滤（公开免登录）**
   - URL：`https://guba.eastmoney.com/list,{stock_code},f.html`（请求头 `Referer: https://guba.eastmoney.com/`），正则提取内嵌 JSON `var article_list = ({.*?});` 的 `re` 列表（单页 80 条）。
   - **去噪规则**：剔除 `post_type == 1` 或作者含 `资讯` 的系统机器人帖；将 `<9` 字或含 `主力/洗盘/狗庄/垃圾股/涨停/跌停/拉升/出货/砸盘` 的纯情绪水帖标记为 `is_noise`。
   - **拥挤度温度计（反人性信号）**：统计近 7 日真实散户帖数、日均发帖量与均帖阅读量——日均 `<10` 且均阅 `<450` 为 **`L1 清冷潜伏期`**，`10–25` 为 **`L2 温和关注`**，`>=25` 或均阅 `>=1200` 为 **`L3 沸腾过热警报`**；实质讨论按 `comments * 15 + clicks` 排序展示直链 `https://guba.eastmoney.com/news,{stock_code},{post_id}.html`。
3. **雪球深度专栏与管理层原话「投喂归档 + 财报真伪裁决」**
   - 不对雪球/互动平台做高频强爬；后台支持管理员通过弹窗粘贴 `URL + 标题 + 核心要点` 存入 `settings.governance_watch.custom_notes`（校验仅允许 `https://` / `http://`），并与本机财报原件交叉核验标注裁决意见。
4. **批量循环子通道单对象容错隔离（防单只 SSL 超时拖垮整组标黄）**
   - 如 `fetch_fund_cross_profiles()` 需循环拉取多只公募基金多个端点，必须为每只标的独立包裹 `try/except`，并将超时/重试放宽至 `timeout=12, retries=3`；仅当整组全部失败（`not profiles and last_exc`）时才抛出异常标黄，彻底消除晚间偶发 SSL 握手抖动引发的假告警。

