"""发布前检查：网站（site/）里不能有不该公开的东西，也不能有断链。

用法（在项目根目录）：
    python tools/check_site.py

全部通过时退出码为 0；任何一项不通过都会逐条列出，退出码为 1。
GitHub Actions 发布网站前会先运行这个脚本（见 .github/workflows/pages.yml）。
只检查、不修改任何文件，也不访问网络。
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PAGES = ["index.html", "download.html", "privacy.html", "updates.html"]
DOWNLOAD_PAGES = ["index.html", "download.html"]
PUBLIC_PAGES = DOWNLOAD_PAGES + ["updates.html"]

SITE_ORIGIN = "https://lizilaywer.github.io/privacyguard-site/"
GITHUB_DOWNLOAD_PREFIX = "https://github.com/lizilaywer/PrivacyGuard/releases/download/"
NETDISK_LINK = re.compile(r"^https://t3\.znas\.cn/[A-Za-z0-9]+$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

TEXT_SUFFIXES = {".html", ".css", ".js", ".json", ".svg", ".txt", ".xml", ".webmanifest"}
ALLOWED_SUFFIXES = TEXT_SUFFIXES | {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff2"}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

# 出现在 site/ 里就说明有东西不该公开：本机地址、用户目录、占位状态、密钥、内部过程文件
FORBIDDEN = [
    (re.compile(r"127\.0\.0\.1|localhost|\bfile://"), "本机地址"),
    (re.compile(r"[A-Za-z]:(?:\\\\|\\|/)+Users(?:\\\\|\\|/)+|/Users/|/home/"), "用户目录路径"),
    (re.compile(r"prototype/"), "旧的 prototype 目录名"),
    (re.compile(r"class=\"draft\"|文案草稿|待你确认|筹备中"), "未完成的占位内容"),
    (re.compile(r"BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}"), "密钥"),
    (re.compile(r"提取自诉讼文书卷|person_name_eval"), "真实案卷的文件名"),
]


class Page(HTMLParser):
    """一次解析收集：id、标签配对、本地引用、链接、页头信息。"""

    def __init__(self, path):
        super().__init__(convert_charrefs=False)
        self.path = path
        self.ids = {}
        self.refs = []
        self.links = []
        self.meta = {}
        self.canonical = None
        self.stack = []
        self.errors = []

    def _attrs(self, tag, attrs, line):
        attrs = {key: value or "" for key, value in attrs}
        if "id" in attrs:
            self.ids.setdefault(attrs["id"], []).append(line)
        for key in ("href", "src"):
            if key in attrs:
                self.refs.append((key, attrs[key], line, tag))
        if tag == "a":
            self.links.append((attrs.get("href", ""), attrs.get("target", ""), attrs.get("rel", ""), line))
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href", "")
        if tag == "meta":
            name = attrs.get("property") or attrs.get("name") or ""
            self.meta[name] = attrs.get("content", "")

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        self._attrs(tag, attrs, line)
        if tag not in VOID_TAGS:
            self.stack.append((tag, line))

    def handle_startendtag(self, tag, attrs):
        self._attrs(tag, attrs, self.getpos()[0])

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
            return
        self.errors.append(f"</{tag}>（第 {self.getpos()[0]} 行）与最近的开始标签 <{self.stack[-1][0] if self.stack else '无'}> 不配对")
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                return


def rel(path):
    return path.relative_to(ROOT).as_posix()


def parse_all():
    pages = {}
    for name in PAGES:
        parser = Page(SITE / name)
        parser.feed((SITE / name).read_text(encoding="utf-8"))
        parser.close()
        pages[name] = parser
    return pages


def check_markup(pages):
    problems = []
    for name, page in pages.items():
        problems += [f"{rel(page.path)}：标签{error}" for error in page.errors]
        problems += [f"{rel(page.path)}：<{tag}>（第 {line} 行）没有闭合" for tag, line in page.stack]
        problems += [f"{rel(page.path)}：id 重复：{key}（第 {'、'.join(map(str, lines))} 行）"
                     for key, lines in page.ids.items() if len(lines) > 1]
    return problems


def check_cache_keys(pages):
    problems = []
    for kind in ("css", "js"):
        versions = set()
        for name, page in pages.items():
            found = [value for key, value, _, tag in page.refs if re.fullmatch(rf"assets/({kind})/site\.{kind}\?v=\d+", value)]
            if len(found) != 1:
                problems.append(f"{rel(page.path)}：应当恰好引用一次 assets/{kind}/site.{kind}?v=数字，实际是 {found}")
            versions.update(found)
        if len(versions) > 1:
            problems.append(f"各页面的 site.{kind} 缓存键不一致：{sorted(versions)}")
    return problems


def check_references(pages):
    """本地引用（href/src、样式里的 url()、脚本 fetch 的文件）都必须存在；带锚点的要指向真实存在的 id。"""
    problems = []
    count = 0
    for name, page in pages.items():
        for _kind, value, line, _tag in page.refs:
            parts = urlsplit(value)
            if parts.scheme or parts.netloc:
                continue  # 外部地址交给 check_links
            count += 1
            target, fragment = page, unquote(parts.fragment)
            if parts.path:
                local = (SITE / unquote(parts.path)).resolve()
                if not local.is_relative_to(SITE.resolve()):
                    problems.append(f"{rel(page.path)}：第 {line} 行引用了站点目录以外的文件：{value}")
                    continue
                if local.is_dir():
                    local = local / "index.html"
                if not local.is_file():
                    problems.append(f"{rel(page.path)}：第 {line} 行引用的文件不存在：{value}")
                    continue
                if not fragment:
                    continue
                target = pages.get(local.name)
                if target is None:
                    problems.append(f"{rel(page.path)}：第 {line} 行的锚点指向没有检查过的页面：{value}")
                    continue
            if fragment and fragment not in target.ids:
                problems.append(f"{rel(page.path)}：第 {line} 行的锚点在 {target.path.name} 里不存在：#{fragment}")
    for css in sorted(SITE.rglob("*.css")):
        for value in re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", css.read_text(encoding="utf-8")):
            if value.startswith(("data:", "http:", "https:", "#")):
                continue
            count += 1
            if not (css.parent / unquote(urlsplit(value).path)).is_file():
                problems.append(f"{rel(css)}：样式里引用的文件不存在：{value}")
    for js in sorted(SITE.rglob("*.js")):
        for value in re.findall(r"fetch\(\s*['\"]([^'\"]+)['\"]", js.read_text(encoding="utf-8")):
            count += 1
            if not (SITE / unquote(urlsplit(value).path)).is_file():
                problems.append(f"{rel(js)}：脚本读取的文件不存在：{value}")
    return problems, count


def check_private_info():
    problems = []
    for path in sorted(SITE.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), 1):
            for pattern, label in FORBIDDEN:
                if pattern.search(line):
                    problems.append(f"{rel(path)}：第 {line_no} 行有{label}：{line.strip()[:80]}")
    return problems


def check_published_files():
    problems = []
    for path in sorted(SITE.rglob("*")):
        if not path.is_file():
            continue
        name = path.name
        if name.startswith((".", "_")) or name.endswith(("~", ".tmp", ".pyc", ".py", ".map", ".log")) or name in ("Thumbs.db", "Desktop.ini"):
            problems.append(f"{rel(path)}：不该发布的文件")
        elif path.suffix.lower() not in ALLOWED_SUFFIXES:
            problems.append(f"{rel(path)}：不在允许发布的文件类型里")
        if path.suffix.lower() == ".json" and path != SITE / "assets" / "data" / "releases.json":
            problems.append(f"{rel(path)}：站点里只允许 assets/data/releases.json 一个数据文件")
    return problems


def check_meta(pages):
    problems = []
    for name in PUBLIC_PAGES:
        page = pages[name]
        if page.meta.get("robots", "") == "noindex":
            problems.append(f"{rel(page.path)}：公开页面不能带 noindex")
        if page.canonical != SITE_ORIGIN + ("" if name == "index.html" else name):
            problems.append(f"{rel(page.path)}：canonical 应为 {SITE_ORIGIN}{'' if name == 'index.html' else name}，实际是 {page.canonical!r}")
        if page.meta.get("og:url") != page.canonical:
            problems.append(f"{rel(page.path)}：og:url 应与 canonical 相同，实际是 {page.meta.get('og:url')!r}")
        image = page.meta.get("og:image", "")
        if not image.startswith(SITE_ORIGIN) or not (SITE / image[len(SITE_ORIGIN):]).is_file():
            problems.append(f"{rel(page.path)}：og:image 应为站点上的绝对地址，实际是 {image!r}")
        if not page.meta.get("description") or not page.meta.get("og:title"):
            problems.append(f"{rel(page.path)}：缺少 description 或 og:title")
    if pages["privacy.html"].meta.get("robots") != "noindex":
        problems.append("site/privacy.html：隐私说明页必须带 noindex")
    return problems


def check_links(pages):
    problems, hosts = [], set()
    for name, page in pages.items():
        for href, target, rel_attr, line in page.links:
            if not href:
                problems.append(f"{rel(page.path)}：第 {line} 行有空链接")
                continue
            parts = urlsplit(href)
            if parts.scheme in ("http", "https"):
                if parts.scheme != "https":
                    problems.append(f"{rel(page.path)}：第 {line} 行的外部链接不是 https：{href}")
                if target == "_blank" and "noopener" not in rel_attr:
                    problems.append(f"{rel(page.path)}：第 {line} 行新窗口打开的链接缺少 rel=\"noopener\"：{href}")
                hosts.add(parts.hostname or "")
            elif parts.scheme and parts.scheme not in ("mailto", "data"):
                problems.append(f"{rel(page.path)}：第 {line} 行的链接协议异常：{href}")
    return problems, sorted(hosts)


def check_releases(pages):
    problems = []
    path = SITE / "assets" / "data" / "releases.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return [f"site/assets/data/releases.json 不是合法的 JSON：{error}"]
    latest = data.get("latest")
    if not isinstance(latest, dict) or not isinstance(data.get("releases"), list):
        return ["site/assets/data/releases.json：缺少 latest 或 releases"]
    if not re.fullmatch(r"v\d+(\.\d+)*[a-z0-9.-]*", str(latest.get("tag", ""))) or not DATE.match(str(latest.get("published_at", ""))):
        problems.append(f"releases.json：latest 的版本号或日期格式不对：{latest.get('tag')!r} {latest.get('published_at')!r}")
    for release in data["releases"]:
        if not isinstance(release, dict) or not DATE.match(str(release.get("published_at", ""))) or not release.get("tag"):
            problems.append(f"releases.json：releases 里有条目缺 tag 或日期：{str(release)[:80]}")
    assets = latest.get("assets") or {}
    for platform, attr in (("macos_arm64", "mac"), ("windows_x64", "win")):
        asset = assets.get(platform)
        if not isinstance(asset, dict):
            problems.append(f"releases.json：缺少 {platform} 便携包")
            continue
        sha = asset.get("sha256")
        valid = (
            isinstance(asset.get("file"), str) and isinstance(asset.get("size"), int) and asset["size"] > 0
            and re.fullmatch(r"v\d+\.\d+\.\d+(?:-windows|-macos)?", str(asset.get("release_tag", "")))
            and re.fullmatch(r"[A-Za-z0-9._-]+\.zip", asset["file"])
            and asset.get("url") == GITHUB_DOWNLOAD_PREFIX + asset["release_tag"] + "/" + asset["file"]
            and SHA256.fullmatch(str(sha)) and DATE.match(str(asset.get("published_at", "")))
        )
        if not valid:
            problems.append(f"releases.json：latest.assets.{platform} 的内容不完整或下载地址不是 GitHub 地址")
            continue
        for name in DOWNLOAD_PAGES:
            page = pages[name]
            static = {value for key, value, _, tag in page.refs if tag == "a" and value.startswith(GITHUB_DOWNLOAD_PREFIX)}
            if asset["url"] not in static:
                problems.append(f"{rel(page.path)}：{attr} 的静态下载链接与 releases.json 不一致（页面里找不到 {asset['url']}）")
            if sha and sha not in page.path.read_text(encoding="utf-8"):
                problems.append(f"{rel(page.path)}：{platform} 的 SHA-256 与 releases.json 不一致")
    return problems


def check_domestic(pages):
    """国内网盘地址写死在两个页面里，这里保证两处一致；首页展示的校验值，下载页也必须有。"""
    problems = []
    links = {name: {href for href, _, _, _ in pages[name].links if "znas" in href} for name in DOWNLOAD_PAGES}
    shas = {name: set(re.findall(r"\b[0-9a-f]{64}\b", pages[name].path.read_text(encoding="utf-8"))) for name in DOWNLOAD_PAGES}
    for name in DOWNLOAD_PAGES:
        for link in links[name]:
            if not NETDISK_LINK.match(link):
                problems.append(f"{rel(pages[name].path)}：国内下载地址格式不对：{link}")
            if link not in links[other(name)]:
                problems.append(f"site/{name} 里的国内下载地址 {link} 在 site/{other(name)} 里没有")
    for sha in shas["index.html"] - shas["download.html"]:
        problems.append(f"首页里的校验值 {sha[:12]}… 在下载页里没有")
    return problems


def other(name):
    return "download.html" if name == "index.html" else "index.html"


def collect():
    """返回 (问题列表, 检查过的本地引用数, 外部主机列表)。"""
    missing = [name for name in PAGES if not (SITE / name).is_file()]
    if missing:
        raise FileNotFoundError("缺少页面：" + "、".join(missing))
    pages = parse_all()
    ref_problems, ref_count = check_references(pages)
    link_problems, hosts = check_links(pages)
    problems = (
        check_markup(pages) + check_cache_keys(pages) + ref_problems
        + check_private_info() + check_published_files() + check_meta(pages)
        + link_problems + check_releases(pages) + check_domestic(pages)
    )
    return problems, ref_count, hosts


def main():
    problems, ref_count, hosts = collect()
    files = sum(1 for path in SITE.rglob("*") if path.is_file())
    print(f"站点文件 {files} 个，检查了 {ref_count} 处本地引用；外部链接的主机：{', '.join(hosts)}")
    for problem in problems:
        print("✗ " + problem)
    print("全部通过" if not problems else f"共 {len(problems)} 处问题")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
