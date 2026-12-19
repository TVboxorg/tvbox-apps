[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

# TVBox 開源應用程式目錄（app.tvbox.org）

為電視盒子與 Android TV 精選的開源應用程式目錄：三語（繁體中文 / English / 简体中文）介紹、版本與 Star 每日同步 GitHub、下載直達開發者官方 Release。只收錄應用程式本身，不收錄盜版點播介面源、破解版與影視資源站。

線上站點：https://app.tvbox.org/tw/ · 英文版：https://app.tvbox.org/en/ · 簡體版：https://app.tvbox.org · 原始碼倉庫：https://github.com/TVboxorg/tvbox-apps · 主站：https://www.tvbox.org（電視盒子開源官網）

## 目錄規模

現收錄 198 個應用程式，分八類：點播 32、直播 11、電視遊戲 21、音樂電台 14、學習與健康 6、工具 45、檔案 26、系統 43。涵蓋播放器與媒體庫、IPTV 播放器與自建直播、遊戲模擬器與串流（只收模擬器/遊戲本身，遊戲需自備合法副本）、音樂 Podcast 電台、投射螢幕與遙控、下載與傳輸、檔案與相簿、瀏覽器、啟動器、輸入法、Root 與系統工具等。

## 特點

- 精選制：每個應用程式人工核實倉庫、授權條款與 Release，三語介紹原創撰寫（繁體由 OpenCC 台灣用語轉換預先產生）
- 資料保鮮：`build.py --sync` 每日從 GitHub API 同步版本、Star、授權條款（198 個應用程式按最久未同步輪替，每輪 50 個，失敗保留快取）
- 純靜態產生：無資料庫、無後端，任意靜態託管或 nginx 均可部署，SEO 友善（三語 hreflang、sitemap、OG、SoftwareApplication JSON-LD）
- 零相依性：Python 3 標準函式庫即可建置

## 快速開始

```bash
python3 build.py           # 用 data/cache.json 產生 dist/
python3 build.py --sync    # 先同步 GitHub 資料再產生（可選 GITHUB_TOKEN 提高限流）
```

把 `dist/` 部署到任意靜態伺服器即可。每日自動更新範例（crontab）：

```cron
20 4 * * * cd /path/to/tvbox-app && python3 build.py --sync >> sync.log 2>&1
```

## 收錄標準

1. 倉庫公開、授權條款為開源授權（MIT / GPL / Apache 等）
2. 有官方 Release 安裝包或官方下載頁，下載不經第三方打包站
3. 適用於電視盒子 / Android TV，或與盒子生態高度相關（檔案、投射螢幕、同步、系統工具）
4. 不收錄：盜版影視介面源、破解/解鎖版、影視資源站、含廣告劫持的二次打包

## 貢獻

推薦新應用程式：用倉庫的「應用收錄申請」Issue 範本提交（應用程式名稱/倉庫/分類/授權條款/下載方式/與盒子生態的關係）；或直接改 `apps.json` 提 PR（欄位說明見檔案內現有條目，中文介紹 250–330 字原創，勿抄 README 機器翻譯）。

## 授權條款

目錄程式碼採 MIT License。各應用程式版權歸其作者，授權條款見詳情頁標註。
