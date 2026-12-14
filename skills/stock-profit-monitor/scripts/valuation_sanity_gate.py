#!/usr/bin/env python3
"""
stock-profit-monitor v2.9.1 — 独立机器估值与一手原件硬门禁裁判 (Valuation Sanity Gate)

设计目标：
不依赖大模型“自觉遵守提示词”，在交付或升级任何个股监控台前作为独立机器裁判运行。
以下 5 道硬门禁任一不通过即返回 EXIT 1（红灯阻断交付）：
  G1. 一手官方 PDF 原件落盘锁库校验（data/ 或 research/ 下 >= 3 份真实 %PDF- 原件且 >=15KB）
  G2. 水位尺严格单调性 + 反伪股息铁底 + 高分位反“熊底高于现价/乱喊击球区”死锁
  G3. 上一完整财年（如 2025FY）同口径历史真值回测对账门禁（模型模拟净利 vs 年报实绩误差 <= ±8%）
  G4. 隐含整体 PE 防“税前永续漏税虚高” & 强周期股防“峰值利润 × 峰值 PE 戴维斯双击吹票”门禁
  G5. 季报截止日至今“期后已派分红扣减 + 财务公司存款占比折价” & 周期股“今日实盘即期 PE”双轨披露门禁

纯 Python 3.9+ 标准库实现，零第三方依赖，同时兼容 Python JSON API 服务与 Next.js SSR 页面。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


SKIP_DIRS = {".git", "node_modules", ".next", "__pycache__", "backups", ".venv", "venv"}


def scan_official_pdfs(project_dir: Path) -> list[dict[str, Any]]:
    pdfs: list[dict[str, Any]] = []
    for sub in ("data", "research"):
        root = project_dir / sub
        if not root.exists():
            continue
        for p in sorted(root.rglob("*.pdf")):
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            try:
                st = p.stat()
                if st.st_size < 15_000:
                    continue
                with p.open("rb") as fh:
                    head = fh.read(16)
                    if b"%PDF-" not in head:
                        continue
                    h = hashlib.sha256()
                    fh.seek(0)
                    while True:
                        chunk = fh.read(65536)
                        if not chunk:
                            break
                        h.update(chunk)
                pdfs.append(
                    {
                        "path": str(p.relative_to(project_dir)),
                        "size_kb": round(st.st_size / 1024.0, 1),
                        "sha256_16": h.hexdigest()[:16],
                    }
                )
            except OSError:
                continue
    return pdfs


def _http_get_local(url: str, timeout: float = 6.0) -> tuple[str, str]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(url, headers={"User-Agent": "ValuationSanityGate/2.9.1"})
    with opener.open(req, timeout=timeout) as resp:
        ctype = resp.headers.get("Content-Type", "")
        body = resp.read().decode("utf-8", errors="replace")
        return ctype, body


def _num(v: Any, default: float | None = None) -> float | None:
    if v is None or v == "" or v == "--":
        return default
    try:
        return float(str(v).replace(",", "").replace("¥", "").replace("$", "").strip())
    except (ValueError, TypeError):
        return default


def _extract_from_api_state(state: dict[str, Any]) -> dict[str, Any]:
    """从标准 /api/state 或 /api/cockpit JSON 提取统一审计字段。"""
    out: dict[str, Any] = {}
    q = state.get("quote") or (state.get("market") or {}).get("stock") or {}
    m = state.get("model") or {}
    sc = m.get("scenarios") or {}
    nc = m.get("net_cash_audit") or {}
    p5 = m.get("percentiles_5y") or {}

    out["symbol"] = (state.get("stock") or {}).get("full_code") or state.get("active_stock") or q.get("code")
    out["archetype"] = state.get("archetype") or m.get("archetype")
    out["current_price"] = _num(q.get("price"))
    out["high_52w"] = _num(q.get("high_52w"))
    out["low_52w"] = _num(q.get("low_52w"))
    out["pe_ttm"] = _num(q.get("pe_ttm"))
    out["mcap_yi"] = _num(q.get("mcap_yi") or q.get("market_cap_e8"))

    if sc:
        bear = sc.get("bear") or {}
        base = sc.get("base") or {}
        bull = sc.get("bull") or {}
        out["bear_price"] = _num(bear.get("price"))
        out["base_pv_price"] = _num(base.get("price"))
        out["safety_buy_price"] = _num(base.get("safety_buy_price"))
        out["bull_price"] = _num(bull.get("price"))
        out["expected_price"] = _num(sc.get("expected_price"))
        out["div_floor_price"] = _num(sc.get("div_floor_price"))
        out["base_np_yi"] = _num(base.get("np_yi") or m.get("parent_np_yi"))
        out["bull_np_yi"] = _num(bull.get("np_yi"))
        out["base_mcap_yi"] = _num(base.get("mcap_yi"))
        out["bull_mcap_yi"] = _num(bull.get("mcap_yi"))
        out["ke_pct"] = _num(sc.get("discount_rate_pct"))

    # 兼容嘉友国际 cockpit / fund_manager_by_namespace.real.sotp 结构
    fm_real = ((state.get("fund_manager_by_namespace") or {}).get("real")) or {}
    sotp = state.get("sotp") or fm_real.get("sotp") or {}
    aud = sotp.get("audited_sotp") or {}
    if aud and not out.get("base_pv_price"):
        out["current_price"] = out.get("current_price") or _num(sotp.get("current_price"))
        out["mcap_yi"] = out.get("mcap_yi") or _num(sotp.get("current_mcap_e8"))
        out["base_pv_price"] = _num(aud.get("audited_base_pv_price"))
        out["safety_buy_price"] = _num(aud.get("safety_buy_price"))
        out["expected_price"] = _num(aud.get("expected_value_price"))
        out["base_mcap_yi"] = _num(aud.get("audited_base_pv_mcap_e8"))
        out["usable_net_cash_yi"] = _num(aud.get("net_cash_adj_e8"))
        y27 = ((sotp.get("years") or {}).get("2027E")) or {}
        out["base_np_yi"] = _num(y27.get("total_np_e8"))
        for item in aud.get("three_scenarios") or []:
            if item.get("key") == "bear":
                out["bear_price"] = _num(item.get("target_price"))
            elif item.get("key") == "bull":
                out["bull_price"] = _num(item.get("target_price"))

    if p5:
        out["pe_5y_pct"] = _num(p5.get("pe_pct"))
        out["pe_5y_median"] = _num(p5.get("pe_median"))

    if nc:
        out["usable_net_cash_yi"] = _num(nc.get("usable_net_cash_yi"))
        out["net_cash_haircut_pct"] = _num(nc.get("haircut_pct"))
        out["post_period_dividend_paid_yi"] = _num(nc.get("post_period_dividend_paid_yi"))
        out["finance_company_deposit_pct"] = _num(nc.get("finance_company_deposit_pct"))

    bt = state.get("backtest_audit") or m.get("backtest_audit")
    if isinstance(bt, dict):
        out["backtest_audit"] = bt

    sp = state.get("spot_audit") or m.get("spot_audit")
    if isinstance(sp, dict):
        out["spot_audit"] = sp

    manifest = state.get("valuation_audit_manifest")
    if isinstance(manifest, dict):
        for k, v in manifest.items():
            if v is not None:
                out[k] = v
    return out


def _extract_from_ssr_html(html: str) -> dict[str, Any]:
    """从 Next.js SSR HTML 文本提取关键估值水位与分位（如中国国贸 /company/600007）。"""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    out: dict[str, Any] = {"raw_verdict_snippet": ""}

    m_px = re.search(r"现价\s*¥?\s*([0-9]+\.[0-9]+)", text)
    if m_px:
        out["current_price"] = float(m_px.group(1))
    m_pe = re.search(r"总市值\s*/\s*PE\(TTM\)\s*([0-9\.]+)亿\s*·\s*([0-9\.]+)\s*x", text)
    if m_pe:
        out["mcap_yi"] = float(m_pe.group(1))
        out["pe_ttm"] = float(m_pe.group(2))
    m_p5 = re.search(r"5年PE分位\s*([0-9\.]+)%", text)
    if m_p5:
        out["pe_5y_pct"] = float(m_p5.group(1))
    m_bear = re.search(r"Bear[^¥]{0,20}¥\s*([0-9]+\.[0-9]+)", text)
    if m_bear:
        out["bear_price"] = float(m_bear.group(1))
    m_base = re.search(r"Audited Base PV\s*¥\s*([0-9]+\.[0-9]+)", text)
    if m_base:
        out["base_pv_price"] = float(m_base.group(1))
    m_safe = re.search(r"15%(?:安全)?买点\s*[≤<=]*\s*¥\s*([0-9]+\.[0-9]+)", text)
    if m_safe:
        out["safety_buy_price"] = float(m_safe.group(1))
    m_bull = re.search(r"Bull[^¥]{0,20}¥\s*([0-9]+\.[0-9]+)", text)
    if m_bull:
        out["bull_price"] = float(m_bull.group(1))
    m_ev = re.search(r"(?:概率期望|期望值\s*EV)\s*¥\s*([0-9]+\.[0-9]+)", text)
    if m_ev:
        out["expected_price"] = float(m_ev.group(1))
    m_cash = re.search(r"全口径可用净现金\s*([0-9\.]+)\s*亿", text)
    if m_cash:
        out["usable_net_cash_yi"] = float(m_cash.group(1))
    if "跌入 15% 安全边际击球区" in text:
        out["raw_verdict_snippet"] = "跌入 15% 安全边际击球区"
    return out


def collect_telemetry(project_dir: Path, url: str | None, archetype_arg: str) -> dict[str, Any]:
    telemetry: dict[str, Any] = {}
    manifest_path = project_dir / "data" / "audit_manifest.json"
    if manifest_path.exists():
        try:
            telemetry.update(json.loads(manifest_path.read_text(encoding="utf-8")))
        except Exception as exc:
            telemetry["manifest_error"] = str(exc)

    if url:
        base = url.rstrip("/")
        parsed_url = urllib.parse.urlparse(base)
        origin = f"{parsed_url.scheme}://{parsed_url.netloc}"
        fetched = False
        for api_candidate in (f"{origin}/api/state", f"{origin}/api/buyerside/audit", f"{origin}/api/cockpit"):
            try:
                ctype, body = _http_get_local(api_candidate)
                if "json" in ctype or body.lstrip().startswith("{"):
                    obj = json.loads(body)
                    extracted = _extract_from_api_state(obj)
                    for k, v in extracted.items():
                        if v is not None:
                            telemetry[k] = v
                    fetched = True
                    telemetry["live_source"] = api_candidate
                    if telemetry.get("base_pv_price") is not None:
                        break
            except Exception:
                continue
        if not fetched:
            try:
                _, html = _http_get_local(base)
                extracted = _extract_from_ssr_html(html)
                for k, v in extracted.items():
                    if v is not None and v != "":
                        telemetry[k] = v
                telemetry["live_source"] = base
            except Exception as exc:
                telemetry["http_error"] = str(exc)

    if archetype_arg != "auto":
        telemetry["archetype"] = archetype_arg
    elif not telemetry.get("archetype"):
        telemetry["archetype"] = "general"
    return telemetry


def run_gates(project_dir: Path, telemetry: dict[str, Any]) -> tuple[bool, list[dict[str, Any]]]:
    gates: list[dict[str, Any]] = []

    def add_gate(gid: str, passed: bool, detail: str) -> None:
        gates.append({"gate": gid, "status": "PASS" if passed else "FAIL", "detail": detail})

    # ---------------- G1: Official PDF Originals on Disk ----------------
    pdfs = scan_official_pdfs(project_dir)
    if len(pdfs) >= 3:
        add_gate(
            "G1_OFFICIAL_PDF_ORIGINALS",
            True,
            f"已验证本机落盘 {len(pdfs)} 份真实官方 PDF 原件（示例：{pdfs[0]['path']} #{pdfs[0]['sha256_16']}）",
        )
    else:
        add_gate(
            "G1_OFFICIAL_PDF_ORIGINALS",
            False,
            f"本机 data/ 或 research/ 下真实官方 PDF 原件仅 {len(pdfs)} 份（要求 >= 3 份 %PDF- 原件锁库，严禁靠网页搜索摘要套壳）",
        )

    # ---------------- G2: Ruler Monotonicity & No Fake Floor ----------------
    bear = _num(telemetry.get("bear_price"))
    safe = _num(telemetry.get("safety_buy_price"))
    base_pv = _num(telemetry.get("base_pv_price"))
    exp_px = _num(telemetry.get("expected_price"))
    bull = _num(telemetry.get("bull_price"))
    cur_px = _num(telemetry.get("current_price"))
    div_floor = _num(telemetry.get("div_floor_price"))
    pe_5y_pct = _num(telemetry.get("pe_5y_pct"))

    g2_errors: list[str] = []
    if None in (bear, safe, base_pv, exp_px, bull):
        g2_errors.append(f"三情景水位字段缺失: bear={bear}, safe={safe}, base_pv={base_pv}, exp={exp_px}, bull={bull}")
    else:
        if not (0 < bear < safe < base_pv < bull):
            g2_errors.append(f"水位尺违背严格单调递增 (0 < Bear {bear} < 安全买点 {safe} < Base PV {base_pv} < Bull {bull})")
        if not (bear <= exp_px <= bull):
            g2_errors.append(f"概率期望价 {exp_px} 越出 [Bear {bear}, Bull {bull}] 区间")
        if div_floor is not None and div_floor > 0 and div_floor > safe:
            g2_errors.append(
                f"伪股息铁底失真：股息铁底价 ¥{div_floor} 高于 15% 安全买点 ¥{safe}（严禁用常态DPS除以宽松 4.5% 公用事业股息率在标尺上伪造高价铁底）"
            )
        if cur_px and pe_5y_pct is not None and pe_5y_pct >= 80.0:
            if bear >= cur_px:
                g2_errors.append(
                    f"高分位熊底倒挂：当前 5Y PE 分位高达 {pe_5y_pct}%，但极端悲观 Bear ¥{bear} 竟然高于或等于现价 ¥{cur_px}"
                )
            if telemetry.get("raw_verdict_snippet") == "跌入 15% 安全边际击球区" or safe >= cur_px:
                g2_errors.append(
                    f"高分位击球区自相矛盾：5Y PE 分位高达 {pe_5y_pct}% 且安全买点 ¥{safe} >= 现价 ¥{cur_px}，严禁在历史估值高位误导提示安全击球区"
                )

    add_gate(
        "G2_RULER_MONOTONIC_AND_NO_FAKE_FLOOR",
        len(g2_errors) == 0,
        "水位尺单调自洽，无伪股息铁底与高分位熊底倒挂"
        if not g2_errors
        else "；".join(g2_errors),
    )

    # ---------------- G3: Historical Full-Year Back-Calibration ----------------
    bt = telemetry.get("backtest_audit")
    if not isinstance(bt, dict):
        add_gate(
            "G3_HISTORICAL_BACKTEST_CALIBRATION",
            False,
            "缺少上一完整财年同口径历史真值回测对账单 (backtest_audit)，无法证明利润转换公式与年报实绩对齐",
        )
    else:
        sim_np = _num(bt.get("model_simulated_np_yi"))
        act_np = _num(bt.get("actual_adjusted_np_yi"))
        anchor = bt.get("anchor_period", "2025FY")
        if not sim_np or not act_np or act_np <= 0:
            add_gate("G3_HISTORICAL_BACKTEST_CALIBRATION", False, f"backtest_audit 数值无效: {bt}")
        else:
            drift = abs(sim_np - act_np) / act_np
            add_gate(
                "G3_HISTORICAL_BACKTEST_CALIBRATION",
                drift <= 0.08,
                f"{anchor} 同口径回测模拟净利 {sim_np:.2f} 亿 vs 年报校准实绩 {act_np:.2f} 亿，误差 {drift*100:.2f}%（门禁要求 <= 8.0%）",
            )

    # ---------------- G4: Implied Multiple & Anti-Peak-Double-Count ----------------
    arch = str(telemetry.get("archetype") or "general").lower()
    base_np = _num(telemetry.get("base_np_yi"))
    bull_np = _num(telemetry.get("bull_np_yi"))
    base_mcap = _num(telemetry.get("base_mcap_yi"))
    bull_mcap = _num(telemetry.get("bull_mcap_yi"))
    usable_cash = _num(telemetry.get("usable_net_cash_yi"), 0.0) or 0.0
    high_52w = _num(telemetry.get("high_52w"))
    pe_ttm = _num(telemetry.get("pe_ttm"))
    mcap_now = _num(telemetry.get("mcap_yi"))
    if base_mcap is None and base_pv and cur_px and mcap_now:
        base_mcap = mcap_now * (base_pv / cur_px)

    g4_errors: list[str] = []
    if arch == "cyclical":
        if not (base_np and bull_np and base_mcap and bull_mcap):
            g4_errors.append("周期股缺少 base_np_yi / bull_np_yi / base_mcap_yi / bull_mcap_yi 以核验反戴维斯双击")
        else:
            base_op_pe = max(0.0, base_mcap - usable_cash) / base_np
            bull_op_pe = max(0.0, bull_mcap - usable_cash) / bull_np
            if bull_op_pe > base_op_pe * 1.03:
                g4_errors.append(
                    f"周期顶点双击吹票：Bull 扣除净现金隐含 PE ({bull_op_pe:.2f}x) 高于 Base 常态 PE ({base_op_pe:.2f}x)，周期股盈利峰值严禁叠加估值倍数扩张"
                )
        if high_52w and high_52w > 0 and bull and bull > high_52w * 1.15:
            g4_errors.append(
                f"周期牛市锚脱离实盘极值：Bull ¥{bull} 超过 52 周高点 ¥{high_52w} 的 115% (上限 ¥{high_52w*1.15:.2f})"
            )
    elif arch in ("property_yield", "mature_value"):
        if pe_ttm and pe_5y_pct is not None and pe_5y_pct >= 75.0 and base_pv and cur_px:
            implied_ratio = base_pv / cur_px
            if implied_ratio > 1.15:
                g4_errors.append(
                    f"成熟收租/价值股估值虚高：当前 PE-TTM {pe_ttm}x 已处近 5 年 {pe_5y_pct}% 高分位，但 Base PV ¥{base_pv} 仍较现价 ¥{cur_px} 高出 {(implied_ratio-1)*100:.1f}%（疑似漏扣企业所得税或把有限产权按税前永续资本化）"
                )
    elif base_np and base_mcap:
        base_op_pe = max(0.0, base_mcap - usable_cash) / base_np
        if base_op_pe > 35.0:
            g4_errors.append(f"常态隐含经营 PE 高达 {base_op_pe:.1f}x，疑似漏扣总部费/SBC或税项")

    add_gate(
        "G4_IMPLIED_MULTIPLE_ANTI_INFLATION",
        len(g4_errors) == 0,
        f"隐含估值倍数通过反吹票核验 (archetype={arch})" if not g4_errors else "；".join(g4_errors),
    )

    # ---------------- G5: Post-Period Cash Deduction & Cyclical Spot PE ----------------
    g5_errors: list[str] = []
    post_div = _num(telemetry.get("post_period_dividend_paid_yi"))
    fin_co_pct = _num(telemetry.get("finance_company_deposit_pct"))
    haircut_pct = _num(telemetry.get("net_cash_haircut_pct"))

    if post_div is None:
        g5_errors.append("净现金桥未显式声明季报截止日至今的期后已派分红扣减额 (post_period_dividend_paid_yi)")
    if fin_co_pct is None:
        g5_errors.append("未显式核查集团财务公司存款占比 (finance_company_deposit_pct)")
    elif fin_co_pct > 30.0 and haircut_pct is not None and haircut_pct > 65.0:
        g5_errors.append(
            f"集团财务公司存款占比高达 {fin_co_pct}% (>30%)，净现金折算权重 {haircut_pct}% 必须压降至 <= 65%"
        )

    if arch == "cyclical":
        sp = telemetry.get("spot_audit")
        if not isinstance(sp, dict) or _num(sp.get("spot_pe")) is None or _num(sp.get("spot_annualized_np_yi")) is None:
            g5_errors.append("强周期股未输出基于今日实时期货/现货价重算的即期年化净利与即期 PE (spot_audit)，无法揭穿滞后低 TTM PE 幻觉")

    add_gate(
        "G5_POST_PERIOD_CASH_AND_SPOT_REALITY",
        len(g5_errors) == 0,
        "期后分红扣减、财务公司存款折价与即期实盘 PE 双轨穿透核验通过" if not g5_errors else "；".join(g5_errors),
    )

    all_passed = all(g["status"] == "PASS" for g in gates)
    return all_passed, gates


def main() -> int:
    parser = argparse.ArgumentParser(description="stock-profit-monitor v2.9.1 独立估值与原件硬门禁裁判")
    parser.add_argument("--project-dir", required=True, help="目标股票监控台项目根目录")
    parser.add_argument("--url", default="", help="可选：正在运行的本地服务 URL（如 http://127.0.0.1:18875）")
    parser.add_argument(
        "--archetype",
        default="auto",
        choices=["auto", "cyclical", "property_yield", "mature_value", "compound_mfg", "growth_tech", "general"],
        help="股票商业模式类型（周期股 cyclical / 商业收租 property_yield 等）",
    )
    args = parser.parse_args()

    pdir = Path(args.project_dir).resolve()
    if not pdir.is_dir():
        print(json.dumps({"ok": False, "error": f"项目目录不存在: {pdir}"}, ensure_ascii=False, indent=2))
        return 1

    telemetry = collect_telemetry(pdir, args.url or None, args.archetype)
    passed, gates = run_gates(pdir, telemetry)
    report = {
        "gate_version": "2.9.1",
        "project_dir": str(pdir),
        "live_source": telemetry.get("live_source", "manifest_only"),
        "archetype": telemetry.get("archetype"),
        "overall": "PASS" if passed else "FAIL",
        "gates": gates,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
