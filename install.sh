#!/usr/bin/env bash
set -euo pipefail

# 一键安装脚本：支持 Antigravity 插件（默认）、Antigravity 独立技能、Claude Code、Codex 及项目级 .agents/skills/
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="antigravity-plugin"
WORKSPACE_DIR=""

usage() {
  cat <<'EOF'
用法: ./install.sh [--target <mode>] [workspace_dir]

支持的 --target 模式:
  antigravity-plugin  (默认) 安装为 Antigravity 全局插件 (~/.gemini/config/plugins/stock-profit-monitor-skill)
  antigravity-skills  仅复制两个独立技能到 ~/.gemini/config/skills/
  claude              安装两个技能到 Claude Code (~/.claude/skills/)
  codex               安装两个技能到 Codex (~/.codex/skills/)
  workspace           安装到指定项目目录的 .agents/skills/（需提供项目路径）

示例:
  ./install.sh
  ./install.sh --target claude
  ./install.sh --target workspace ~/Workspace/my-stock-app
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target|-t)
      TARGET="${2:-}"
      shift 2
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      WORKSPACE_DIR="$1"
      shift
      ;;
  esac
done

copy_skills_to() {
  local dest="$1"
  mkdir -p "$dest"
  if [[ -f "$SCRIPT_DIR/CHANGELOG.md" ]]; then
    mkdir -p "$SCRIPT_DIR/skills/stock-profit-monitor/references"
    cp "$SCRIPT_DIR/CHANGELOG.md" "$SCRIPT_DIR/skills/stock-profit-monitor/references/CHANGELOG.md"
  fi
  rm -rf "$dest/stock-profit-monitor" "$dest/jiayou-ui-design"
  cp -R "$SCRIPT_DIR/skills/stock-profit-monitor" "$dest/stock-profit-monitor"
  cp -R "$SCRIPT_DIR/skills/jiayou-ui-design" "$dest/jiayou-ui-design"
  echo "✅ 已将 stock-profit-monitor（含永久升级日志 CHANGELOG.md）与 jiayou-ui-design 安装到: $dest"
}

case "$TARGET" in
  antigravity-plugin)
    DEST="${HOME}/.gemini/config/plugins/stock-profit-monitor-skill"
    mkdir -p "$(dirname "$DEST")"
    if [[ -f "$SCRIPT_DIR/CHANGELOG.md" ]]; then
      mkdir -p "$SCRIPT_DIR/skills/stock-profit-monitor/references"
      cp "$SCRIPT_DIR/CHANGELOG.md" "$SCRIPT_DIR/skills/stock-profit-monitor/references/CHANGELOG.md"
    fi
    if [[ "$SCRIPT_DIR" == "$DEST" ]]; then
      echo "✅ 仓库已在插件目录中就绪: $DEST"
      exit 0
    fi
    rm -rf "$DEST"
    mkdir -p "$DEST"
    cp "$SCRIPT_DIR/plugin.json" "$SCRIPT_DIR/README.md" "$SCRIPT_DIR/CHANGELOG.md" "$SCRIPT_DIR/LICENSE" "$DEST/"
    cp -R "$SCRIPT_DIR/skills" "$DEST/skills"
    echo "✅ 已作为 Antigravity 原生插件安装到: ${DEST}（已同步永久升级日志 CHANGELOG.md）"
    echo "💡 提示：无需重启，下一轮对话中直接说「用 stock-profit-monitor ...」或「用 jiayou-ui-design ...」即可激活。"
    ;;
  antigravity-skills)
    copy_skills_to "${HOME}/.gemini/config/skills"
    ;;
  claude)
    copy_skills_to "${HOME}/.claude/skills"
    ;;
  codex)
    copy_skills_to "${HOME}/.codex/skills"
    ;;
  workspace)
    if [[ -z "$WORKSPACE_DIR" ]]; then
      echo "❌ 使用 --target workspace 时请指定项目目录路径，例如: ./install.sh --target workspace /path/to/project" >&2
      exit 1
    fi
    copy_skills_to "${WORKSPACE_DIR}/.agents/skills"
    ;;
  *)
    echo "❌ 未知的 target 模式: $TARGET" >&2
    usage
    exit 1
    ;;
esac
