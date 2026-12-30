"""以离线数据验证下一次同步，不依赖当日 GitHub 的网络或版本号。"""
import copy
import json
import unittest

import sync_releases as sync
from release_pages import render

LOG = """## [v40.4.2] - 2027-01-05 — 优化复核
- 复核栏保留选中位置。

## [v40.4.0] - 2026-12-26 · 同步

## [v40.3.5] - 2026-12-02：已撤回
"""


def release(version="40.4.0", platforms=None, suffix="", **kw):
    tag = f"v{version}{suffix}"
    out = {"tag_name": tag, "published_at": "2026-12-26T14:00:00Z", "assets": []}
    for key in platforms or sync.FILES:
        name = sync.FILES[key].format(version)
        out["assets"].append(dict(name=name, digest="sha256:" + "c" * 64, size=150000001,
                                  browser_download_url=f"{sync.SOURCE_PAGE}/download/{tag}/{name}", state="uploaded"))
    out.update(kw)
    return out


def source(name):
    return (sync.ROOT / "site" / (name + ".html")).read_text(encoding="utf-8")


class SyncTest(unittest.TestCase):
    def test_skip_private_and_prerelease(self):
        data = sync.build([release(), release("40.4.1", draft=True, name="DRAFT"),
                           release("40.5.0", prerelease=True, name="SECRET"), release("40.3.5")], LOG)
        self.assertEqual(data["latest"]["tag"], "v40.4.0")
        self.assertEqual(len(data["releases"]), 1)
        self.assertNotRegex(json.dumps(data), "SECRET|DRAFT")
        self.assertEqual(data["updates"][-1]["kind"], "withdrawn")
        self.assertEqual([x["tag"] for x in data["updates"]].count("v40.4.0"), 1)

    def test_single_platform_new_release(self):
        first = release()
        current = release("40.4.1", ["windows_x64"], "-windows",
                          published_at="2027-01-01T23:00:00Z", body="- 改善框选。")
        data = sync.build([first, current], LOG, sync.build([first], LOG))
        self.assertEqual(data["latest"]["tag"], "v40.4.1")
        self.assertEqual(data["latest"]["assets"]["macos_arm64"]["release_tag"], "v40.4.0")
        self.assertEqual(data["latest"]["assets"]["windows_x64"]["published_at"], "2027-01-02")
        page = render("download", source("download"), data)
        self.assertIn('data-rel="version-mac">v40.4.0<', page)
        self.assertIn('data-rel="version-win">v40.4.1<', page)
        self.assertIn('data-rel="file-win">PrivacyGuard-v40.4.1-Windows-Portable.zip', page)
        self.assertIn("Windows-PrivacyGuard-v40.3.7.zip", page)
        history = render("updates", source("updates"), data)
        self.assertIn('href="#v40-4-1-windows"', history)
        self.assertIn("改善框选。", history)
        self.assertIn("复核栏保留选中位置。", history)
        self.assertNotIn("/releases/tag/v40.4.2", history)

    def test_classic_is_separate_and_preserves_the_standard_downloads(self):
        classic = release("40.4.7", suffix="-classic", published_at="2027-02-01T11:00:00Z")
        previous = release("40.4.6")
        current = release("40.4.7", body="- 清风蓝工作台。")
        old = sync.build([previous], LOG)
        self.assertEqual(sync.build([classic, previous], LOG), old)
        data = sync.build([classic, previous, current], LOG, old)
        self.assertEqual(data, sync.build([current, previous], LOG, old))
        classic_url = sync.SOURCE_PAGE + "/tag/v40.4.7-classic"
        history = render("updates", source("updates"), data)
        self.assertEqual(render("updates", history, data), history)
        self.assertIn("清风蓝工作台", history)
        self.assertEqual(history.count(classic_url), 1)
        self.assertIn('data-comparison="extract"', history)
        self.assertIn('href="assets/img/watermark-before.png"', history)
        for name in ("extract", "crop"):
            path = f"assets/img/v40.4.7/{name}.webp"
            self.assertIn(f'href="{path}"', history)
            self.assertTrue((sync.ROOT / "site" / path).is_file())
        download = render("download", source("download"), data)
        self.assertIn(classic_url, download)
        self.assertIn("/releases/tag/v40.4.6", download)
        for view in ("index", "download"):
            page = render(view, source(view), data)
            for pattern in sync.FILES.values():
                self.assertIn("/download/v40.4.7/" + pattern.format("40.4.7"), page)
            self.assertNotIn("/download/v40.4.7-classic/", page)

    def test_credential_comparison_and_previous_photos_survive_sync(self):
        data = sync.build([release("40.4.6", body="- 检查页外姓名和证号。"),
                           release("40.4.5"), release("40.4.3")], LOG)
        page = render("updates", source("updates"), data)
        self.assertEqual(render("updates", page, data), page)
        self.assertEqual(page.count('id="v40-4-6"'), 1)
        self.assertEqual(page.count('data-comparison="before"'), 2)
        for img in ("watermark-before", "watermark-after", "watermark-open",
                    "watermark-result", "ink-review"):
            self.assertIn(f'src="assets/img/{img}.png"', page)
            self.assertTrue((sync.ROOT / f"site/assets/img/{img}.png").is_file())
        self.assertIn("检查页外姓名和证号", page)
        for platform in ("win", "mac"):
            self.assertIn(f'data-rel="version-{platform}">v40.4.6<', render("download", source("download"), data))

    def test_ink_preview_preserves_rollback_and_watermark(self):
        data = sync.build([release("40.4.5", body="- 签字栏的橙框待确认。"), release("40.4.4")], LOG)
        page = render("updates", source("updates"), data)
        self.assertEqual(render("updates", page, data), page)
        self.assertEqual(page.count('id="v40-4-5"'), 1)
        self.assertEqual(page.count('href="assets/img/ink-review.png"'), 1)
        self.assertIn('src="assets/img/watermark-review.png"', page)
        self.assertIn("虚构示例 · 橙框待确认", page)
        self.assertTrue((sync.ROOT / "site/assets/img/ink-review.png").is_file())
        download = render("download", source("download"), data)
        self.assertIn("releases/tag/v40.4.4", download)
        for platform in ("win", "mac"):
            self.assertIn(f'data-rel="version-{platform}">v40.4.5<', download)

    def test_watermark_review_preview_preserves_previous_comparison(self):
        data = sync.build([release("40.4.4", body="- 核对橙框后确认。"), release("40.4.3")], LOG)
        page = render("updates", source("updates"), data)
        self.assertEqual(render("updates", page, data), page)
        self.assertEqual(page.count('id="v40-4-4"'), 1)
        self.assertEqual(page.count('href="assets/img/watermark-review.png"'), 1)
        self.assertEqual(page.count('src="assets/img/watermark-review.png"'), 2)
        self.assertTrue((sync.ROOT / "site/assets/img/watermark-review.png").is_file())
        self.assertIn("核对橙框后确认。", page)
        self.assertIn("虚构示例 · 点击看完整复核栏", page)
        self.assertIn('src="assets/img/watermark-open.png"', page)
        self.assertIn('src="assets/img/watermark-result.png"', page)
        self.assertIn("releases/tag/v40.4.3", render("download", source("download"), data))

    def test_watermark_comparison_and_rollback_survive_release_sync(self):
        data = sync.build([release("40.4.3", name="PrivacyGuard v40.4.3 · 水印提示",
                                   body="- 确认后再去水印。"),
                           release("40.4.2"), release()], LOG)
        page = render("updates", source("updates"), data)
        self.assertEqual(page.count('id="v40-4-3"'), 1)
        self.assertIn("确认后再去水印。", page)
        self.assertIn('data-comparison="before"', page)
        self.assertIn('src="assets/img/wrap-after.png"', page)
        for name in ("watermark-open.png", "watermark-result.png", "scan-direction.png"):
            self.assertEqual(page.count('src="assets/img/' + name + '"'), 1)
            self.assertIn('href="assets/img/' + name + '"', page)
            self.assertTrue((sync.ROOT / "site" / "assets" / "img" / name).is_file())
        download = render("download", source("download"), data)
        self.assertIn("releases/tag/v40.4.2", download)
        for platform in ("win", "mac"):
            self.assertIn(f'data-rel="version-{platform}">v40.4.3<', download)

    def test_orientation_preview_and_previous_download_remain_distinct(self):
        data = sync.build([release("40.4.2", name="PrivacyGuard v40.4.2 · 方向复核",
                                   body="- 先预览，再决定是否旋转。"),
                           release("40.4.1"), release()], LOG)
        page = render("updates", source("updates"), data)
        self.assertEqual(page.count('id="v40-4-2"'), 1)
        self.assertIn("先预览，再决定是否旋转。", page)
        for name in ("scan-direction.png", "wrap-confirm.png"):
            self.assertIn('src="assets/img/' + name + '"', page)
            self.assertTrue((sync.ROOT / "site" / "assets" / "img" / name).is_file())
        download = render("download", source("download"), data)
        self.assertIn("releases/tag/v40.4.1", download)
        for platform in ("win", "mac"):
            self.assertIn(f'data-rel="version-{platform}">v40.4.2<', download)

    def test_older_patch_does_not_replace_current(self):
        data = sync.build([release("40.3.9", published_at="2027-01-02T05:00:00Z"), release()], LOG)
        self.assertEqual(data["latest"]["tag"], "v40.4.0")
        with self.assertRaises(SystemExit):
            sync.build([release("40.3.9")], LOG, data)

    def test_missing_assets_or_bad_source(self):
        for key, bad in [("state", "starter"), ("digest", "sha256:abc"), ("size", 0),
                         ("browser_download_url", "https://github.com/other/file.zip")]:
            with self.subTest(key=key), self.assertRaises(SystemExit):
                r = release()
                r["assets"][0][key] = bad
                sync.build([r], LOG)
        with self.assertRaises(SystemExit):
            sync.build([release(platforms=["windows_x64"])], LOG)
        with self.assertRaises(SystemExit):
            sync.build([release()], "")

    def test_no_silent_replacement(self):
        original = sync.build([release()], LOG)
        wrong = copy.deepcopy(original)
        wrong["latest"]["assets"]["macos_arm64"]["sha256"] = "a" * 64
        with self.assertRaises(SystemExit):
            sync.build([release()], LOG, wrong)

    def test_reject_non_api_hosts(self):
        for url in ("http://api.github.com/", "https://api.github.com:443/x", "https://example.com/",
                    "https://api.github.com@example.com/a", "https://127.0.0.1/"):
            with self.subTest(url=url), self.assertRaises(SystemExit):
                sync.checked_api_url(url)
        self.assertEqual(sync.checked_api_url(sync.LOG_API), sync.LOG_API)

    def test_no_html_injection(self):
        new = release("40.4.1", name='<script id="canary">', body='- [查看](https://evil.invalid/) <img src=x onerror=y>')
        html = render("updates", source("updates"), sync.build([new, release()], LOG))
        self.assertNotIn('<script id="canary"', html)
        self.assertNotIn("evil.invalid", html)
        self.assertNotIn("<img src=x", html)

    def test_static_pages_stay_in_sync(self):
        data = sync.build([release()], LOG)
        for name in ["index", "download", "updates"]:
            rendered = render(name, source(name), data)
            self.assertEqual(render(name, rendered, data), rendered)
            if name != "updates":
                self.assertEqual(rendered.count('data-copy="' + "c" * 64 + '"'), 2)
                self.assertEqual(rendered.count("约 150 MB"), 2)
        for page, mark in [("download", "<!-- versions -->"), ("updates", "<!-- /timeline -->"),
                           ("index", 'data-rel="copy-win"')]:
            with self.subTest(page=page), self.assertRaises(ValueError):
                render(page, source(page).replace(mark, ""), data)


if __name__ == "__main__":
    unittest.main()
