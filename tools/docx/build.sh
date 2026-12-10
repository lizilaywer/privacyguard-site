#!/usr/bin/env bash
# 设计计划书构建（在 Git Bash 里运行）：bash tools/docx/build.sh
#
#   渲染 docx → 补 Word 设置 → 转 PDF 读出各标题的真实页码
#   → 再渲染并回填页码 → 补 Word 设置 → 再转 PDF → 补回转换器丢失的行尾标点
#   → 核对目录页码 → 结构自检
#
# 每一步失败即停；每次转 PDF 前先删旧文件、转完确认新文件存在，
# 避免 LibreOffice 偶发“没转换却静默返回”时拿到旧 PDF。
# LibreOffice 排个别行时会丢掉行尾的悬挂标点，所以由 repair_pdf.py 逐段核对并补回。
#
# 本机路径（Python、node_modules、LibreOffice）写在 tools/local.env，见 local.env.example。
set -euo pipefail

T="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$T/../.." && pwd)"
# 本机路径：环境变量优先，其次 tools/local.env
if [ -f "$T/../local.env" ]; then set -a; . "$T/../local.env"; set +a; fi
: "${PYTHON:?请在 tools/local.env 里配置 PYTHON（能运行本项目脚本的 Python）}"
export NODE_PATH="${NODE_PATH:?请在 tools/local.env 里配置 NODE_PATH（装有 docx 库的 node_modules）}"
: "${SOFFICE:?请在 tools/local.env 里配置 SOFFICE（LibreOffice 的 soffice）}"
export PYTHONDONTWRITEBYTECODE=1

INTERNAL="$ROOT/docs/internal"
DOCX="$INTERNAL/PrivacyGuard官网设计计划书.docx"
PDF="${DOCX%.docx}.pdf"
# LibreOffice 是 Windows 程序，要给它 Windows 写法的路径
WIN_ROOT="$(cd "$ROOT" && pwd -W)"

step() { echo; echo "== $*"; }

render() { node "$T/lib.js" "$INTERNAL/plan.json" "$DOCX" >/dev/null; }
topdf() {
  rm -f "$PDF"
  "$SOFFICE" --headless --convert-to pdf --outdir "$WIN_ROOT/docs/internal" "$WIN_ROOT/docs/internal/PrivacyGuard官网设计计划书.docx" >/dev/null 2>&1 || true
  # LibreOffice 偶发“把任务交给还没退出的上一个实例后立即返回”，所以等文件出现且大小稳定
  local last=-1 size=0 i=0
  while [ "$i" -lt 90 ]; do
    if [ -f "$PDF" ]; then
      size=$(stat -c %s "$PDF")
      [ "$size" = "$last" ] && [ "$size" -gt 0 ] && break
      last=$size
    fi
    sleep 1
    i=$((i + 1))
  done
  [ -f "$PDF" ] && [ "$size" -gt 0 ] || { echo "转 PDF 失败：90 秒内没有生成新文件"; exit 1; }
}

step "第一遍：渲染（目录页码留空）"
render
"$PYTHON" -B "$T/toc_pages.py" prepare "$DOCX"
topdf
"$PYTHON" -B "$T/toc_pages.py" extract "$PDF" "$INTERNAL/plan.json" "$T/toc_entries.json"

step "第二遍：回填真实页码"
render
"$PYTHON" -B "$T/toc_pages.py" fill "$DOCX" "$T/toc_entries.json"
topdf

step "补回转换器丢失的行尾标点"
# 补字用的小字体由系统字体裁出来，不进仓库；缺了就先在本机生成一份
if ! ls "$T"/fonts/*-punct.ttf >/dev/null 2>&1 && [ -n "${PYTHON_FONTTOOLS:-}" ]; then
  "$PYTHON_FONTTOOLS" -X utf8 "$T/make_punct_fonts.py"
fi
"$PYTHON" -B "$T/repair_pdf.py" "$PDF" "$DOCX" --fix

step "核对"
"$PYTHON" -B "$T/toc_pages.py" verify "$PDF" "$T/toc_entries.json"
"$PYTHON" -B "$T/toc_pages.py" extract "$PDF" "$INTERNAL/plan.json" "$T/toc_entries_check.json"
cmp "$T/toc_entries.json" "$T/toc_entries_check.json" && echo "回填页码后版面未变"
if [ -n "${DOCX_POSTCHECK:-}" ] && [ -f "$DOCX_POSTCHECK" ]; then
  "$PYTHON" "$DOCX_POSTCHECK" "$DOCX" | tail -4
else
  echo "（未配置 DOCX_POSTCHECK，跳过 docx 结构自检）"
fi
