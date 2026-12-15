# TVBox 开源应用目录（app.tvbox.org）

为电视盒子与 Android TV 精选的开源应用目录：中文原创介绍、版本与 Star 每日同步 GitHub、下载直达开发者官方 Release。只收录应用本身，不收录盗版点播接口源、破解版与影视资源站。

An open-source app directory for TV boxes and Android TV, in Chinese. App metadata (version, stars, license) syncs daily from the GitHub API; downloads link straight to each developer's official release. We host no binaries.

线上站点：https://app.tvbox.org · 源码仓库：https://github.com/TVboxorg/tvbox-apps · 主站：https://www.tvbox.org（电视盒子开源官网）

## 目录规模

现收录 100 个应用，分五类：点播 18、直播 4、工具 32、文件 16、系统 30。涵盖播放器与媒体库、IPTV 播放器与自建直播、投屏遥控、下载与传输、文件与相册、浏览器、启动器、输入法、Root 与系统工具、游戏模拟器（只收模拟器本身，游戏需自备合法副本）等。

## 特点

- 精选制：每个应用人工核实仓库、许可证与 Release，中文介绍原创撰写
- 数据保鲜：`build.py --sync` 每日从 GitHub API 同步版本、Star、许可证（100 个应用按最久未同步轮转，每轮 25 个避开匿名限流），失败保留旧缓存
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

推荐新应用：用仓库的「应用收录申请」Issue 模板提交（应用名/仓库/分类/许可证/下载方式/与盒子生态关系）；或直接改 `apps.json` 提 PR（字段说明见文件内现有条目，中文介绍 250–330 字原创，勿抄 README 机翻）。

## 许可证

目录代码 MIT License。各应用版权归其作者，许可证见详情页标注。
