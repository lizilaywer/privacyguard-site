"""给四个页面的样式、脚本缓存键各加一（改了 site.css / site.js 之后运行）。

用法： python tools/bump_cache.py css   # 只升样式
       python tools/bump_cache.py js    # 只升脚本
       python tools/bump_cache.py        # 两个都升
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [ROOT / "site" / name for name in ("index.html", "download.html", "privacy.html", "updates.html")]

if __name__ == "__main__":
    wanted = [arg for arg in sys.argv[1:] if arg in ("css", "js")] or ["css", "js"]
    texts = [page.read_text(encoding="utf-8") for page in PAGES]
    for kind in wanted:
        versions = {re.search(rf"site\.{kind}\?v=(\d+)", text).group(1) for text in texts}
        if len(versions) != 1:
            raise SystemExit(f"三个页面的 site.{kind} 缓存键不一致，先人工核对：{sorted(versions)}")
        new_version = int(versions.pop()) + 1
        texts = [re.sub(rf"site\.{kind}\?v=\d+", f"site.{kind}?v={new_version}", text) for text in texts]
        print(f"site.{kind}?v={new_version}")
    for page, text in zip(PAGES, texts):
        page.write_text(text, encoding="utf-8", newline="\n")
