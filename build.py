#!/usr/bin/env python3
"""TVBox 开源应用目录：同步 GitHub 数据并生成静态站。

用法:
  python3 build.py            # 用 data/cache.json 生成 dist/
  python3 build.py --sync     # 先从 GitHub API 同步版本/Star/许可证，再生成
环境变量 GITHUB_TOKEN 可选；无 token 时匿名限流 60 次/小时。
应用扩到 100 个后每轮只同步最久未同步的 SYNC_LIMIT 个（默认 25，
约 50 次请求），其余保留缓存，数日轮完一圈。同步失败保留旧缓存。
"""
import argparse, html, json, os, shutil, sys, urllib.request, urllib.error
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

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
    limit = int(os.environ.get("SYNC_LIMIT", "25"))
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
        except urllib.error.HTTPError as e:
            if e.code == 404:  # 无正式 Release，保留配置里的官方下载地址
                entry.setdefault("version", "")
            else:
                print(f"[sync] {repo} release failed: {e}", file=sys.stderr)
        except Exception as e:
            print(f"[sync] {repo} release failed: {e}", file=sys.stderr)
        # 图标与仓库预览图下载到本站托管，避免外链加载失败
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

def head(title, desc, url, site, extra=""):
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta name="language" content="zh-CN">
<link rel="canonical" href="{esc(url)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{esc(url)}">
<meta property="og:site_name" content="{esc(site['name'])}">
<link rel="icon" href="{esc(site['main_site'])}/favicon.ico">
<link rel="stylesheet" href="/assets/style.css">{extra}</head><body>
<header class="top"><a class="logo" href="/">TVBox <span>开源应用</span></a>
<nav><a href="/">应用目录</a><a href="{esc(site['main_site'])}/forum.php">社区论坛</a><a href="{esc(site['main_site'])}/forum-15-1.html">知识教程</a><a href="https://github.com/TVboxorg/tvbox-apps" rel="noopener">GitHub 开源</a></nav></header>"""

def foot(site):
    return f"""<footer><p>本站只做开源应用的中文目录与版本同步，下载直达开发者官方 Release，不托管任何安装包，不收录盗版接口与破解版。</p>
<p><a href="{esc(site['main_site'])}">TVBox.org 电视盒子开源官网</a> · 应用数据来自 GitHub API，每日同步 · 目录代码开源（MIT）</p></footer>
<script src="/assets/app.js"></script></body></html>"""

def build(cfg, cache):
    site, apps = cfg["site"], cfg["apps"]
    if DIST.exists(): shutil.rmtree(DIST)
    (DIST / "app").mkdir(parents=True)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    cards = []
    for app in apps:
        c = cache.get(app["slug"], {})
        owner = app["repo"].split("/")[0]
        icon = f"/assets/icons/{app['slug']}.png" if (ROOT/"assets"/"icons"/f"{app['slug']}.png").exists() else f"https://github.com/{owner}.png?size=128"
        cards.append(f"""<article class="card" data-cat="{esc(app['category'])}" data-name="{esc(app['name'].lower())} {esc(app['tagline'])}">
<a class="card-main" href="/app/{app['slug']}.html"><img class="icon" src="{icon}" alt="{esc(app['name'])} 图标" loading="lazy">
<div><h2>{esc(app['name'])}</h2><p>{esc(app['tagline'])}</p></div></a>
<div class="meta"><span class="tag">{esc(app['category'])}</span><span>★ {stars_fmt(c.get('stars'))}</span><span>{esc(c.get('version') or '见官方下载')}</span></div></article>""")
    cats = "".join(f'<button data-filter="{esc(x)}">{esc(x)}</button>' for x in ["全部"] + cfg["categories"])
    index = head(f"{site['name']} - 电视盒子与 Android TV 开源应用目录", site["description"], site["domain"] + "/", site) + f"""
<main><section class="hero"><h1>电视盒子开源应用目录</h1>
<p>为 TVBox 与 Android TV 精选 {len(apps)} 个正版开源应用：中文介绍、版本每日同步、下载直达开发者官方 Release。只收录应用本身，不碰盗版接口与破解版。</p>
<div class="tools"><input id="q" type="search" placeholder="搜索应用，如 SmartTube、文件、投屏" aria-label="搜索应用">
<div class="filters">{cats}</div></div></section>
<section class="grid">{''.join(cards)}</section>
<p class="morewrap"><button id="more" type="button">加载更多应用</button></p>
<p class="empty" hidden>没有匹配的应用，换个关键词试试。</p></main>""" + foot(site)
    (DIST / "index.html").write_text(index, encoding="utf-8")

    for app in apps:
        c = cache.get(app["slug"], {})
        owner, repo_name = app["repo"].split("/")
        icon = f"/assets/icons/{app['slug']}.png" if (ROOT/"assets"/"icons"/f"{app['slug']}.png").exists() else f"https://github.com/{owner}.png?size=128"
        banner = f"/assets/banners/{app['slug']}.png" if (ROOT/"assets"/"banners"/f"{app['slug']}.png").exists() else f"https://opengraph.githubassets.com/1/{app['repo']}"
        dl = c.get("release_url") or app["download_url"]
        ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": app["name"],
              "applicationCategory": app["category"], "operatingSystem": "Android TV / Android",
              "softwareVersion": c.get("version", ""), "license": c.get("license", ""),
              "url": f"{site['domain']}/app/{app['slug']}.html", "downloadUrl": dl,
              "description": app["tagline"]}
        page = head(f"{app['name']} - {app['tagline']} | {site['name']}", app["intro"][:110],
                    f"{site['domain']}/app/{app['slug']}.html", site,
                    f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>') + f"""
<main class="detail"><p class="crumb"><a href="/">应用目录</a> / {esc(app['category'])} / {esc(app['name'])}</p>
<div class="dhead"><img class="icon big" src="{icon}" alt="{esc(app['name'])} 图标">
<div><h1>{esc(app['name'])}</h1><p class="tagline">{esc(app['tagline'])}</p>
<div class="meta"><span class="tag">{esc(app['category'])}</span><span>★ {stars_fmt(c.get('stars'))}</span>
<span>版本 {esc(c.get('version') or '见官方下载')}</span><span>更新 {esc(c.get('updated') or c.get('pushed_at') or '-')}</span>
<span>{esc(c.get('license') or '开源许可证')}</span></div></div></div>
<img class="banner" src="{banner}" alt="{esc(app['name'])} GitHub 仓库预览图" loading="lazy">
<section><h2>这个应用怎么样</h2><p>{esc(app['intro'])}</p></section>
<section><h2>安装要点</h2><p>{esc(app['install'])}</p></section>
<div class="actions"><a class="btn" href="{esc(dl)}" rel="noopener">官方下载（GitHub Release）</a>
<a class="btn ghost" href="https://github.com/{esc(app['repo'])}" rel="noopener">查看源码仓库</a></div>
<p class="note">下载链接直达开发者官方发布页，本站不托管安装包。安装前请核对架构（多数盒子为 arm64-v8a）。</p>
</main>""" + foot(site)
        (DIST / "app" / f"{app['slug']}.html").write_text(page, encoding="utf-8")

    urls = [site["domain"] + "/"] + [f"{site['domain']}/app/{a['slug']}.html" for a in apps]
    today = date.today().isoformat()
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
         "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n"
    (DIST / "sitemap.xml").write_text(sm, encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site['domain']}/sitemap.xml\n", encoding="utf-8")
    (DIST / "404.html").write_text(head("页面不存在 | " + site["name"], "页面不存在", site["domain"] + "/404.html", site) +
        '<main class="detail"><h1>页面不存在</h1><p><a href="/">回应用目录</a></p></main>' + foot(site), encoding="utf-8")
    print(f"built {len(apps)} apps -> {DIST}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--sync", action="store_true"); args = ap.parse_args()
    cfg = load_json(ROOT / "apps.json", {})
    cache = load_json(ROOT / "data" / "cache.json", {})
    if args.sync: cache = sync(cfg["apps"], cache)
    build(cfg, cache)
