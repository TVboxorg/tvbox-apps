[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

# TVBox Open-Source App Directory for Android TV (app.tvbox.org)

A hand-picked directory of open-source apps for TV boxes and Android TV. Every app is described in English, Simplified Chinese and Traditional Chinese. Versions, star counts and licenses sync from GitHub daily, and downloads go straight to each developer's official release. We list the apps themselves only — no pirated streaming sources, no cracked builds, no movie/TV resource sites, and we host no binaries.

Live site: https://app.tvbox.org/en/ · Traditional Chinese: https://app.tvbox.org/tw/ · Simplified Chinese: https://app.tvbox.org · Source: https://github.com/TVboxorg/tvbox-apps · Main site: https://www.tvbox.org

## What's inside

198 apps in eight categories: Video on Demand (32), Live TV (11), TV Games (21), Music & Radio (14), Learning & Health (6), Tools (45), Files (26) and System (43). That covers media players and libraries, IPTV players and self-hosted live streaming, game emulators and game streaming (emulators and games only — bring your own legally obtained copies), music, podcasts and radio, screen mirroring and remote controls, downloads and file transfer, file managers and photo galleries, browsers, launchers, input methods, root and system utilities.

## Highlights

- Hand-picked: each app's repository, license and releases are checked by a person, and the descriptions in all three languages are written for this directory (Traditional Chinese is pre-generated with OpenCC using Taiwan terminology)
- Fresh data: `build.py --sync` pulls versions, stars and licenses from the GitHub API every day (the 198 apps rotate by longest-unsynced first, 50 per run; failures keep the cached data)
- Pure static output: no database, no backend. Deploy to any static host or nginx. SEO is built in (trilingual hreflang, sitemap, Open Graph, SoftwareApplication JSON-LD)
- Zero dependencies: builds with the Python 3 standard library alone

## Quick start

```bash
python3 build.py           # generate dist/ from data/cache.json
python3 build.py --sync    # sync GitHub data first, then generate (optional GITHUB_TOKEN raises rate limits)
```

Deploy `dist/` to any static server. Example daily auto-update (crontab):

```cron
20 4 * * * cd /path/to/tvbox-app && python3 build.py --sync >> sync.log 2>&1
```

## Listing criteria

1. Public repository with an open-source license (MIT, GPL, Apache, etc.)
2. An official release build or official download page — downloads must not go through third-party repackaging sites
3. Works on TV boxes / Android TV, or is closely tied to the TV box ecosystem (files, mirroring, sync, system tools)
4. Not listed: pirated movie/TV streaming sources, cracked or unlocked builds, movie/TV resource sites, repacks with ad hijacking

## Contributing

To suggest a new app, open an issue with the "App submission" template (app name, repository, category, license, download method, and how it relates to TV boxes). Or edit `apps.json` and send a pull request — see existing entries for the field format. Descriptions should be original, around 250–330 Chinese characters; please don't machine-translate the project's README.

## License

The directory code is MIT licensed. Each app belongs to its authors; see the license noted on its detail page.
