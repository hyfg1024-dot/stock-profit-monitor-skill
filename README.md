# 📈 买方个股盈利监控台 & 温润墨绿 UI 套件（AI Agent Skill / Plugin）

一套经过多只 A 股实战打磨的 **AI 编程助手技能套件**（兼容 **Antigravity 原生插件**，同时支持 **Claude Code / Cursor / Codex** 等支持 `SKILL.md` 标准的工具）。

安装后，只需对你的 AI 编程助手说一句话，就能从零搭建（或重塑）一套服务**未来 1–2 年个人买方投资决策**的本地个股监控系统，彻底告别“满屏 UNKNOWN、行情滞后、排版像碎豆腐块”的半成品看板。

---

## ✨ 套件包含哪两个技能？

| 技能名称 | 定位 | 适用场景 |
| :--- | :--- | :--- |
| **`stock-profit-monitor`**（v2.3） | **买方个股盈利、现金流、治理与筹码监控台构建规范** | 从零搭建或重构任意 A 股 / 港股 / 美股的个人盈利与估值跟踪程序 |
| **`jiayou-ui-design`**（v1.0） | **温润纸感 × 深墨绿 × 1680px 宽幅工作台 UI 设计语言** | **不限于股票！** 适用于任意 Web 看板、监控台、研究工具或管理后台的 1:1 统一视觉与版面规范 |

> 两个技能已打包在同一个仓库中，既可以联动使用，也可以在非股票项目里**单独呼出 `jiayou-ui-design`** 来统一前端视觉。

---

## 🎯 核心特性一览

### 1. `stock-profit-monitor`（买方监控台规范）
- **第 0 步：行业专属买方商业建模**：内置资源/跨境物流、商业地产/收租公用、周期制造/化工、消费品牌/订单科技 **4 大行业可变插槽**，避免跨行业生搬硬套指标。
- **「6 + 1」专版专用买方驾驶舱**：
  1. `股票总览`（10 秒扫盘 Hero 卡 + 双引擎 + 财务红线 + 公告雷达）
  2. `业绩与估值`（未来 1–2 年 SOTP/分部估值沙盘 + 自由现金流拆解）
  3. `景气与沙盘`（深色原生 SVG 可交互业务作战沙盘 + 单体经济模型）
  4. `❖ 治理结构`（创始人利益绑定比、高管内阁矩阵、上交所 T+2 高管增减持通道）
  5. `◎ 筹码结构`（四大阵营分层、股东户数趋势、日度两融与大宗交易雷达、公募跨股重仓透视）
  6. `公告与简报`（官方中文公告直链 + 晨报归档）
  7. `⚙ 后台工具`（把低频审核、证据档案、抓取源与备份全部收纳到底部，主视野零红点焦虑）
- **零依赖快慢双通道实时行情（国内直连极稳）**：纯 Python 标准库 `urllib`，快通道 `<0.5s` 每 2 分钟刷新腾讯实时股价与新浪期货/汇率，慢通道定期刷新东财 F10、两融、大宗、公募与公告，并与单元测试 100% 离线隔离。
- **防幻觉双源验真 & 局域网免登录只读分享**：核心数字附官方 PDF/F10 验真链接；内置 RFC1918 私网只读访客模式（未登录 `POST` 写请求后端硬拦截 `401`）。

### 2. `jiayou-ui-design`（独立通用 UI 设计语言）
- **温润宣纸底（`#f5f4ee`）× 深墨绿主调（`#183b32`）× 鎏金色点缀（`#b58a45`）**，彻底拒绝荧光红绿和刺眼纯白。
- **1680px 宽幅对称画布**：230px/250px 侧栏 + 76px 顶栏 + 4 层规整布局（引导条 → 深墨绿 Hero 卡 → 2×2 对称大面板），附带完整零依赖 [design-tokens-and-css.css](./skills/jiayou-ui-design/references/design-tokens-and-css.css)。

---

## 🚀 30 秒快速安装

### 方式 A：Antigravity 用户（推荐，原生插件一键安装）

直接运行一条命令克隆到全局插件目录，**无需重启，下一轮对话自动生效**，且可在 Antigravity 设置页面一键启用/禁用：

```bash
git clone https://github.com/hyfg1024-dot/stock-profit-monitor-skill.git \
  ~/.gemini/config/plugins/stock-profit-monitor-skill
```

后续同步作者更新只需一行：

```bash
git -C ~/.gemini/config/plugins/stock-profit-monitor-skill pull
```

---

### 方式 B：一键安装脚本（自动适配 Antigravity / Claude Code / Cursor / Codex）

```bash
git clone https://github.com/hyfg1024-dot/stock-profit-monitor-skill.git
cd stock-profit-monitor-skill

# 安装为 Antigravity 全局插件（默认）
./install.sh

# 或者安装到其他 AI 编程工具：
./install.sh --target claude      # 安装到 ~/.claude/skills/
./install.sh --target codex       # 安装到 ~/.codex/skills/
./install.sh --target workspace /path/to/your-project  # 安装到指定项目的 .agents/skills/
```

---

## 💬 开箱即用提示词示例

安装完成后，打开你的 AI 编程助手，直接复制下面任意一句开始试用：

1. **新建一支股票的买方盈利监控台**
   > 请使用 `stock-profit-monitor` 技能，在当前目录为 **600519（贵州茅台）** 搭建一套个人买方盈利、现金流与估值监控台，带实时行情和交互沙盘。

2. **重塑/升级你已有的股票程序**
   > 请严格按照 `stock-profit-monitor` 技能重塑当前项目的股票监控台，补齐快慢双通道实时股价刷新、`❖ 治理结构` 与 `◎ 筹码结构` 专版，并统一为 `jiayou-ui-design` 的 1680px 宽幅版面。

3. **在非股票项目里单独复用 UI 风格**
   > 请启用 `jiayou-ui-design` 技能，帮我把这个项目管理看板重构为温润纸感深墨绿宽幅工作台风格，保持 2×2 对称大面板和等宽数字排版。

---

## 📁 仓库结构

```text
stock-profit-monitor-skill/
├── plugin.json                                     # Antigravity 原生插件清单
├── install.sh                                      # 多端一键安装脚本
├── README.md                                       # 使用说明
├── LICENSE                                         # MIT 开源协议
└── skills/
    ├── stock-profit-monitor/
    │   ├── SKILL.md                                # 买方个股监控台总纲（v2.3）
    │   └── references/architecture-recipes.md      # 零依赖行情接口、双通道、局域网只读代码配方
    └── jiayou-ui-design/
        ├── SKILL.md                                # 温润纸感深墨绿 UI 设计规范（v1.0）
        └── references/design-tokens-and-css.css    # 零依赖完整基础 CSS 样式骨架
```

---

## 📄 许可协议

本项目采用 [MIT License](./LICENSE) 开源，欢迎自由使用、修改与分享。
