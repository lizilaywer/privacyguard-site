"""各脚本共用的一件事：找到本机的 PrivacyGuard 源码仓库。

重拍软件截图、整理素材要用到 PrivacyGuard 的源码。它在每台电脑上的位置不同，
所以不写在脚本里，而是写在 tools/local.env（每台电脑各一份，不进仓库）。
新电脑上照着 tools/local.env.example 复制一份，把路径改成自己的即可。

    from paths import privacyguard_repo
"""
import os
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent  # 项目根目录（也是 Git 仓库的根目录）
LOCAL_ENV = TOOLS / "local.env"


def read_local_env():
    """读 tools/local.env：每行 KEY=VALUE，# 开头的是注释，值两边的引号会去掉。"""
    values = {}
    if LOCAL_ENV.exists():
        for line in LOCAL_ENV.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def local_path(key, what):
    """取一项本机路径：环境变量优先，其次 tools/local.env；都没有就提示怎么配置。"""
    value = os.environ.get(key) or read_local_env().get(key)
    if not value:
        raise SystemExit(
            f"还没有配置{what}：请在 tools/local.env 里写一行 {key}=\"…\""
            "（照 tools/local.env.example 的样子；也可以先用环境变量临时指定）")
    return Path(value)


def privacyguard_repo():
    """PrivacyGuard 源码仓库在本机的位置。"""
    return local_path("PRIVACYGUARD_REPO", " PrivacyGuard 源码仓库的位置")
