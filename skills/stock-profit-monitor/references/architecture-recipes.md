# 买方个股监控台 · 架构与代码配方参考（Architecture Recipes）

本文件提供经实战验证的零依赖数据抓取、局域网只读硬拦截及核心 CSS 布局片段，供新建或重塑个股监控台时直接参考。

---

## 1. 国内环境最稳的零依赖公开行情与公告接口组合（`app/market_feed.py`）

避免直连 Yahoo Finance（极易触发 `HTTP 429`）或高频并发抓取东财历史 K 线（易断连）。推荐全部使用 Python 标准库 `urllib.request` + `Decimal`，独立写入 `data/market_cache.json`：

1. **A 股 / 港股 / 美股实时行情（腾讯财经 `qt.gtimg.cn`）**
   - URL：`http://qt.gtimg.cn/q=sh603871,sh600007,hk01972`（GBK 解码，`~` 分隔字段：索引 `3` 现价、`32` 涨跌幅%、`39` PE-TTM、`45` 总市值亿元、`46` PB）。
2. **前复权 60 日日 K 线（腾讯财经 `web.ifzq.gtimg.cn`）**
   - URL：`https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=sh603871,day,,,60,qfq`（JSON 返回 `data[symbol]['qfqday']` 或 `['day']`，每项 `[date, open, close, high, low, vol]`）。
3. **大宗期货 / 宏观利率 / 外汇（新浪财经 + OpenER）**
   - 新浪接口必须携带请求头 `Referer: https://finance.sina.com.cn`：
     - 国内期货主连日线：`https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_=/InnerFuturesNewService.getDailyKLine?symbol=JM0`
     - 外盘期货/汇率快照：`http://hq.sinajs.cn/list=hf_CAD,fx_susdcny`
   - 多币种汇率 JSON（免 Key）：`https://open.er-api.com/v6/latest/USD`
4. **A 股上市公司中文官方公告直链（东方财富公告中心）**
   - URL：`https://np-anotice-stock.eastmoney.com/api/security/ann?sr=-1&page_size=25&page_index=1&ann_type=A&client_source=web&stock_list=603871`
   - 返回 `data.list`，每条含 `art_code`、`title`、`notice_date`；官方详情/PDF 直链为 `https://data.eastmoney.com/notices/detail/{stock_code}/{art_code}.html`。
   - 标题自动打标：匹配 `减持|立案|处罚|诉讼|亏损|下修|风险|延期|问询` → `risk`（红色）；匹配 `分红|派息|回购|增持|中标|投产|预增|特许` → `positive`（深绿）；其余 `neutral`。
5. **股东户数趋势、动态十大股东与全机构持仓发现（东方财富 F10 JSON，免 Key）**
   - URL：`https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/PageAjax?code=SH603871`（请求头带 `Referer: https://emweb.securities.eastmoney.com/`，建议 `_http_get` 空包自动重试 1 次），返回 `gdrs`（多季度 `HOLDER_TOTAL_NUM` 股东总户数、`TOTAL_NUM_RATIO` 环比变化%、`AVG_FREE_SHARES` 户均流通股）、`sdgd`（最新披露十大股东，含季中回购前十公告自动滚入）、`jjcg`（全部持仓基金与机构名单）与 `xsjj`（限售解禁排期）。
6. **季中主动监管与高频筹码通道（不等 90 天季报空窗期）**
   - **上交所 T+2 董监高二级市场增减持 & 实时在任名册**：`https://emweb.securities.eastmoney.com/PC_HSF10/CompanyManagement/PageAjax?code=SH603871`（解析 `gglb` 实时在任董监高与 `cgbd` 二级市场增减持流水）；
   - **上交所日度融资融券明细**：`https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_WEB_RZRQ_GGMX&columns=ALL&source=WEB&sortColumns=date&sortTypes=-1&pageNumber=1&pageSize=15&filter=(scode%3D%22603871%22)`（盯融资余额占流通比与单日净买入）；
   - **上交所大宗交易折溢价与席位**：`https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_DATA_BLOCKTRADE&columns=TRADE_DATE,CLOSE_PRICE,DEAL_PRICE,PREMIUM_RATIO,DEAL_VOLUME,DEAL_AMT,BUYER_NAME,SELLER_NAME&sortColumns=TRADE_DATE&sortTypes=-1&pageNumber=1&pageSize=10&filter=(SECURITY_CODE%3D%22603871%22)`（盯机构/战投有无场外折价甩卖）。
7. **在榜公募基金实时规模（赎回/清盘监控）与跨股前十大重仓（天天基金接口）**
   - 规模与现任经理：`https://fund.eastmoney.com/pingzhongdata/{fund_code}.js`（用 `JSONDecoder().raw_decode` 解析 `Data_fluctuationScale` 与 `Data_currentFundManager`）；
   - 最新季报跨股前十大重仓：`https://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code={fund_code}&topline=6`（请求头带 `Referer: https://fund.eastmoney.com/`），用于甄别基金增减持属“基民赎回被动操作”还是“产业链共振主动重仓”。
8. **快慢双通道刷新与分通道时效配方（`refresh_fast_quotes` + `market-daemon`）**
   - **快通道 `refresh_fast_quotes(data_dir)`（`<0.5s`）**：仅调用 `fetch_tencent_quotes()` + `fetch_sina_realtime()`，原地合并更新现有 `market_cache.json` 的 `stock` / `peers` / `commodities` / `fast_quote_at` 与当日走势末点，**不动**慢通道字段（`announcements` / `shareholder_research` / `chip_flows` / `fund_profiles`）；
   - **守护线程解耦**：在 `app/server.py` 独立启动 `market-daemon` 线程（每 60 秒轮询，绝不塞进 `scheduler_tick()`，保证单元测试纯离线秒跑）：工作日 `09:15–11:35` 与 `12:55–15:05` 每 **2 分钟**触发快通道；交易时段每 **45 分钟** / 盘后每 **4 小时**触发慢通道 `refresh_market_cache()`（带 30 分钟失败退避）；
   - **接口与前端**：`POST /api/market/refresh` 支持 `{"mode":"fast"}`；前端打开页面若盘中 `fast_quote_at` 超 2 分钟静默触发快刷，若全源 `updated_at` 超 30 分钟静默触发全刷。
   - **分通道诚实时效**：`channels_meta[key] = {'last_ok_at', 'attempt_at', 'stale', 'error'}`，单路失败保留上次成功时间并标黄；并按交易日去重追加保存至 `data/market_history.jsonl`。

---

## 2. 局域网免登录只读分享 + 后端硬死锁配方（`app/server.py`）

```python
import ipaddress
from urllib.parse import urlparse

def _is_private_ip(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(str(addr).strip('[]'))
    except ValueError:
        return False
    return bool(ip.is_loopback or (ip.version == 4 and ip.is_private and not ip.is_link_local))

# 1. Host / Origin 校验：当 --host 0.0.0.0 时仅放行本机与 RFC1918 私网 IP，防 DNS Rebinding 与跨站攻击
def is_allowed_host(bind_host: str, port: int, host_header: str) -> bool:
    if host_header in {f'127.0.0.1:{port}', f'localhost:{port}', f'[::1]:{port}'}:
        return True
    if bind_host != '0.0.0.0' or not host_header:
        return False
    h, sep, p = host_header.rpartition(':')
    return bool(sep and p == str(port) and _is_private_ip(h))

# 2. 鉴权门卫：所有 write=True (POST) 请求必须具备真实登录 Cookie + CSRF，访客一律 401！
def authenticate(self, write=False):
    tok = self.token()
    if tok:
        try:
            session = self.service.session(tok)
            if write and not hmac.compare_digest(self.headers.get('X-CSRF-Token', ''), session['csrf']):
                raise AppError('CSRF校验失败', 403)
            return session
        except AppError:
            if write:
                raise
    if not write and self.service.lan_guest_enabled() and _is_private_ip(self.client_address[0]):
        return {'user': {'id': 'lan-guest', 'username': '局域网只读访客', 'role': 'viewer', 'guest': True}, 'csrf': '', 'guest': True}
    raise AppError('请先登录', 401)
```

同时确保：
- `GET /api/state` 对非 `admin` 角色严格返回 `users: []`, `audit: []`, `backups: []`；
- `POST /api/market/refresh` 等动作接口同样校验 `WRITE_ROLES`；
- 前端检测到 `UI.user.guest === true` 时隐藏「后台工具」导航组与全部写操作按钮，并在右上角展示「管理员登录」按钮。

---

## 3. 1:1 宽幅典雅版面核心 CSS 骨架（`app/static/style.css`）

```css
:root {
  --ink: #183b32; --ink-dark: #102e27; --paper: #f5f4ee; --card: #fffefa;
  --line: #dfe3d9; --text: #273c34; --muted: #738078; --gold: #b58a45;
  --soft: #edf1e8; --warn: #8b6228; --danger: #a03d36;
  --radius: 12px; --shadow: 0 8px 30px #173e3508;
  font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  font-size: 15px; line-height: 1.6; color: var(--text); background: var(--paper);
}
.app-shell { display: grid; grid-template-columns: 230px minmax(0, 1fr); min-height: 100vh; }
.topbar { height: 76px; border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: space-between; padding: 0 34px; background: #fffefaab; gap: 12px; }
.main-content { padding: 30px 34px 48px; max-width: 1680px; width: 100%; margin: 0 auto; }
.grid-2 { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr); gap: 20px; margin-bottom: 20px; }
.grid-even { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.panel { background: var(--card); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); min-width: 0; margin-bottom: 20px; overflow: hidden; }
.grid-2 > .panel { margin-bottom: 0; }
.panel-head { padding: 17px 20px; border-bottom: 1px solid var(--line); display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.stock-hero { background: linear-gradient(135deg, #15362e 0%, #1f4b3f 100%); color: #f3f6f1; border-radius: 14px; padding: 22px 24px 18px; margin-bottom: 20px; box-shadow: 0 12px 32px #102e2724; border: 1px solid #285b4c; }
.stock-hero-top { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1.4fr) minmax(0, 1fr); gap: 18px; align-items: center; }
.hero-track { background: linear-gradient(90deg, #4c8c63 0%, #83a87b 35%, #d3b778 65%, #cf7f6c 100%); border-color: #ffffff29; height: 9px; }
.peer-strip { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-top: 10px; }
.sandtable-stage { display: grid; grid-template-columns: minmax(0, 1.72fr) minmax(320px, 1fr); gap: 14px; align-items: start; }
@media (min-width: 1600px) {
  .app-shell { grid-template-columns: 250px minmax(0, 1fr); }
  .topbar { padding: 0 45px; }
  .main-content { padding-left: 45px; padding-right: 45px; }
}
@media (max-width: 1180px) {
  .grid-2, .stock-hero-top, .sandtable-stage { grid-template-columns: minmax(0, 1fr); }
}
```
