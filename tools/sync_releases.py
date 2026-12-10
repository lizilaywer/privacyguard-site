"""从 GitHub Releases 同步版本信息，写入 site/assets/data/releases.json。

页面上的版本号、发布日期、文件大小和下载按钮由这个文件填充
（见 site/assets/js/site.js 末尾的“版本信息”一段）。
releases.json 是生成文件：不要手工编辑，改这里或重新运行本脚本。

用法（在项目根目录）：
    python tools/sync_releases.py            拉取 GitHub 数据并写入
    python tools/sync_releases.py --check    只比对，与仓库里的文件不一致时退出码为 1
    python tools/sync_releases.py --dry-run  只打印将要写入的内容

只访问 api.github.com。设置了 GH_TOKEN / GITHUB_TOKEN 环境变量时会带上
（GitHub Actions 里用，避免触发匿名访问的限流）；公开仓库匿名也能读。
日期按北京时间取，与国内访问者在 GitHub 上看到的发布日期一致。
"""
import argparse
import ipaddress
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "assets" / "data" / "releases.json"

API_HOST = "api.github.com"
RELEASES_API = f"https://{API_HOST}/repos/lizilaywer/PrivacyGuard/releases?per_page=100"
SOURCE_PAGE = "https://github.com/lizilaywer/PrivacyGuard/releases"
ASSET_PREFIX = "https://github.com/"
CN_TZ = timezone(timedelta(hours=8))
TIMEOUT = 30
MAX_PAGES = 20  # 防止分页异常时无限翻页

COMMENT = "由 tools/sync_releases.py 从 GitHub Releases 生成，不要手工编辑。"


def checked_api_url(url):
    """只放行 https://api.github.com/… ：其他协议、其他主机、IP 字面量一律拒绝。"""
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    if parts.scheme != "https" or host != API_HOST or parts.username or parts.password:
        raise SystemExit(f"拒绝访问 GitHub API 以外的地址：{url!r}")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return url
    raise SystemExit(f"拒绝访问 IP 字面量主机：{url!r}")


def next_link(link_header):
    for part in link_header.split(","):
        match = re.match(r'\s*<([^>]+)>\s*;\s*rel="next"', part)
        if match:
            return match.group(1)
    return None


def api_get(url, token):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "privacyguard-site-sync",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(checked_api_url(url), headers=headers)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.load(response), response.headers.get("Link", "")


def fetch_releases(token):
    releases, url = [], RELEASES_API
    for _ in range(MAX_PAGES):
        page, link_header = api_get(url, token)
        if not isinstance(page, list):
            raise SystemExit(f"GitHub API 返回了意外的内容：{str(page)[:200]}")
        releases.extend(page)
        url = next_link(link_header)
        if not url:
            return releases
    raise SystemExit(f"分页超过 {MAX_PAGES} 页，停止")


def cn_date(iso):
    """GitHub 的 2026-12-09T11:41:38Z → 北京时间的日期 2026-12-09。"""
    moment = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return moment.astimezone(CN_TZ).strftime("%Y-%m-%d")


def platform_of(name):
    low = name.lower()
    if low.endswith((".sha256", ".txt", ".md", ".json", ".asc", ".sig")):
        return None
    if "macos" in low or "darwin" in low or low.endswith((".dmg", ".pkg")):
        return "macOS"
    if "windows" in low or low.endswith((".exe", ".msi")):
        return "Windows"
    return None


def is_mac_arm64_zip(name):
    low = name.lower()
    return platform_of(name) == "macOS" and "arm64" in low and low.endswith(".zip")


def is_windows_zip(name):
    return platform_of(name) == "Windows" and name.lower().endswith(".zip")


def published(release):
    return not release.get("draft") and not release.get("prerelease") and bool(release.get("published_at"))


def newest_with(stable, predicate):
    """最新的、带有符合条件安装包的正式发布；没有就返回 (None, None)。"""
    for release in stable:
        for asset in release.get("assets", []):
            if predicate(asset.get("name", "")):
                return release, asset
    return None, None


def asset_entry(release, asset, previous):
    url = asset.get("browser_download_url") or ""
    if not url.startswith(ASSET_PREFIX):
        raise SystemExit(f"下载地址不是 GitHub 地址，停止：{url!r}")
    digest = asset.get("digest") or ""
    sha256 = digest.split(":", 1)[1] if digest.startswith("sha256:") else None
    if sha256 is None and previous and previous.get("file") == asset["name"] and previous.get("size") == asset["size"]:
        sha256 = previous.get("sha256")  # GitHub 没给 digest 时沿用上次的值
    return {
        "file": asset["name"],
        "size": asset["size"],
        "sha256": sha256,
        "url": url,
        "published_at": cn_date(release["published_at"]),
        "release_tag": release["tag_name"],
    }


def build(releases, previous):
    visible = sorted(
        (r for r in releases if not r.get("draft") and r.get("published_at")),
        key=lambda r: r["published_at"],
        reverse=True,
    )
    stable = [r for r in visible if not r.get("prerelease")]
    mac_release, mac_asset = newest_with(stable, is_mac_arm64_zip)
    win_release, win_asset = newest_with(stable, is_windows_zip)
    latest = mac_release or (stable[0] if stable else None)
    old_assets = ((previous or {}).get("latest") or {}).get("assets") or {}
    data = {
        "_comment": COMMENT,
        "source": SOURCE_PAGE,
        "latest": {
            "tag": latest["tag_name"],
            "name": latest.get("name") or latest["tag_name"],
            "published_at": cn_date(latest["published_at"]),
            "prerelease": bool(latest.get("prerelease")),
            "url": latest.get("html_url") or f"{SOURCE_PAGE}/tag/{latest['tag_name']}",
            "assets": {
                "macos_arm64": asset_entry(mac_release, mac_asset, old_assets.get("macos_arm64")) if mac_asset else None,
                "windows_x64": asset_entry(win_release, win_asset, old_assets.get("windows_x64")) if win_asset else None,
            },
        } if latest else None,
        "releases": [
            {
                "tag": r["tag_name"],
                "name": r.get("name") or r["tag_name"],
                "published_at": cn_date(r["published_at"]),
                "prerelease": bool(r.get("prerelease")),
                "platforms": sorted({platform_of(a.get("name", "")) for a in r.get("assets", [])} - {None}),
            }
            for r in visible
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description="同步 GitHub Releases 的版本信息")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="只比对，不写入")
    group.add_argument("--dry-run", action="store_true", help="只打印结果")
    args = parser.parse_args()

    current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    try:
        previous = json.loads(current) if current else None
    except ValueError:
        previous = None
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    text = build(fetch_releases(token), previous)

    if args.dry_run:
        sys.stdout.write(text)
        return
    if args.check:
        if text == current:
            print(f"{OUT.relative_to(ROOT)} 已是最新")
            return
        sys.stdout.write(text)
        raise SystemExit(f"{OUT.relative_to(ROOT)} 与 GitHub Releases 不一致（上面是应当写入的内容）")
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"已写入 {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
