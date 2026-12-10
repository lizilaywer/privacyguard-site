"""把 tools/frag_features.html 的内容拼进首页的「功能」区块。

替换 index.html 里 `<!-- 功能 -->` 与 `<!-- /功能 -->` 两个注释标记之间的整段，
区块外壳（section / wrap）由本脚本补齐，片段文件只写里面的内容。

两个标记必须紧贴功能区前后：中间多出任何别的内容，下次拼接都会被覆盖掉。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "site" / "index.html"
FRAGMENT = ROOT / "tools" / "frag_features.html"

START = "  <!-- 功能 -->\n"
END = "  <!-- /功能 -->\n"


def build_shell(fragment: str) -> str:
    """片段 → 完整的功能区块（含起始标记，不含结束标记）。"""
    return ('  <!-- 功能 -->\n  <section class="section section--white" id="features">\n'
            '    <div class="wrap">\n' + fragment + '    </div>\n  </section>\n')


if __name__ == "__main__":
    fragment = FRAGMENT.read_text(encoding="utf-8").rstrip() + "\n"
    html = PAGE.read_text(encoding="utf-8")
    pattern = re.compile(r"  <!-- 功能 -->\n.*?(?=  <!-- /功能 -->\n)", re.S)
    html, count = pattern.subn(lambda _match: build_shell(fragment), html)
    if count != 1:
        raise SystemExit(f"expected exactly one 功能 block, found {count}")
    PAGE.write_text(html, encoding="utf-8", newline="\n")
    print("spliced", PAGE, len(html))
