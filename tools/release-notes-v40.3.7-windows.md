Windows 便携版，与 v40.3.7（macOS）是同一个版本号，补上此前缺失的 Windows 安装包。

**为什么单独发一个发布**

v40.3.7 这个发布在 GitHub 上是不可变发布，无法再往里补附件，所以 Windows 包放在这个单独的发布里。

**与 macOS 版的差异**

本包基于提交 adb1169 构建。与 v40.3.7 标签（c28aa80）相比，运行时代码只多了一处修复：加载较旧的 config.json 时，自动补齐后来新增的嵌套设置项。其余部分相同。

**使用方法**

1. 下载后解压到任意文件夹。
2. 双击 `PrivacyGuard.exe` 启动。整个文件夹可以拷到其他电脑直接使用，不需要安装 Python 或其他依赖。
3. 首次打开会出现「Windows 已保护你的电脑」：点「更多信息」→「仍要运行」。安装包没有数字签名，所以系统会给出常规提醒；请只从本页面下载，并用下面的校验值核对文件。

**系统要求**：Windows 10 / 11，64 位。实测环境为 Windows 11。

**校验（SHA-256）**

```
000fef7ac7dccbac3e60dc346f52f37c2d9f976fc3f3ce99beb56ae12cda702d  PrivacyGuard-v40.3.7-Windows-Portable.zip
```

PowerShell：`Get-FileHash .\PrivacyGuard-v40.3.7-Windows-Portable.zip -Algorithm SHA256`

**使用边界**

这是辅助脱敏工具。自动识别可能漏判或误判，不能保证任意文档自动达到匿名化要求；对外分享前请人工复核导出的文件。

问题与反馈：https://github.com/lizilaywer/PrivacyGuard/issues （请使用虚构或充分匿名化的样本，不要上传真实案卷。）
