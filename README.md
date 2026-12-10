# PrivacyGuard 脱敏卫士 · 官网

PrivacyGuard（脱敏卫士）官网的源文件。

- 线上地址：<https://lizilaywer.github.io/privacyguard-site/>
- 软件仓库：<https://lizilaywer/PrivacyGuard>

一个纯静态的小网站，共三页（首页、下载页、隐私说明），不加载任何第三方字体、脚本和统计代码，
没有构建工具，也没有第三方依赖。

> **如果你是 AI 助手，或者第一次接手这个项目的协作者：请先读 [AGENTS.md](AGENTS.md)。**
>
> 那里有这个项目的全部协作规则：文件放在哪里、哪些文件是生成的、每次改动怎么留记录、怎么提交。
> 这个项目会由多个 AI 助手在多台电脑上修改，遵守这些规则，别人才知道你改了什么，也不会把你的改动当成垃圾清掉。

## 目录

| 目录 | 内容 | 进仓库 | 发布到线上 |
|---|---|---|---|
| `site/` | 网站本身，只有这个目录会发布 | 是 | **是** |
| `tools/` | 生成、检查、截图的脚本 | 是 | 否 |
| `capture/` | 软件实拍原图、虚构样例文档、导出结果、素材清单 | 部分 | 否 |
| `docs/` | 操作手册 `HANDBOOK.md`、开发记录 `DEVLOG.md` | 是 | 否 |
| `docs/internal/` | 设计计划书及其源文件（内部内容，换电脑时随整个文件夹拷贝） | 否 | 否 |
| `preview/` | 验收截图、计划书插图（过程文件） | 否 | 否 |
| `archive/` | 淘汰文件的留档 | 否 | 否 |

## 本地预览

在 `site/` 目录里起一个本地服务，再用浏览器打开：

```bash
cd site
python -m http.server 8765 --bind 127.0.0.1
```

然后访问 <http://127.0.0.1:8765/index.html>。直接双击 `site/index.html` 也能看，
只是版本信息会沿用页面里写好的静态内容。

## 发布

推送到 `main` 分支后，GitHub Actions 会先运行 `python tools/check_site.py`，通过后把 `site/` 目录发布到
GitHub Pages，一两分钟后生效。也可以在仓库的 Actions 页面手动运行「发布网站」。
发布前请读 [docs/HANDBOOK.md](docs/HANDBOOK.md) 的「发布流程」。

## 修改记录

- [`CHANGELOG.md`](CHANGELOG.md)：网站每一次变化
- [`docs/DEVLOG.md`](docs/DEVLOG.md)：为什么这样改、踩过的坑、没做完的事
- [`docs/HANDBOOK.md`](docs/HANDBOOK.md)：各种常见修改怎么做、截图流水线、环境依赖

## 说明

网站里的示例文档、截图里出现的人名、单位、地址、号码，全部是脚本生成的虚构内容。
