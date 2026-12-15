# TVBox 开源应用目录（app.tvbox.org）

为电视盒子与 Android TV 精选的开源应用目录：中文原创介绍、版本与 Star 每日同步 GitHub、下载直达开发者官方 Release。只收录应用本身，不收录盗版点播接口源、破解版与影视资源站。

An open-source app directory for TV boxes and Android TV, in Chinese. App metadata (version, stars, license) syncs daily from the GitHub API; downloads link straight to each developer's official release. We host no binaries.

线上站点：https://app.tvbox.org · 源码仓库：https://github.com/TVboxorg/tvbox-apps · 主站：https://www.tvbox.org（电视盒子开源官网）

## 特点

- 精选制：每个应用人工核实仓库、许可证与 Release，中文介绍原创撰写
- 数据保鲜：`build.py --sync` 每日从 GitHub API 同步版本、Star、许可证，失败保留旧缓存
- 纯静态生成：无数据库、无后端，任意静态托管或 nginx 均可部署，SEO 友好（sitemap、OG、SoftwareApplication JSON-LD）
- 零依赖：Python 3 标准库即可构建

## 快速开始

```bash
python3 build.py           # 用 data/cache.json 生成 dist/
python3 build.py --sync    # 先同步 GitHub 数据再生成（可选 GITHUB_TOKEN 提高限流）
```

把 `dist/` 部署到任意静态服务器即可。每日自动更新示例（crontab）：

```cron
20 4 * * * cd /path/to/tvbox-app && python3 build.py --sync >> sync.log 2>&1
```

## 收录标准

1. 仓库公开、许可证为开源许可证（MIT / GPL / Apache 等）
2. 有官方 Release 安装包或官方下载页，下载不经第三方打包站
3. 适用于电视盒子 / Android TV，或与盒子生态强相关（文件、投屏、同步、系统工具）
4. 不收录：盗版影视接口源、破解/解锁版、影视资源站、含广告劫持的二次打包

## 贡献

推荐新应用：提 Issue 附仓库地址与推荐理由；或直接改 `apps.json` 提 PR（字段说明见文件内现有条目，中文介绍 300–500 字原创，勿抄 README 机翻）。

## 许可证

目录代码 MIT License。各应用版权归其作者，许可证见详情页标注。
