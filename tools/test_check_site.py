"""tools/check_site.py 的回归测试：先确认一份合规的样例站点能通过，再逐项弄坏，确认检查抓得到。

用法（在项目根目录）：
    python tools/test_check_site.py

改过 check_site.py 之后必须跑一遍。测试在临时目录里进行，不碰真正的 site/。
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import check_site

ORIGIN = check_site.SITE_ORIGIN
MAC_URL = "https://github.com/lizilaywer/PrivacyGuard/releases/download/v9.9.9/PrivacyGuard-9.9.9-macOS-arm64-portable.zip"
WIN_URL = "https://github.com/lizilaywer/PrivacyGuard/releases/download/v9.9.9-windows/PrivacyGuard-v9.9.9-Windows-Portable.zip"
MAC_SHA = "a" * 64
WIN_SHA = "b" * 64
NETDISK = "https://t3.znas.cn/abcDEF123"

HEAD = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>{title}</title>
<meta name="description" content="说明">
<meta property="og:title" content="测试">
<meta property="og:url" content="{origin}{page}">
<meta property="og:image" content="{origin}assets/img/og-cover.png">
<link rel="canonical" href="{origin}{page}">
<link rel="stylesheet" href="assets/css/site.css?v={v}">
{robots}</head><body><main id="main">
{body}
</main>
<script src="assets/js/site.js?v={v}" defer></script>
</body></html>
"""

BODY = f"""
<a href="{MAC_URL}">mac</a><a href="{WIN_URL}">win</a><code>{MAC_SHA}</code><code>{WIN_SHA}</code>
<a href="{NETDISK}">国内下载</a>
"""


def page(name, v=1, robots="", body=BODY):
    suffix = "" if name == "index.html" else name
    return HEAD.format(title=name, origin=ORIGIN, page=suffix, v=v, robots=robots, body=body)


RELEASES = {
    "latest": {
        "tag": "v9.9.9",
        "name": "PrivacyGuard v9.9.9",
        "published_at": "2026-01-02",
        "prerelease": False,
        "url": "https://github.com/lizilaywer/PrivacyGuard/releases/tag/v9.9.9",
        "assets": {
            "macos_arm64": {"file": MAC_URL.split("/")[-1], "size": 1, "sha256": MAC_SHA, "url": MAC_URL, "published_at": "2026-01-02", "release_tag": "v9.9.9"},
            "windows_x64": {"file": WIN_URL.split("/")[-1], "size": 2, "sha256": WIN_SHA, "url": WIN_URL, "published_at": "2026-01-03", "release_tag": "v9.9.9-windows"},
        },
    },
    "releases": [{"tag": "v9.9.9", "name": "PrivacyGuard v9.9.9", "published_at": "2026-01-02", "prerelease": False, "platforms": ["macOS"]}],
}


class CheckSiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="check_site_"))
        self.site = self.tmp / "site"
        for folder in ("assets/css", "assets/js", "assets/data", "assets/img"):
            (self.site / folder).mkdir(parents=True)
        self.write("index.html", page("index.html", body=BODY + '<a href="download.html#cn-mirror">说明</a>'))
        self.write("download.html", page("download.html", body=BODY + '<h2 id="cn-mirror">国内下载</h2>'))
        self.write("updates.html", page("updates.html"))
        self.write("privacy.html", page("privacy.html", robots='<meta name="robots" content="noindex">', body="<p>隐私说明</p>"))
        self.write("assets/css/site.css", 'a { background: url("../img/og-cover.png"); }\n')
        self.write("assets/js/site.js", "fetch('assets/data/releases.json')\n")
        self.write("assets/data/releases.json", json.dumps(RELEASES, ensure_ascii=False, indent=2) + "\n")
        (self.site / "assets/img/og-cover.png").write_bytes(b"\x89PNG")
        self.saved = check_site.SITE, check_site.ROOT
        check_site.SITE, check_site.ROOT = self.site, self.tmp

    def tearDown(self):
        check_site.SITE, check_site.ROOT = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, name, text):
        (self.site / name).write_text(text, encoding="utf-8", newline="\n")

    def problems(self):
        return check_site.collect()[0]

    def assertFinds(self, *needles):
        found = self.problems()
        for needle in needles:
            self.assertTrue(any(needle in problem for problem in found), f"没有抓到“{needle}”，实际是：{found}")
        return found

    def test_clean_site_passes(self):
        self.assertEqual(self.problems(), [])

    def test_unclosed_tag(self):
        # 没闭合的 <p>、<section> 会在外层 </main> 处暴露出来
        self.write("index.html", page("index.html", body=BODY + "<section><p>没闭合"))
        self.assertFinds("与最近的开始标签 <p> 不配对")

    def test_mismatched_tag(self):
        self.write("index.html", page("index.html", body=BODY + "<div></section>"))
        self.assertFinds("不配对")

    def test_duplicate_id(self):
        self.write("index.html", page("index.html", body=BODY + '<p id="x"></p><p id="x"></p>'))
        self.assertFinds("id 重复")

    def test_broken_reference_and_anchor(self):
        self.write("index.html", page("index.html", body=BODY + '<a href="download.html#nope">x</a><img src="assets/img/missing.png" alt="">'))
        self.assertFinds("引用的文件不存在", "锚点在 download.html 里不存在：#nope")

    def test_private_info(self):
        self.write("index.html", page("index.html", body=BODY + "<!-- C:\\Users\\someone\\Documents -->"))
        self.assertFinds("用户目录路径")
        self.write("index.html", page("index.html", body=BODY + '<a href="http://127.0.0.1:8765/">本机</a>'))
        self.assertFinds("本机地址", "外部链接不是 https")

    def test_placeholder_text(self):
        self.write("index.html", page("index.html", body=BODY + "<p>国内备用下载 筹备中</p>"))
        self.assertFinds("未完成的占位内容")

    def test_domestic_link_mismatch(self):
        self.write("download.html", page("download.html", body=BODY.replace(NETDISK, "https://t3.znas.cn/other1") + '<h2 id="cn-mirror">国内下载</h2>'))
        self.assertFinds("国内下载地址 https://t3.znas.cn/other1 在 site/index.html 里没有")

    def test_cache_key_mismatch(self):
        self.write("download.html", page("download.html", v=2, body=BODY + '<h2 id="cn-mirror">国内下载</h2>'))
        self.assertFinds("缓存键不一致")

    def test_stray_file(self):
        (self.site / "notes.py").write_text("x", encoding="utf-8")
        self.assertFinds("site/notes.py：不该发布的文件")

    def test_release_data_not_github(self):
        data = json.loads(json.dumps(RELEASES))
        data["latest"]["assets"]["macos_arm64"]["url"] = "https://example.com/a.zip"
        self.write("assets/data/releases.json", json.dumps(data))
        self.assertFinds("下载地址不是 GitHub 地址")

    def test_missing_platform_and_checksum(self):
        data = json.loads(json.dumps(RELEASES))
        data["latest"]["assets"]["macos_arm64"] = None
        data["latest"]["assets"]["windows_x64"]["sha256"] = None
        self.write("assets/data/releases.json", json.dumps(data))
        self.assertFinds("缺少 macos_arm64", "内容不完整")

    def test_static_checksum_drift(self):
        self.write("index.html", page("index.html", body=BODY.replace(MAC_SHA, "c" * 64)))
        self.assertFinds("SHA-256 与 releases.json 不一致", "首页里的校验值")

    def test_canonical(self):
        self.write("index.html", page("index.html").replace(ORIGIN, "https://example.com/"))
        self.assertFinds("canonical 应为")

    def test_privacy_page_must_be_noindex(self):
        self.write("privacy.html", page("privacy.html", body="<p>隐私说明</p>"))
        self.assertFinds("必须带 noindex")


if __name__ == "__main__":
    unittest.main(verbosity=2)
