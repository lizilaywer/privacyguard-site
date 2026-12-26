"""从公开发布与主分支更新日志生成静态页面、时间线和 releases.json。"""
import argparse
import base64
import time
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from release_pages import render, entries

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "assets" / "data" / "releases.json"

API_HOST = "api.github.com"
RELEASES_API = f"https://{API_HOST}/repos/lizilaywer/PrivacyGuard/releases?per_page=100"
SOURCE_PAGE = "https://github.com/lizilaywer/PrivacyGuard/releases"
LOG_API = "https://api.github.com/repos/lizilaywer/PrivacyGuard/contents/CHANGELOG.md?ref=main"
TAG = re.compile(r"(v\d+\.\d+\.\d+)(?:-(windows|macos))?")
FILES = {"windows_x64": "PrivacyGuard-v{}-Windows-Portable.zip",
         "macos_arm64": "PrivacyGuard-{}-macOS-arm64-portable.zip"}
CN_TZ = timezone(timedelta(hours=8))
TIMEOUT = 30
MAX_PAGES = 20  # 防止分页异常时无限翻页

COMMENT = "由 tools/sync_releases.py 从 GitHub Releases 和 CHANGELOG.md 生成，不要手工编辑。"


def checked_api_url(url):
    """只放行 https://api.github.com/… ：其他协议、其他主机、IP 字面量一律拒绝。"""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.netloc != API_HOST or parts.username or parts.password:
        raise SystemExit(f"拒绝访问 GitHub API 以外的地址：{url!r}")
    return url


def next_link(link_header):
    for part in link_header.split(","):
        match = re.match(r'\s*<([^>]+)>\s*;\s*rel="next"', part)
        if match:
            return match.group(1)
    return None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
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
    client = urllib.request.build_opener(NoRedirect)
    for n in range(3):
        try:
            with client.open(request, timeout=TIMEOUT) as response:
                return json.load(response), response.headers.get("Link", "")
        except OSError:
            if n == 2:
                raise
            time.sleep(2 ** n)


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


def asset_entry(release, asset):
    tag, name = release["tag_name"], asset["name"]
    url = f"{SOURCE_PAGE}/download/{tag}/{name}"
    digest = asset.get("digest") or ""
    if (url != asset.get("browser_download_url") or
            not re.fullmatch(r"sha256:[0-9a-f]{64}", digest) or
            asset.get("state") != "uploaded" or not isinstance(asset.get("size"), int) or asset["size"] <= 0):
        raise SystemExit(f"{tag} 的附件尚未就绪或下载地址、大小、摘要有误")
    return {"file": name, "size": asset["size"], "sha256": digest[7:], "url": url,
            "published_at": cn_date(release["published_at"]), "release_tag": tag}


def version(tag):
    return tuple(map(int, TAG.fullmatch(tag)[1][1:].split(".")))


def build(releases, changelog, previous=None):
    stable = [r for r in releases if not r.get("draft") and not r.get("prerelease")
              and r.get("published_at") and TAG.fullmatch(r["tag_name"]) and version(r["tag_name"]) != (40, 3, 5)]
    stable.sort(key=lambda r: (version(r["tag_name"]), r["published_at"]), reverse=True)
    assets, history = {}, []
    for r in stable:
        tag = r["tag_name"]
        ver, suffix = TAG.fullmatch(tag).groups()
        found = []
        for key, pattern in FILES.items():
            if suffix and not key.startswith(suffix):
                continue
            matches = [a for a in r["assets"] if a["name"] == pattern.format(ver[1:])]
            if len(matches) > 1:
                raise SystemExit(f"{tag} 便携包重复")
            if matches:
                found.append("Windows" if key == "windows_x64" else "macOS")
                if key not in assets:
                    assets[key] = asset_entry(r, matches[0])
        if tag == "v37.7.4":
            found = ["Windows", "macOS"]
        if not found and any(a["name"].lower().endswith(".zip") and platform_of(a["name"])
                             for a in r["assets"]):
            raise SystemExit(f"{tag} 便携包命名有变化，请先确认处理规则")
        history.append({"tag": tag, "published_at": cn_date(r["published_at"]), "platforms": found})
    if set(assets) != set(FILES):
        raise SystemExit("未能找到两个平台的便携版，保留旧页面")
    for k, old in (previous or {}).get("latest", {}).get("assets", {}).items():
        if old and version(assets[k]["release_tag"]) < version(old["release_tag"]):
            raise SystemExit(f"{k} 出现降级，请人工复核")
        if old and assets[k]["release_tag"] == old["release_tag"] and old.get("sha256") != assets[k]["sha256"]:
            raise SystemExit(f"{k} 同一标签的摘要发生变化，请人工复核")
    winners = {a["release_tag"] for a in assets.values()}
    current = next(r for r in history if r["tag"] in winners)
    latest = {"tag": TAG.fullmatch(current["tag"])[1], "published_at": current["published_at"],
              "url": SOURCE_PAGE + "/tag/" + current["tag"], "assets": assets}
    updates = entries(history, stable, changelog)
    if not any(u["kind"] == "withdrawn" and u["tag"] == "v40.3.5" for u in updates):
        raise SystemExit("源码日志未包含历史撤回信息，请核对数据格式")
    return {"_comment": COMMENT, "source": SOURCE_PAGE, "latest": latest, "releases": history,
            "updates": updates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="只比对，不写入")
    group.add_argument("--dry-run", action="store_true", help="只打印数据")
    parser.add_argument("--offline", action="store_true", help="用已提交的数据核对本地静态页面")
    args = parser.parse_args()
    data = json.loads(OUT.read_text(encoding="utf-8"))
    if not args.offline:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        source, _ = api_get(LOG_API, token)
        changelog = base64.b64decode(source["content"]).decode("utf-8-sig")
        data = build(fetch_releases(token), changelog, data)
    raw = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if args.dry_run:
        sys.stdout.write(raw)
        return
    targets = {OUT: raw}
    for name in ["index", "download", "updates"]:
        path = ROOT / "site" / (name + ".html")
        targets[path] = render(name, path.read_text(encoding="utf-8"), data)
    changed = [p for p, body in targets.items() if body != p.read_text(encoding="utf-8")]
    if changed and args.check:
        raise SystemExit("需要同步 " + ", ".join(p.name for p in changed))
    for p in changed:
        p.write_text(targets[p], encoding="utf-8", newline="\n")
        print("更新了", p.relative_to(ROOT))
    if not changed:
        print("版本、下载、校验值和更新记录一致")


if __name__ == "__main__":
    main()
