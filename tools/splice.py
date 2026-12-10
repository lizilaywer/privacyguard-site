"""把 tools/frag_features.html 的内容拼进首页的「功能」区块。

替换 index.html 里 `<!-- 功能 -->` 与 `<!-- 关于信任 -->` 两个注释标记之间的整段，
区块外壳（section / wrap）由本脚本补齐，片段文件只写里面的内容。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "site" / "index.html"
FRAGMENT = ROOT / "tools" / "frag_features.html"

if __name__ == "__main__":
    fragment = FRAGMENT.read_text(encoding="utf-8").rstrip() + "\n"
    html = PAGE.read_text(encoding="utf-8")
    pattern = re.compile(r"  <!-- 功能 -->\n.*?(?=  <!-- 关于信任 -->)", re.S)
    shell = ('  <!-- 功能 -->\n  <section class="section section--white" id="features">\n'
             '    <div class="wrap">\n' + fragment + '    </div>\n  </section>\n\n')
    html, count = pattern.subn(lambda _match: shell, html)
    if count != 1:
        raise SystemExit(f"expected exactly one 功能 block, found {count}")
    PAGE.write_text(html, encoding="utf-8", newline="\n")
    print("spliced", PAGE, len(html))
