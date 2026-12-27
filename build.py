#!/usr/bin/env python3
"""TVBox 开源应用目录：同步 GitHub 数据并生成三语静态站（简体 / 英文 / 繁体）。

用法:
  python3 build.py            # 用 data/cache.json 生成 dist/
  python3 build.py --sync     # 先从 GitHub API 同步版本/Star/许可证，再生成
环境变量 GITHUB_TOKEN 可选；无 token 时匿名限流 60 次/小时。
200 个应用每轮只同步最久未同步的 SYNC_LIMIT 个（默认 50，约 100 次请求，
匿名额度下可能中途限流，失败保留旧缓存、已同步的不回滚），4 天轮完一圈。
繁体字段（*_tw）由 OpenCC s2twp 预转换存入 apps.json，构建本身零依赖。
"""
import argparse, hashlib, html, json, os, shutil, sys, urllib.request, urllib.error
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

LANGS = {
    "zh": {"prefix": "", "html_lang": "zh-CN", "meta_lang": "zh-CN"},
    "en": {"prefix": "/en", "html_lang": "en", "meta_lang": "en"},
    "tw": {"prefix": "/tw", "html_lang": "zh-TW", "meta_lang": "zh-TW"},
}
CAT_EN = {"点播": "Video", "直播": "Live TV", "电视游戏": "TV Games", "音乐电台": "Music & Radio",
          "学习与健康": "Learning & Health", "工具": "Tools", "文件": "Files", "系统": "System"}
CAT_TW = {"点播": "點播", "直播": "直播", "电视游戏": "電視遊戲", "音乐电台": "音樂電台",
          "学习与健康": "學習與健康", "工具": "工具", "文件": "檔案", "系统": "系統"}
UI = {
    "zh": dict(logo_span="开源应用", nav_home="首页", nav_dir="应用", nav_live="直播源", nav_vod="点播接口", nav_forum="社区", nav_tut="知识教程",
               nav_gh="GitHub 开源", h1="电视盒子开源应用目录",
               hero="为 TVBox 与 Android TV 精选 {n} 个正版开源应用：中文介绍、版本每日同步、下载直达开发者官方 Release。只收录应用本身，不碰盗版接口与破解版。",
               search_ph="搜索应用，如 SmartTube、文件、投屏", all="全部", more="加载更多应用",
               more_left="加载更多应用（还剩 {n} 个）", empty="没有匹配的应用，换个关键词试试。",
               see_dl="见官方下载", icon_alt="{name} 图标", banner_alt="{name} GitHub 仓库预览图", screen_alt="{name} 界面截图", screen_cap="界面截图来自 {name} 官方仓库 README（{repo}），版权归原项目所有。",
               crumb_dir="应用目录", version="版本", updated="更新", license="开源许可证",
               about="这个应用怎么样", install="安装要点", dl_btn="官方下载（GitHub Release）",
               dl_btn_repo="查看仓库下载", dl_btn_official="官方下载",
               forum_btn="网盘下载（论坛）",
               forum_note="网盘链接为论坛网友分享，版本可能滞后，请优先官方下载。",
               baidu_btn="百度网盘下载", quark_btn="夸克网盘下载", quark_btn_split="夸克网盘下载（分卷）",
               quark_split_note="夸克为分卷压缩包：把文件夹内所有分卷下载到同一目录后解压 .zip；也可直接用百度网盘的完整文件。",
               baidu_note="百度网盘为本站镜像的官方安装包（{ver}，同步于 {date}），与官方 Release 一致；新版发布后镜像可能短暂滞后。",
               src_btn="查看源码仓库", short_title="在电视上下载这个应用", short_step1="电视打开浏览器或 Downloader，输入这个短地址，就会打开本页下载：", short_step2="或用手机扫二维码打开本页，再把下载链接发到电视。", short_copy="点按复制", short_copied="已复制 ✓",
               note="下载链接直达开发者官方发布页，本站不托管安装包。安装前请核对架构（多数盒子为 arm64-v8a）。",
               foot1="本站只做开源应用的目录与版本同步，下载直达开发者官方 Release，不托管任何安装包，不收录盗版接口与破解版。",
               foot2="TVBox.org 电视盒子开源官网", cross="装好播放器后：直播频道去直播源订阅，点播配置去点播接口复制。", foot3="应用数据来自 GitHub API，每日同步 · 目录代码开源（MIT）",
               site_name="TVBox 开源应用",
               title_home="TVBox 开源应用 - 电视盒子与 Android TV 开源应用目录",
               desc_home="为电视盒子与 Android TV 精选的开源应用目录：中文介绍、版本同步、下载直达开发者官方 Release。",
               plat_all="全部平台", plat_label="平台", cat_label="功能", by_device="按设备找",
               plat_note="网盘已补各平台官方包，按钮标注所含平台；无包平台请走上方官方下载或 App Store。",
               nd_has="网盘含 {plats} 版官方包。", nd_missing="{plats} 版网盘无包，请走上方官方下载或 App Store。", nd_quark_pend="夸克大包分卷续传中，{plats} 版暂缺，先用百度网盘完整包。", nd_no_quark="夸克暂无镜像，只有百度网盘。", nd_card_has="网盘含 {plat} 版", nd_card_miss="{plat} 版走官方下载", nd_btn="含 {plats} 版",
               supports="支持平台", plat_h1="{plat} 能装的开源应用",
               plat_intro="目录 {total} 个应用里，这 {n} 个有官方 {plat} 版。下载直达开发者官方 Release；网盘已补各平台官方包，卡片标注网盘是否含 {plat} 版，无包的走官方下载。",
               plat_title="{plat} 开源应用 - TVBox 开源应用目录",
               plat_desc="{n} 个有官方 {plat} 版的开源应用：中文介绍、版本每日同步、下载直达开发者官方 Release。",
               not_found="页面不存在", back="回应用目录"),
    "en": dict(logo_span="Open-Source Apps", nav_home="Home", nav_dir="Apps", nav_live="Live TV", nav_vod="VOD Config", nav_forum="Community", nav_tut="Tutorials",
               nav_gh="GitHub", h1="Open-Source Apps for TV Boxes & Android TV",
               hero="{n} hand-picked open-source apps for TVBox and Android TV: English write-ups, versions synced daily, downloads straight from each developer's official GitHub release. Apps only — no pirated sources, no cracked builds.",
               search_ph="Search apps, e.g. SmartTube, files, casting", all="All", more="Load more apps",
               more_left="Load more apps ({n} left)", empty="No matching apps. Try another keyword.",
               see_dl="See official download", icon_alt="{name} icon", banner_alt="{name} GitHub repository preview", screen_alt="{name} interface screenshot", screen_cap="Screenshot from the official {name} repository README ({repo}); copyright the original project.",
               crumb_dir="App Directory", version="Version", updated="Updated", license="Open-source license",
               about="What it's like", install="Install notes", dl_btn="Official download (GitHub Release)",
               dl_btn_repo="Download via repository", dl_btn_official="Official download",
               forum_btn="Netdisk mirror (forum)",
               forum_note="The netdisk link is shared by forum members and may lag behind; prefer the official download.",
               baidu_btn="Baidu Netdisk download", quark_btn="Quark Netdisk download", quark_btn_split="Quark download (split archive)",
               quark_split_note="The Quark mirror is a split archive: download every part in the folder to one directory, then unzip the .zip; or use the complete file on Baidu Netdisk.",
               baidu_note="Baidu Netdisk mirror of the official package ({ver}, synced {date}); it may lag briefly after a new release.",
               src_btn="Source repository", short_title="Get this app on your TV", short_step1="On the TV, open the browser or Downloader and type this short address to open this page:", short_step2="Or scan the QR code with your phone to open this page, then send the download link to your TV.", short_copy="Tap to copy", short_copied="Copied ✓",
               note="Downloads go straight to the developer's official release page; we host no binaries. Check the CPU architecture first (most TV boxes are arm64-v8a).",
               foot1="A directory of open-source apps with daily version sync. Downloads link to official releases only — we host no installers and list no pirated sources or cracked builds.",
               foot2="TVBox.org — the TV box open-source home", cross="After installing a player: get live channels from Live TV, and the VOD config from VOD Config.", foot3="App data from the GitHub API, synced daily · Directory code is open source (MIT)",
               site_name="TVBox Open-Source Apps",
               title_home="TVBox Open-Source Apps — App Directory for TV Boxes & Android TV",
               desc_home="Hand-picked open-source apps for TV boxes and Android TV: English write-ups, daily version sync, downloads straight from official GitHub releases.",
               plat_all="All platforms", plat_label="Platform", cat_label="Category", by_device="Browse by device",
               plat_note="Netdisk mirrors now carry official packages per platform (see button labels); platforms without a mirror package use the official download or App Store above.",
               nd_has="Netdisk mirror includes official {plats} packages.", nd_missing="No netdisk package for {plats} — use the official download or App Store above.", nd_quark_pend="Quark large packages are still uploading in split parts ({plats} pending); use the complete Baidu package for now.", nd_no_quark="No Quark mirror yet — Baidu Netdisk only.", nd_card_has="Netdisk: {plat}", nd_card_miss="{plat}: official download", nd_btn="incl. {plats}",
               supports="Platforms", plat_h1="Open-source apps for {plat}",
               plat_intro="{n} of the {total} apps in this directory ship an official {plat} build. Downloads go to the developer's official release; netdisk mirrors carry per-platform official packages — cards mark whether the mirror includes {plat}.",
               plat_title="{plat} Open-Source Apps - TVBox App Directory",
               plat_desc="{n} open-source apps with an official {plat} build: English write-ups, daily version sync, downloads from official releases.",
               not_found="Page not found", back="Back to the directory"),
    "tw": dict(logo_span="開源應用", nav_home="首頁", nav_dir="應用", nav_live="直播源", nav_vod="點播接口", nav_forum="社群", nav_tut="知識教程",
               nav_gh="GitHub 開源", h1="電視盒子開源應用目錄",
               hero="為 TVBox 與 Android TV 精選 {n} 個正版開源應用：繁體介紹、版本每日同步、下載直達開發者官方 Release。只收錄應用本身，不碰盜版介面與破解版。",
               search_ph="搜尋應用，如 SmartTube、檔案、投屏", all="全部", more="載入更多應用",
               more_left="載入更多應用（還剩 {n} 個）", empty="沒有符合的應用，換個關鍵字試試。",
               see_dl="見官方下載", icon_alt="{name} 圖示", banner_alt="{name} GitHub 倉庫預覽圖", screen_alt="{name} 介面截圖", screen_cap="介面截圖來自 {name} 官方倉庫 README（{repo}），版權歸原專案所有。",
               crumb_dir="應用目錄", version="版本", updated="更新", license="開源授權",
               about="這個應用怎麼樣", install="安裝要點", dl_btn="官方下載（GitHub Release）",
               dl_btn_repo="查看倉庫下載", dl_btn_official="官方下載",
               forum_btn="網盤下載（論壇）",
               forum_note="網盤連結為論壇網友分享，版本可能滯後，請優先官方下載。",
               baidu_btn="百度網盤下載", quark_btn="夸克網盤下載", quark_btn_split="夸克網盤下載（分卷）",
               quark_split_note="夸克為分卷壓縮包：把資料夾內所有分卷下載到同一目錄後解壓 .zip；也可直接用百度網盤的完整檔案。",
               baidu_note="百度網盤為本站鏡像的官方安裝包（{ver}，同步於 {date}），與官方 Release 一致；新版發布後鏡像可能短暫滯後。",
               src_btn="查看原始碼倉庫", short_title="在電視上下載這個應用", short_step1="電視打開瀏覽器或 Downloader，輸入這個短地址，就會打開本頁下載：", short_step2="或用手機掃 QR Code 打開本頁，再把下載連結傳到電視。", short_copy="點按複製", short_copied="已複製 ✓",
               note="下載連結直達開發者官方發布頁，本站不託管安裝包。安裝前請核對架構（多數盒子為 arm64-v8a）。",
               foot1="本站只做開源應用的目錄與版本同步，下載直達開發者官方 Release，不託管任何安裝包，不收錄盜版介面與破解版。",
               foot2="TVBox.org 電視盒子開源官網", cross="裝好播放器後：直播頻道去直播源訂閱，點播配置去點播接口複製。", foot3="應用資料來自 GitHub API，每日同步 · 目錄程式碼開源（MIT）",
               site_name="TVBox 開源應用",
               title_home="TVBox 開源應用 - 電視盒子與 Android TV 開源應用目錄",
               desc_home="為電視盒子與 Android TV 精選的開源應用目錄：繁體介紹、版本同步、下載直達開發者官方 Release。",
               plat_all="全部平台", plat_label="平台", cat_label="功能", by_device="按裝置找",
               plat_note="網盤已補各平台官方包，按鈕標註所含平台；無包平台請走上方官方下載或 App Store。",
               nd_has="網盤含 {plats} 版官方包。", nd_missing="{plats} 版網盤無包，請走上方官方下載或 App Store。", nd_quark_pend="夸克大包分卷續傳中，{plats} 版暫缺，先用百度網盤完整包。", nd_no_quark="夸克暫無鏡像，只有百度網盤。", nd_card_has="網盤含 {plat} 版", nd_card_miss="{plat} 版走官方下載", nd_btn="含 {plats} 版",
               supports="支援平台", plat_h1="{plat} 能裝的開源應用",
               plat_intro="目錄 {total} 個應用裡，這 {n} 個有官方 {plat} 版。下載直達開發者官方 Release；網盤已補各平台官方包，卡片標註網盤是否含 {plat} 版，無包的走官方下載。",
               plat_title="{plat} 開源應用 - TVBox 開源應用目錄",
               plat_desc="{n} 個有官方 {plat} 版的開源應用：繁體介紹、版本每日同步、下載直達開發者官方 Release。",
               not_found="頁面不存在", back="回應用目錄"),
}

# 平台分类 2026-12-27：多选标签与功能分类并存；apps.json platforms 人工标注，
# sync 存 Release 资产名后自动补桌面/iOS（冲突纠错表 PLATFORM_REMOVE）
PLATFORMS = ["android-tv", "android-phone", "ios", "apple-tv", "windows", "macos", "linux", "web"]
PLAT_LABEL = {
 "zh": {"android-tv": "Android电视", "android-phone": "安卓手机", "ios": "iPhone/iPad", "apple-tv": "Apple TV",
        "windows": "Windows", "macos": "macOS", "linux": "Linux", "web": "网页/自托管"},
 "en": {"android-tv": "Android TV", "android-phone": "Android Phone", "ios": "iPhone/iPad", "apple-tv": "Apple TV",
        "windows": "Windows", "macos": "macOS", "linux": "Linux", "web": "Web / Self-hosted"},
 "tw": {"android-tv": "Android電視", "android-phone": "安卓手機", "ios": "iPhone/iPad", "apple-tv": "Apple TV",
        "windows": "Windows", "macos": "macOS", "linux": "Linux", "web": "網頁/自架"},
}
PLAT_LANDING = ["windows", "macos", "android-phone", "ios", "linux", "web"]  # Apple TV/Android电视只做标签
PLAT_SEARCH = {"android-tv": "android tv 电视 盒子 tvbox", "android-phone": "android 手机 安卓",
               "ios": "ios iphone ipad 苹果", "apple-tv": "apple tv tvos 苹果电视",
               "windows": "windows win 电脑", "macos": "macos mac 苹果电脑", "linux": "linux",
               "web": "web 网页 自托管 docker nas"}
PLATFORM_REMOVE = {"kernelsu": ["windows", "macos", "linux"], "sunshine": ["android-phone"]}

def auto_platforms(assets):
    import re as _re
    out = set()
    for name in assets or []:
        n = name.lower()
        if n.endswith((".sha256", ".sha512", ".sig", ".asc", ".txt", ".json", ".blockmap", ".yml", ".yaml")):
            continue
        if n.endswith((".exe", ".msi", ".msix", ".appx")) or (_re.search(r"(?<![a-z])win(dows|32|64|-|_|\.)", n) and "darwin" not in n):
            out.add("windows")
        if n.endswith((".dmg", ".pkg")) or "macos" in n or "darwin" in n or _re.search(r"(?<![a-z])osx", n) or "-mac" in n or "_mac" in n:
            out.add("macos")
        if n.endswith((".appimage", ".deb", ".rpm", ".flatpak")) or "linux" in n:
            out.add("linux")
        if n.endswith(".ipa") or _re.search(r"(?<![a-z])ios(?![a-z])", n):
            out.add("ios")
    return out

def app_platforms(app, cache_entry):
    plats = set(app.get("platforms") or [])
    plats |= auto_platforms((cache_entry or {}).get("assets"))
    plats -= set(PLATFORM_REMOVE.get(app["slug"], []))
    return [x for x in PLATFORMS if x in plats]

def short_code(slug):
    # gap3 2026-12-21: stable numeric short code, whitelist in www go.php
    return str(30000 + int(hashlib.md5(slug.encode()).hexdigest()[:8], 16) % 60000)

def load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default

def gh(path):
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"User-Agent": "tvbox-app-store", "Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def sync(apps, cache):
    limit = int(os.environ.get("SYNC_LIMIT", "50"))
    queue = sorted(apps, key=lambda a: cache.get(a["slug"], {}).get("synced_at", ""))
    if len(queue) > limit:
        print(f"[sync] {len(apps)} apps, this run syncs {limit} oldest")
        queue = queue[:limit]
    for app in queue:
        slug, repo = app["slug"], app["repo"]
        entry = cache.get(slug, {})
        try:
            d = gh(f"/repos/{repo}")
            entry["stars"] = d.get("stargazers_count", entry.get("stars", 0))
            lic = (d.get("license") or {}).get("spdx_id") or ""
            entry["license"] = lic if lic and lic != "NOASSERTION" else entry.get("license", "开源许可证")
            entry["pushed_at"] = (d.get("pushed_at") or "")[:10]
        except Exception as e:
            print(f"[sync] {repo} repo failed: {e}", file=sys.stderr)
        try:
            rel = gh(f"/repos/{repo}/releases/latest")
            entry["version"] = rel.get("tag_name", entry.get("version", ""))
            entry["updated"] = (rel.get("published_at") or "")[:10] or entry.get("updated", "")
            entry["release_url"] = rel.get("html_url", "")
            entry["no_release"] = False
            entry["assets"] = [a.get("name", "") for a in rel.get("assets") or []]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                # 仓库无 Release：标记降级，构建时下载按钮改指仓库主页，
                # 避免跳到空的 /releases 页（GitHub App 显示「无结果」）。
                entry["version"] = ""
                entry["release_url"] = ""
                entry["no_release"] = True
            else:
                print(f"[sync] {repo} release failed: {e}", file=sys.stderr)
        except Exception as e:
            print(f"[sync] {repo} release failed: {e}", file=sys.stderr)
        for kind, url in [("icons", f"https://github.com/{repo.split('/')[0]}.png?size=128"),
                          ("banners", f"https://opengraph.githubassets.com/1/{repo}")]:
            try:
                d = ROOT / "assets" / kind; d.mkdir(parents=True, exist_ok=True)
                req = urllib.request.Request(url, headers={"User-Agent": "tvbox-app-store"})
                data = urllib.request.urlopen(req, timeout=20).read()
                if len(data) > 500: (d / f"{slug}.png").write_bytes(data)
            except Exception as e:
                print(f"[sync] {slug} {kind} failed: {e}", file=sys.stderr)
        entry["synced_at"] = date.today().isoformat()
        cache[slug] = entry
        print(f"[sync] {slug}: stars={entry.get('stars')} version={entry.get('version') or '-'}")
    (ROOT / "data" / "cache.json").write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return cache

def esc(s): return html.escape(str(s or ""), quote=True)
def stars_fmt(n):
    n = int(n or 0)
    return f"{n/1000:.1f}k" if n >= 10000 else str(n)

def field(app, lang, key):
    if lang == "zh":
        return app.get(key, "")
    return app.get(f"{key}_{lang}") or app.get(key, "")

def cat_label(cat, lang):
    if lang == "en": return CAT_EN.get(cat, cat)
    if lang == "tw": return CAT_TW.get(cat, cat)
    return cat

def alternates(site, path):
    """path 以 / 开头（简体路径），生成 hreflang 三语 + x-default。"""
    out = []
    for lang, cfg in LANGS.items():
        out.append(f'<link rel="alternate" hreflang="{cfg["html_lang"]}" href="{site["domain"]}{cfg["prefix"]}{path}">')
    out.append(f'<link rel="alternate" hreflang="x-default" href="{site["domain"]}{path}">')
    return "".join(out)

def head(title, desc, url, site, lang, path, extra=""):
    ui, cfg = UI[lang], LANGS[lang]
    p = cfg["prefix"]
    switch = " · ".join(
        '<a data-lang="%s" href="%s%s"%s>%s</a>' % (l, LANGS[l]["prefix"], path,
            ' class="on" aria-current="true"' if l == lang else "", label)
        for l, label in [("zh", "中文"), ("en", "EN"), ("tw", "繁體")])
    return f"""<!DOCTYPE html>
<html lang="{cfg['html_lang']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta name="language" content="{cfg['meta_lang']}">
<link rel="canonical" href="{esc(url)}">
{alternates(site, path)}
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{esc(url)}">
<meta property="og:site_name" content="{esc(ui['site_name'])}">
<link rel="icon" href="{esc(site['main_site'])}/favicon.ico">
<link rel="apple-touch-icon" href="{esc(site['main_site'])}/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/style.css?v=20261227c">{extra}</head><body>
<header class="top"><a class="logo" href="{p}/">TVBox <span>{esc(ui['logo_span'])}</span></a>
<nav><a href="{esc(site['main_site'])}/">{esc(ui['nav_home'])}</a><a class="on" aria-current="page" href="{p}/">{esc(ui['nav_dir'])}</a><a href="https://yuan.tvbox.org{p}/">{esc(ui['nav_live'])}</a><a href="{esc(site['main_site'])}{p}/portal/">{esc(ui['nav_vod'])}</a><a href="{esc(site['main_site'])}/forum.php">{esc(ui['nav_forum'])}</a></nav><span class="langsw">{switch}</span></header>"""

def foot(site, lang):
    ui = UI[lang]
    p = LANGS[lang]["prefix"]
    trust = {'zh': ('关于我们','联系我们','隐私政策'), 'en': ('About','Contact','Privacy'), 'tw': ('關於我們','聯絡我們','隱私政策')}[lang]
    return f"""<footer><p>{esc(ui['cross'])} <a href="https://yuan.tvbox.org{p}/">{esc(ui['nav_live'])}</a> · <a href="{esc(site['main_site'])}{p}/portal/">{esc(ui['nav_vod'])}</a></p>
<p>{esc(ui['foot1'])}</p>
<p><a href="{esc(site['main_site'])}{p}/about/">{trust[0]}</a> · <a href="{esc(site['main_site'])}{p}/contact/">{trust[1]}</a> · <a href="{esc(site['main_site'])}{p}/privacy/">{trust[2]}</a></p>
<p><a href="{esc(site['main_site'])}">{esc(ui['foot2'])}</a> · {esc(ui['foot3'])}</p></footer>
<script src="/assets/app.js?v=20261227c"></script><script>/* tvb lang inherit 2026-12-20: choice in .tvbox.org cookie, nav links follow; no auto-redirect */
(function(){{document.addEventListener('click',function(e){{var a=e.target.closest&&e.target.closest('a[data-lang]');if(a)document.cookie='tvb_lang='+a.getAttribute('data-lang')+'; domain=.tvbox.org; path=/; max-age=31536000; SameSite=Lax';}});
var m=document.cookie.match(/(?:^|; )tvb_lang=(zh|en|tw)/);if(!m)return;var p=m[1]==='zh'?'':'/'+m[1];
document.querySelectorAll('header.top nav a').forEach(function(a){{try{{var u=new URL(a.href);
if(u.hostname==='app.tvbox.org'||u.hostname==='yuan.tvbox.org'){{var path=u.pathname.replace(/^\/(en|tw)(\/|$)/,'/');u.pathname=p+(path==='/'?'/':path);a.href=u.href;}}
else if(u.hostname==='www.tvbox.org'&&/^\/(en|tw)?\/?$/.test(u.pathname)){{a.href='https://www.tvbox.org'+p+'/';}}else if(u.hostname==='www.tvbox.org'&&/^\/(en\/|tw\/)?portal\/?$/.test(u.pathname)){{a.href='https://www.tvbox.org'+p+'/portal/';}}}}catch(e){{}}}});}})();
</script></body></html>"""

# 广告位预留容器（暂不放广告代码，用户裁决后启用）：首页网格下方、详情页 banner 下方
AD_SLOT = '<div class="ad-slot" data-ad-slot="reserved" hidden></div>'

def build(cfg, cache):
    site, apps = cfg["site"], cfg["apps"]
    if DIST.exists(): shutil.rmtree(DIST)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    urls = []
    for lang, lcfg in LANGS.items():
        ui, p = UI[lang], lcfg["prefix"]
        outdir = DIST / p.strip("/") if p else DIST
        (outdir / "app").mkdir(parents=True, exist_ok=True)
        def card_html(app, focus_plat=None):
            c = cache.get(app["slug"], {})
            owner = app["repo"].split("/")[0]
            icon = f"/assets/icons/{app['slug']}.png" if (ROOT/"assets"/"icons"/f"{app['slug']}.png").exists() else f"https://github.com/{owner}.png?size=128"
            tagline = field(app, lang, "tagline")
            plats = app_platforms(app, c)
            badges = "".join(f'<span class="ptag" data-plat="{x}">{esc(PLAT_LABEL[lang][x])}</span>' for x in plats)
            search = " ".join([app['name'].lower(), tagline, app['tagline']] + [PLAT_SEARCH[x] for x in plats])
            ndline = ""
            if focus_plat and app.get("netdisk_platforms") is not None:
                if focus_plat in app["netdisk_platforms"]:
                    ndline = f'<div class="ndline nd-ok">{esc(ui["nd_card_has"].format(plat=PLAT_LABEL[lang][focus_plat]))}</div>'
                else:
                    ndline = f'<div class="ndline">{esc(ui["nd_card_miss"].format(plat=PLAT_LABEL[lang][focus_plat]))}</div>'
            return f"""<article class="card" data-cat="{esc(cat_label(app['category'], lang))}" data-plat="{' '.join(plats)}" data-name="{esc(search)}">
<a class="card-main" href="{p}/app/{app['slug']}.html"><img class="icon" src="{icon}" alt="{esc(ui['icon_alt'].format(name=app['name']))}" loading="lazy">
<div><h2>{esc(app['name'])}</h2><p>{esc(tagline)}</p></div></a>
<div class="meta"><span class="tag">{esc(cat_label(app['category'], lang))}</span><span>★ {stars_fmt(c.get('stars'))}</span><span>{esc(c.get('version') or ui['see_dl'])}</span></div>
<div class="platbadges">{badges}</div>{ndline}</article>"""
        cards = [card_html(a) for a in apps]
        cats = f'<button data-filter="*">{esc(ui["all"])}</button>' + "".join(
            f'<button data-filter="{esc(cat_label(x, lang))}">{esc(cat_label(x, lang))}</button>' for x in cfg["categories"])
        plat_btns = f'<button data-plat="*">{esc(ui["plat_all"])}</button>' + "".join(
            f'<button data-plat="{x}">{esc(PLAT_LABEL[lang][x])}</button>' for x in PLATFORMS)
        device_entry = " · ".join(
            [f'<a href="{p}/?platform=android-tv">{esc(PLAT_LABEL[lang]["android-tv"])}</a>'] +
            [f'<a href="{p}/platform/{x}/">{esc(PLAT_LABEL[lang][x])}</a>' for x in PLAT_LANDING] +
            [f'<a href="{p}/?platform=apple-tv">{esc(PLAT_LABEL[lang]["apple-tv"])}</a>'])
        index = head(ui["title_home"], ui["desc_home"], f"{site['domain']}{p}/", site, lang, "/") + f"""
<main><section class="hero"><h1>{esc(ui['h1'])}</h1>
<p>{esc(ui['hero'].format(n=len(apps)))}</p>
<p class="device-entry">{esc(ui['by_device'])}：{device_entry}</p>
<div class="tools"><input id="q" type="search" placeholder="{esc(ui['search_ph'])}" aria-label="{esc(ui['search_ph'])}"></div>
<div class="filter-row"><span class="filter-label">{esc(ui['plat_label'])}</span><div class="filters filters-plat">{plat_btns}</div></div>
<div class="filter-row"><span class="filter-label">{esc(ui['cat_label'])}</span><div class="filters filters-cat">{cats}</div></div></section>
<section class="grid">{''.join(cards)}</section>
{AD_SLOT}
<p class="morewrap"><button id="more" type="button" data-more="{esc(ui['more'])}" data-more-left="{esc(ui['more_left'])}">{esc(ui['more'])}</button></p>
<p class="empty" hidden>{esc(ui['empty'])}</p></main>""" + foot(site, lang)
        (outdir / "index.html").write_text(index, encoding="utf-8")
        urls.append("/")

        # 平台落地页（6 个，三语）：平台行链到各落地页，功能筛选页内叠加
        for plat in PLAT_LANDING:
            members = [a for a in apps if plat in app_platforms(a, cache.get(a["slug"], {}))]
            label = PLAT_LABEL[lang][plat]
            path = f"/platform/{plat}/"
            plat_links = f'<a class="pbtn" href="{p}/">{esc(ui["plat_all"])}</a>' + "".join(
                f'<a class="pbtn{" on" if x == plat else ""}" href="{p}/platform/{x}/">{esc(PLAT_LABEL[lang][x])}</a>'
                for x in PLATFORMS if x in PLAT_LANDING)
            page = head(ui["plat_title"].format(plat=label),
                        ui["plat_desc"].format(plat=label, n=len(members)),
                        f"{site['domain']}{p}{path}", site, lang, path) + f"""
<main data-default-plat="{plat}"><section class="hero"><h1>{esc(ui['plat_h1'].format(plat=label))}</h1>
<p>{esc(ui['plat_intro'].format(plat=label, n=len(members), total=len(apps)))}</p>
<div class="tools"><input id="q" type="search" placeholder="{esc(ui['search_ph'])}" aria-label="{esc(ui['search_ph'])}"></div>
<div class="filter-row"><span class="filter-label">{esc(ui['plat_label'])}</span><div class="filters">{plat_links}</div></div>
<div class="filter-row"><span class="filter-label">{esc(ui['cat_label'])}</span><div class="filters filters-cat">{cats}</div></div></section>
<section class="grid">{''.join(card_html(a, plat) for a in members)}</section>
{AD_SLOT}
<p class="morewrap"><button id="more" type="button" data-more="{esc(ui['more'])}" data-more-left="{esc(ui['more_left'])}">{esc(ui['more'])}</button></p>
<p class="empty" hidden>{esc(ui['empty'])}</p></main>""" + foot(site, lang)
            (outdir / "platform" / plat).mkdir(parents=True, exist_ok=True)
            (outdir / "platform" / plat / "index.html").write_text(page, encoding="utf-8")
            urls.append(path)

        for app in apps:
            c = cache.get(app["slug"], {})
            owner = app["repo"].split("/")[0]
            icon = f"/assets/icons/{app['slug']}.png" if (ROOT/"assets"/"icons"/f"{app['slug']}.png").exists() else f"https://github.com/{owner}.png?size=128"
            banner = f"/assets/banners/{app['slug']}.png" if (ROOT/"assets"/"banners"/f"{app['slug']}.png").exists() else f"https://opengraph.githubassets.com/1/{app['repo']}"
            dl = c.get("release_url") or app["download_url"]
            if c.get("no_release") and "/releases" in dl:
                dl = f"https://github.com/{app['repo']}"
            if "/releases" in dl:
                dl_label = ui["dl_btn"]
            elif "github.com" in dl or "codeberg.org" in dl:
                dl_label = ui["dl_btn_repo"]
            else:
                dl_label = ui["dl_btn_official"]
            baidu_url = app.get("baidu_share_url", "")
            if baidu_url and app.get("baidu_pwd"):
                baidu_url += ("&" if "?" in baidu_url else "?") + "pwd=" + app["baidu_pwd"]
            forum_url = app.get("forum_thread_url", "")
            quark_url = app.get("quark_share_url", "")
            if quark_url and app.get("quark_pwd"):
                quark_url += ("&" if "?" in quark_url else "?") + "pwd=" + app["quark_pwd"]
            nd_plats = app.get("netdisk_platforms")
            nd_suffix = ""
            if nd_plats:
                nd_suffix = "（" + ui["nd_btn"].format(plats="/".join(PLAT_LABEL[lang][x] for x in nd_plats)) + "）"
            quark_btn = ""
            if quark_url:
                qlabel = (ui["quark_btn_split"] if app.get("quark_split") else ui["quark_btn"]) + nd_suffix
                quark_btn = f'\n<a class="btn ghost" href="{esc(quark_url)}" rel="noopener">{esc(qlabel)}</a>'
            if baidu_url:
                forum_btn = f'\n<a class="btn ghost" href="{esc(baidu_url)}" rel="noopener">{esc(ui["baidu_btn"] + nd_suffix)}</a>' + quark_btn
                forum_note = '<p class="note">' + esc(ui["baidu_note"].format(
                    ver=app.get("baidu_version", ""), date=app.get("baidu_synced", ""))) + "</p>"
                if app.get("quark_split"):
                    forum_note += '<p class="note">' + esc(ui["quark_split_note"]) + "</p>"
            elif quark_url:
                forum_btn = quark_btn
                forum_note = ('<p class="note">' + esc(ui["quark_split_note"]) + "</p>") if app.get("quark_split") else ""
            else:
                forum_btn = (f'\n<a class="btn ghost" href="{esc(forum_url)}" rel="noopener">{esc(ui["forum_btn"])}</a>'
                             if forum_url else "")
                forum_note = f'<p class="note">{esc(ui["forum_note"])}</p>' if forum_url else ""
            tagline, intro, install = (field(app, lang, k) for k in ("tagline", "intro", "install"))
            plats = app_platforms(app, c)
            plat_badges = "".join(f'<span class="ptag">{esc(PLAT_LABEL[lang][x])}</span>' for x in plats)
            if nd_plats is not None and (baidu_url or quark_url):
                if nd_plats:
                    forum_note += '<p class="note">' + esc(ui["nd_has"].format(
                        plats="、".join(PLAT_LABEL[lang][x] for x in nd_plats))) + "</p>"
                missing = [x for x in plats if x not in nd_plats and x != "web"]
                if missing:
                    forum_note += '<p class="note">' + esc(ui["nd_missing"].format(
                        plats="、".join(PLAT_LABEL[lang][x] for x in missing))) + "</p>"
                if app.get("netdisk_quark_pending"):
                    forum_note += '<p class="note">' + esc(ui["nd_quark_pend"].format(
                        plats="、".join(PLAT_LABEL[lang][x] for x in app["netdisk_quark_pending"]))) + "</p>"
                if app.get("netdisk_no_quark"):
                    forum_note += f'<p class="note">{esc(ui["nd_no_quark"])}</p>'
            elif (baidu_url or quark_url) and set(plats) & {"windows", "macos", "linux", "ios"}:
                forum_note += f'<p class="note">{esc(ui["plat_note"])}</p>' 
            path = f"/app/{app['slug']}.html"
            ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": app["name"],
                  "applicationCategory": cat_label(app["category"], lang),
                  "operatingSystem": ", ".join(PLAT_LABEL["en"][x] for x in plats) or "Android TV / Android",
                  "softwareVersion": c.get("version", ""), "license": c.get("license", ""),
                  "inLanguage": lcfg["html_lang"],
                  "url": f"{site['domain']}{p}{path}", "downloadUrl": dl,
                  "description": tagline}
            screen_file = ROOT/"assets"/"screens"/(app["slug"]+".jpg")
            if screen_file.exists():
                alt = esc(ui["screen_alt"].format(name=app["name"]))
                cap = esc(ui["screen_cap"].format(name=app["name"], repo=app["repo"]))
                hero_img = ('<figure class="screenwrap"><img class="screen" src="/assets/screens/'
                            + app["slug"] + '.jpg" alt="' + alt + '" loading="lazy">'
                            + '<figcaption>' + cap + '</figcaption></figure>')
                ld["image"] = site["domain"] + "/assets/screens/" + app["slug"] + ".jpg"
            else:
                hero_img = ('<img class="banner" src="' + banner + '" alt="'
                            + esc(ui["banner_alt"].format(name=app["name"])) + '" loading="lazy">')
            page = head(f"{app['name']} - {tagline} | {ui['site_name']}", intro[:110],
                        f"{site['domain']}{p}{path}", site, lang, path,
                        f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>') + f"""
<main class="detail"><p class="crumb"><a href="{p}/">{esc(ui['crumb_dir'])}</a> / {esc(cat_label(app['category'], lang))} / {esc(app['name'])}</p>
<div class="dhead"><img class="icon big" src="{icon}" alt="{esc(ui['icon_alt'].format(name=app['name']))}">
<div><h1>{esc(app['name'])}</h1><p class="tagline">{esc(tagline)}</p>
<div class="meta"><span class="tag">{esc(cat_label(app['category'], lang))}</span><span>★ {stars_fmt(c.get('stars'))}</span>
<span>{esc(ui['version'])} {esc(c.get('version') or ui['see_dl'])}</span><span>{esc(ui['updated'])} {esc(c.get('updated') or c.get('pushed_at') or '-')}</span>
<span>{esc(c.get('license') or ui['license'])}</span></div>
<div class="platbadges detail-plats"><span class="filter-label">{esc(ui['supports'])}</span>{plat_badges}</div></div></div>
{hero_img}
{AD_SLOT}
<section><h2>{esc(ui['about'])}</h2><p>{esc(intro)}</p></section>
<section><h2>{esc(ui['install'])}</h2><p>{esc(install)}</p></section>
<div class="actions"><a class="btn" href="{esc(dl)}" rel="noopener">{esc(dl_label)}</a>{forum_btn}
<a class="btn ghost" href="https://github.com/{esc(app['repo'])}" rel="noopener">{esc(ui['src_btn'])}</a></div>
{forum_note}
<div class="shortbox"><img class="qr" src="https://www.tvbox.org/assets/qr/{short_code(app['slug'])}.svg" alt="QR {short_code(app['slug'])}" width="96" height="96" loading="lazy"><div class="shorttxt"><h3>{esc(ui['short_title'])}</h3><p>1. {esc(ui['short_step1'])}</p><p><button type="button" class="shortcode" data-copy="https://tvbox.org/go/{short_code(app['slug'])}" data-copied="{esc(ui['short_copied'])}">tvbox.org/go/{short_code(app['slug'])} <small>{esc(ui['short_copy'])}</small></button></p><p>2. {esc(ui['short_step2'])}</p></div></div>
<p class="note">{esc(ui['note'])}</p>
</main>""" + foot(site, lang)
            (outdir / "app" / f"{app['slug']}.html").write_text(page, encoding="utf-8")
        urls += [f"/app/{a['slug']}.html" for a in apps]

    today = date.today().isoformat()
    seen, entries = set(), []
    for path in urls:
        if path in seen: continue
        seen.add(path)
        for lang, lcfg in LANGS.items():
            alts = "".join(
                f'<xhtml:link rel="alternate" hreflang="{c["html_lang"]}" href="{site["domain"]}{c["prefix"]}{path}"/>'
                for c in LANGS.values())
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{site["domain"]}{path}"/>'
            entries.append(f"<url><loc>{site['domain']}{lcfg['prefix']}{path}</loc><lastmod>{today}</lastmod>{alts}</url>")
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(entries) + "\n</urlset>\n")
    (DIST / "sitemap.xml").write_text(sm, encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site['domain']}/sitemap.xml\n", encoding="utf-8")
    ui = UI["zh"]
    (DIST / "404.html").write_text(head(f"{ui['not_found']} | {ui['site_name']}", ui["not_found"],
        site["domain"] + "/404.html", site, "zh", "/404.html") +
        f'<main class="detail"><h1>{esc(ui["not_found"])}</h1><p><a href="/">{esc(ui["back"])}</a></p></main>' + foot(site, "zh"),
        encoding="utf-8")
    print(f"built {len(apps)} apps x {len(LANGS)} langs -> {DIST}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--sync", action="store_true"); args = ap.parse_args()
    cfg = load_json(ROOT / "apps.json", {})
    cache = load_json(ROOT / "data" / "cache.json", {})
    if args.sync: cache = sync(cfg["apps"], cache)
    build(cfg, cache)
