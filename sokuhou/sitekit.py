"""Shared building blocks for the static sites (the layout, the standard pages and the files every site ships).

sites/saichin predates this and keeps its own copy of the same markup; new sites start here.  A `site` is a dict:
    nav        [(label, href, active_prefix)]            header links
    glyph      one character shown in the logo
    source_html  the credit line in the footer (HTML, may contain {source} which the caller replaces)
    assets     Path of the site's assets folder (style.css, app.js)
and `cfg` is the site's config.json (site_url, site_name, operator_name, contact_form_url, adsense_pub_id, ...).
"""
from __future__ import annotations

import hashlib
import html
import os
import re
from pathlib import Path

# Xserver's default rules for a new domain: HTTP -> HTTPS redirect and the server cache switches.
# Replacing public_html drops the file, so every build ships it.
HTACCESS = (
    'SetEnvIf Request_URI ".*" Ngx_Cache_NoCacheMode=off\n'
    'SetEnvIf Request_URI ".*" Ngx_Cache_AllCacheMode\n'
    "AddType text/calendar .ics\n"
    "RewriteEngine on\n"
    "RewriteCond %{HTTPS} !on\n"
    "RewriteRule ^(.*)$ https://%{HTTP_HOST}%{REQUEST_URI} [R=301,L]\n"
)


class BuildError(Exception):
    pass


def esc(s) -> str:
    return html.escape(str(s), quote=True)


TEXT_ASSETS = {".css", ".js", ".svg", ".json", ".txt", ".html"}
ROOT_COPIES = {"favicon.ico", "apple-touch-icon.png"}


def asset_files(assets: Path) -> list[Path]:
    """Every file under the assets folder (sub-folders such as img/ included), in a stable order."""
    return sorted(p for p in assets.rglob("*") if p.is_file())


def asset_pages(assets: Path) -> dict:
    """Published path -> content: text for css/js/svg, bytes for images and everything else."""
    out = {}
    for p in asset_files(assets):
        rel = f"assets/{p.relative_to(assets).as_posix()}"
        out[rel] = p.read_text(encoding="utf-8") if p.suffix.lower() in TEXT_ASSETS else p.read_bytes()
        if p.parent == assets and p.name in ROOT_COPIES:  # browsers ask for these at the site root
            out[p.name] = out[rel]
    return out


_VERSIONS: dict[str, tuple[tuple[str, ...], tuple, str]] = {}


def _stamp(paths: tuple[str, ...]) -> tuple:
    return tuple((st.st_mtime_ns, st.st_size) for st in map(os.stat, paths))


def asset_version(assets: Path) -> str:
    """Short content hash of the assets; part of their URLs so browsers and server caches never serve stale ones.
    Every page asks for it, and reading all the files for each of 4,800 pages took two minutes of a build (2026-10-16): the hash is kept while no file or
    folder under the assets has changed its modification time or size (a new or removed file changes its folder's time)."""
    key = str(assets)
    hit = _VERSIONS.get(key)
    if hit is not None:
        try:
            if _stamp(hit[0]) == hit[1]:
                return hit[2]
        except OSError:
            pass
    folders = [assets] + sorted(p for p in assets.rglob("*") if p.is_dir())
    files = asset_files(assets)
    h = hashlib.sha1()
    for a in files:
        h.update(a.relative_to(assets).as_posix().encode("utf-8"))
        h.update(a.read_bytes())
    paths = tuple(str(p) for p in folders + files)
    _VERSIONS[key] = (paths, _stamp(paths), h.hexdigest()[:8])
    return _VERSIONS[key][2]


def missing_config(cfg: dict) -> list[str]:
    """Release needs an operator name and at least one way to be contacted (a form URL and/or an email)."""
    missing = [] if cfg.get("operator_name") else ["operator_name"]
    if not (cfg.get("contact_own") or cfg.get("contact_form_url") or cfg.get("contact_email")):
        missing.append("contact_own, contact_form_url or contact_email")
    return missing


def crumbs(items: list[tuple[str, str | None]]) -> str:
    out = [f'<a href="{href}">{esc(label)}</a>' if href else f"<span>{esc(label)}</span>" for label, href in items]
    return '<nav class="crumbs" aria-label="パンくず">' + " &gt; ".join(out) + "</nav>"


def nav_html(site: dict, path: str) -> str:
    out = []
    for label, href, prefix in site["nav"]:
        current = path == "/" if prefix == "/" else path.startswith(prefix)
        out.append(f'<a href="{href}"{" aria-current=\'page\'" if current else ""}>{label}</a>')
    return "".join(out)


_CRUMB_ITEM = re.compile(r'<a href="([^"]+)">([^<]+)</a>|<span>([^<]+)</span>')


def structured_data(cfg: dict, path: str, body: str, existing: str = "") -> str:
    """JSON-LD every page can have from what the page already shows: a BreadcrumbList from its own breadcrumb navigation (links and labels as the reader sees them),
    and a WebSite on the home page (site name and address only: no author, no publisher).  A page that already carries a BreadcrumbList / WebSite of its own is left alone."""
    import html as _html
    import json
    base = cfg["site_url"].rstrip("/")
    out = []
    if path == "/" and '"WebSite"' not in body and '"WebSite"' not in existing:
        out.append({"@context": "https://schema.org", "@type": "WebSite", "name": cfg["site_name"], "url": base + "/", "inLanguage": "ja"})
    m = re.search(r'<nav class="crumbs"[^>]*>(.*?)</nav>', body, re.S)
    if m and "BreadcrumbList" not in body and "BreadcrumbList" not in existing:
        rows = []
        for href, label, last in _CRUMB_ITEM.findall(m.group(1)):
            name = _html.unescape(label or last).strip()
            if href and not href.startswith(("/", "http")):
                rows = []
                break
            rows.append({"@type": "ListItem", "position": len(rows) + 1, "name": name,
                         **({"item": (base + href) if href.startswith("/") else href} if href else {})})
        if len(rows) >= 2:
            out.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": rows})
    return "".join('<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + "</script>\n" for d in out)


_ADS_TAG = re.compile(r'<script async src="https://pagead2\.googlesyndication\.com/pagead/js/adsbygoogle\.js[^"]*"[^>]*></script>\n?')


def adsense_tag_on(cfg: dict) -> bool:
    """Whether the site loads the AdSense script.  "adsense_tag": false in config.json turns it off (owner decision D36, 2026-11-27: saichin, kuma, minna);
    ads.txt stays as long as "adsense_pub_id" is set, so the account's record of the site does not change."""
    return bool(cfg.get("adsense_pub_id")) and not adsense_switched_off(cfg)


def adsense_switched_off(cfg: dict) -> bool:
    """Only the explicit setting changes the privacy text: a site that says nothing keeps the wording it had."""
    return cfg.get("adsense_tag", True) is False


# The privacy policy of a site without the AdSense script: no service it does not use is named.
ADS_PRIVACY_WITHOUT_ADSENSE = ("<h2>広告について</h2>\n<p>当サイトは、アフィリエイト広告などの広告を掲載することがあります。広告の表示やリンクの利用にあたり、お使いのブラウザに Cookie(クッキー)が"
                               "保存されたり、閲覧に関する情報が広告の事業者へ送信されたりすることがあります。Cookie は、ブラウザの設定で無効にできます。</p>")


def drop_ads_from_noindex(pages: dict) -> int:
    """Take the AdSense tag out of every page that asks not to be indexed (a page no search sends anyone to is no place for an ad); returns how many pages changed.
    A site calls this after it has decided which pages are noindex (the robots meta is added after the layout is made)."""
    n = 0
    for rel, text in pages.items():
        if isinstance(text, str) and rel.endswith(".html") and re.search(r'<meta name="robots" content="[^"]*noindex', text) and _ADS_TAG.search(text):
            pages[rel] = _ADS_TAG.sub("", text)
            n += 1
    return n


def layout(site: dict, cfg: dict, preview: bool, *, path: str, title: str, description: str, body: str,
           scripts: bool = False, og_image: str | None = None, alternates: tuple[tuple[str, str], ...] = (),
           head_extra: str = "") -> str:
    base = cfg["site_url"].rstrip("/")
    if site.get("structured_data", True):
        head_extra = head_extra + structured_data(cfg, path, body, head_extra)      # after the page's own head markup, so what a page puts first stays first
    name = esc(cfg["site_name"])
    robots = '<meta name="robots" content="noindex,nofollow">\n' if preview else ""
    if og_image and not preview:   # Discover / large previews. Named googlebot so the name="robots" checks that add noindex still work
        robots += '<meta name="googlebot" content="max-image-preview:large">\n'
    banner = ('<div class="preview">プレビュー版です。運営者情報などが未設定のため、検索エンジンには公開されません。</div>\n'
              if preview else "")
    adsense = ""
    if adsense_tag_on(cfg) and path not in site.get("no_ads_paths", ()):              # pages with nothing of their own to read (forms, link lists, the 404) carry no tag
        pub = cfg["adsense_pub_id"].replace("ca-", "")
        adsense = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
                   f'?client=ca-{esc(pub)}" crossorigin="anonymous"></script>\n')
    ver = asset_version(site["assets"])
    if og_image:
        og_tags = "".join(f"{line}\n" for line in (
            f'<meta property="og:image" content="{esc(base + og_image)}">',
            '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:image" content="{esc(base + og_image)}">'))
    else:
        og_tags = '<meta name="twitter:card" content="summary">\n'
    links = "".join(f'<link rel="alternate" type="application/atom+xml" title="{esc(t)}" href="{esc(h)}">\n'
                    for t, h in alternates)
    script = f'<script src="/assets/app.js?v={ver}" defer></script>\n' if scripts else ""
    extra_legal = "".join(f'<a href="{esc(h)}">{esc(t)}</a>' for t, h in site.get("legal_extra", ()))   # a site's own extra footer links (none by default)
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(base + path)}">
{robots}<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(base + path)}">
{og_tags}{links}<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
{head_extra}<link rel="stylesheet" href="/assets/style.css?v={ver}">
{adsense}</head>
<body>
{banner}<header class="site"><div class="wrap">
<a class="brand" href="/"><span class="logo" aria-hidden="true">{site['glyph']}</span>{name}</a>
<nav aria-label="メイン">{nav_html(site, path)}</nav>
</div></header>
<main class="wrap">
{body}
</main>
<footer class="site"><div class="wrap">
<p class="src">{site['source_html']}</p>
<p class="legal"><a href="/about/">運営者情報</a>{extra_legal}<a href="/privacy/">プライバシーポリシー</a><a href="/contact/">お問い合わせ</a><span>&copy; {name}</span></p>
</div></footer>
{script}</body>
</html>
"""


def amazon_disclosure(cfg: dict) -> str:
    """Amazon Associates requires this sentence on a site that carries Amazon links."""
    if not cfg.get("amazon_tracking_id"):
        return ""
    name = cfg.get("amazon_disclosure_name") or cfg["site_name"]  # the site name, as on most sites (the account holder may be a person)
    return f"<p>Amazonのアソシエイトとして、{esc(name)}は適格販売により収入を得ています。</p>"


_AMAZON_LINK = re.compile(r'''href=["']https?://(?:www\.)?amazon\.co\.jp/[^"']*[?&](?:amp;)?tag=''')


def add_amazon_notice(pages: dict, cfg: dict) -> dict:
    """The same sentence, once at the foot of every page that carries an Amazon link (the privacy page alone is not enough, 2026-12-01; moved from under the heading to the foot 2026-12-04, owner)."""
    sentence = amazon_disclosure(cfg)
    if not sentence or cfg.get("amazon_notice") == "site":      # "site": the site puts the sentence once at the foot of every page itself (kaidoki, owner 2026-12-04)
        return pages
    notice = sentence.replace("<p>", '<p class="notice amazon-notice">', 1)
    for rel, t in pages.items():
        if not (rel.endswith(".html") and isinstance(t, str)) or not _AMAZON_LINK.search(t) or "amazon-notice" in t:
            continue
        end = next((i for i in (t.rfind("<footer"), t.rfind("</main>")) if i >= 0), -1)      # owner 2026-12-04: once, at the foot of the page, not under the heading
        if end < 0:
            raise BuildError(f"{rel}: an Amazon link and nowhere to put the Associates sentence")
        pages[rel] = t[:end] + "\n" + notice + t[end:]
    return pages


def contact_summary(cfg: dict) -> str:
    parts = []
    if cfg.get("contact_own") or cfg.get("contact_form_url"):
        parts.append('<a href="/contact/">お問い合わせフォーム</a>')
    if cfg.get("contact_email"):
        parts.append(esc(cfg["contact_email"]))
    return " / ".join(parts) or "(未設定)"


def form_privacy(cfg: dict) -> str:
    """The privacy-policy paragraph about the contact form (only for sites that use their own form)."""
    if not cfg.get("contact_own"):
        return ""
    return ("<h2>お問い合わせフォームで取得する情報</h2>"
            "<p>お問い合わせフォームでは、ご用件の内容と、(任意で)該当ページのアドレス、メールアドレスをお預かりします。あわせて、迷惑メッセージを防ぐため、"
            "送信元のIPアドレスを、毎日変わる値で変換した記号(元のIPアドレスには戻せません)と、ブラウザの種類を記録します。"
            "これらは、サイトの改善と、お返事のためだけに使い、法令に基づく場合を除いて、第三者へ提供しません。"
            "メールアドレスをいただいても、お返事できないことがあります。</p>")


def contact_body(cfg: dict, notice: str, *, intro: str = "", default_kind: str = "", message_hint: str = "") -> str:
    """The contact page content: the own form when the site uses it, otherwise the old Google Form button and/or e-mail address."""
    intro = intro or "データの誤りのご指摘、ご意見・ご要望は、次からお送りください。内容によっては、お返事に日数がかかることや、お返事できないことがあります。"
    if cfg.get("contact_own"):
        from sokuhou import contactform
        return f"""<h1>お問い合わせ</h1>
<p>{intro}</p>
{contactform.form_html(cfg, default_kind=default_kind, message_hint=message_hint)}
<p class="notice">{notice}</p>"""
    form, mail = cfg.get("contact_form_url"), cfg.get("contact_email")
    links = []
    if form:
        links.append(f'<p><a class="btn" href="{esc(form)}" rel="noopener" target="_blank">お問い合わせフォームを開く</a></p>')
    if mail:
        links.append(f'<p>メール: <a href="mailto:{esc(mail)}">{esc(mail)}</a></p>')
    return f"""<h1>お問い合わせ</h1>
<p>{intro}</p>
{chr(10).join(links) or "<p>(未設定)</p>"}
<p class="notice">{notice}</p>"""


def contact_files(cfg: dict, page) -> dict:
    """The receiver and the thank-you page; `page(path, title, description, body)` is the caller's page builder (the thank-you page is not indexed)."""
    from sokuhou import contactform
    thanks = page("/contact/thanks.html", "送信しました", "お問い合わせを受け付けました。", contactform.thanks_body(cfg))
    thanks = thanks.replace("<head>", '<head>\n<meta name="robots" content="noindex,nofollow">', 1)
    return {"contact/send.php": contactform.send_php(cfg), "contact/thanks.html": thanks}


MEASURE_TEXT = """<p>当サイトは、Google アナリティクスなどの外部のアクセス解析ツールを使用していません。代わりに、ページの利用の様子を数えるための小さなスクリプトを、当サイトの中だけで動かしています。</p>
<p>数えるのは、訪問の始まり、紹介リンクや外部サイトへのリンクを押した回数(種類だけで、リンク先もページも記録しません)、ページを開いていた時間とその訪問で見たページ数(おおまかな区間)、7日以内にこのブラウザで来たことがあるかどうかです。クッキーは使いません。お名前・IPアドレス・端末を見分けるための番号は、取得も保存もしません。</p>
<p>「7日以内に来たことがあるか」を知るため、お使いのブラウザの中にだけ、前に開いた時刻と、この訪問で見たページ数を残します。この値は当サイトのサーバーへは送られません。ブラウザの設定でサイトデータを消せば、なくなります。ブラウザの「トラッキング拒否(Do Not Track)」を有効にしている場合は、数えません。</p>"""
NO_ANALYTICS_TEXT = "<p>現時点では、Google アナリティクスなどのアクセス解析ツールを使用していません。使用を始める場合は、このページでお知らせします。</p>"


def analytics_text(cfg: dict) -> str:
    """The privacy-policy paragraphs about measuring visits: a site that loads sokuhou/measure.py (cfg["measure"]) says what is counted; the others keep the old sentence."""
    return MEASURE_TEXT if cfg.get("measure") else NO_ANALYTICS_TEXT


def legal_pages(site: dict, cfg: dict, preview: bool, *, purpose: str, sources_html: str, update_text: str,
                disclaimer_html: str, contact_notice: str, input_note: str = "", finish=lambda s: s, sources_label: str = "ご利用にあたって",
                meta: dict | None = None) -> dict[str, str]:
    """about / privacy / contact / 404, with the site-specific sentences passed in.  `meta` ({"about": (title, description), "privacy": ..., "contact": ...}) replaces the short
    default title and description of those pages (the new sites say what the page holds: SEO audit 2026-11-17); without it every site keeps its own as before."""
    meta = meta or {}
    name = cfg["site_name"]
    op = esc(cfg["operator_name"] or "(未設定)")

    def page(path, title, description, body):
        return finish(layout(site, cfg, preview, path=path, title=f"{title} | {name}", description=description, body=body))

    # 必須表記(ライセンスが求めるクレジットなど)があるサイトだけ、この行を出す。無いサイトは行ごと出さない(オーナー決定 2026-11-15 D26)。見出しに「出典」の語は使わない。
    sources_row = f"<dt>{sources_label}</dt><dd>{sources_html}</dd>\n" if sources_html else ""
    update_row = f"<dt>更新</dt><dd>{update_text}</dd>\n" if update_text else ""
    about = f"""<h1>運営者情報</h1>
<dl class="info">
<dt>サイト名</dt><dd>{esc(name)}</dd>
<dt>運営者</dt><dd>{op}</dd>
<dt>連絡先</dt><dd>{contact_summary(cfg)}</dd>
<dt>目的</dt><dd>{purpose}</dd>
{sources_row}{update_row}</dl>
<h2>免責事項</h2>
{disclaimer_html}"""
    ads_privacy = (f"""<h2>広告について</h2>
<p>当サイトは、第三者配信の広告サービス「Google AdSense」を{"利用しています" if cfg.get("privacy_adsense_in_use") else "利用する場合があります"}。広告配信事業者は、利用者の興味に応じた広告を表示するために、Cookie(クッキー)を使用することがあります。</p>
<p>Cookie を無効にする、または、パーソナライズ広告を無効にするには、<a href="https://adssettings.google.com/" rel="noopener" target="_blank">Google の広告設定</a>をご利用ください。第三者配信事業者による Cookie の使用を無効にするには、<a href="https://www.aboutads.info/choices/" rel="noopener" target="_blank">広告業界団体のオプトアウトのページ</a> もご利用いただけます。</p>
<p>広告の配信にあたり、お使いのブラウザから広告配信事業者へ、閲覧に関する情報が送信されることがあります。</p>""" if not adsense_switched_off(cfg) else ADS_PRIVACY_WITHOUT_ADSENSE)
    privacy = f"""<h1>プライバシーポリシー</h1>
<h2>取得する情報</h2>
<p>当サイトは、会員登録などの機能を持ちません。お問い合わせの際にいただいたお名前・メールアドレスなどは、返信のためだけに使い、法令に基づく場合を除いて、第三者へ提供しません。</p>
{input_note}{form_privacy(cfg)}<h2>アクセス解析</h2>
{analytics_text(cfg)}
{ads_privacy}
<h2>アフィリエイトについて</h2>
<p>当サイトには、商品やサービスの紹介リンク(アフィリエイトリンク)が含まれる場合があります。該当するページには、広告であることを明示します。リンク先で商品が購入されると、当サイトの運営者に報酬が支払われることがあります。</p>{amazon_disclosure(cfg)}
{cfg.get("privacy_affiliate_note_html", "")}<h2>免責事項・著作権</h2>
<p>免責事項は、<a href="/about/">運営者情報</a>に記載しています。</p>
<h2>お問い合わせ</h2>
<p>このポリシーに関するお問い合わせは、{contact_summary(cfg)}からお願いします。</p>
<h2>改定</h2>
<p>このポリシーは、必要に応じて見直し、変更する場合があります。変更後の内容は、このページに掲載した時点から効力を持ちます。</p>"""
    contact = contact_body(cfg, contact_notice)
    nf = '<h1>ページが見つかりません</h1>\n<p><a href="/">トップページへ</a></p>'
    extra = contact_files(cfg, page) if cfg.get("contact_own") else {}
    return {
        **extra,
        "about/index.html": page("/about/", *meta.get("about", ("運営者情報", f"{name}の運営者情報と免責事項です。")), about),
        "privacy/index.html": page("/privacy/", *meta.get("privacy", ("プライバシーポリシー", f"{name}のプライバシーポリシーです。取得する情報、広告、Cookie の扱いについて説明します。")), privacy),
        "contact/index.html": page("/contact/", *meta.get("contact", ("お問い合わせ", f"{name}へのお問い合わせ先です。")), contact),
        "404.html": page("/404.html", "ページが見つかりません", "ページが見つかりません。", nf),
    }


def standard_files(pages: dict, cfg: dict, preview: bool, lastmod: str) -> dict:
    """sitemap.xml, robots.txt, ads.txt, .htaccess and the Search Console verification file."""
    base = cfg["site_url"].rstrip("/")
    urls = sorted({"/" + p[: -len("index.html")] for p in pages if p.endswith("index.html")}, key=lambda u: (u != "/", u))
    out: dict[str, str] = {
        "sitemap.xml": ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                        + "".join(f"<url><loc>{esc(base + u)}</loc><lastmod>{lastmod}</lastmod></url>\n" for u in urls)
                        + "</urlset>\n"),
        "robots.txt": "User-agent: *\nDisallow: /\n" if preview else f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n",
        ".htaccess": HTACCESS,
    }
    if cfg.get("adsense_pub_id"):
        pub = cfg["adsense_pub_id"].replace("ca-", "")
        out["ads.txt"] = f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n"
    verification = cfg.get("google_site_verification")
    if verification:
        if not re.fullmatch(r"google[0-9a-f]{16}\.html", verification):
            raise BuildError(f"google_site_verification must look like google<16 hex>.html, got {verification!r}")
        out[verification] = f"google-site-verification: {verification}\n"
    return out


def write_pages(pages: dict, out: Path) -> None:
    """Overwrite in place and delete only stale files: removing the whole folder fails on Windows when Dropbox or
    the indexer briefly holds a directory open."""
    from sokuhou import adgate, adinject  # the build stage of the affiliate-link gate (owner 2026-12-02): a page that is not allowed is never written
    site = adgate.site_of_script()
    pages = adinject.expand_pages(pages, site or "")      # {{ad:ID}} -> the registered code, character for character (stage 2); the same gate then judges the result
    if site:
        adgate.assert_build(pages, site)
    for rel, content in pages.items():
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8", newline="\n")
    if out.exists():
        for f in out.rglob("*"):
            if f.is_file() and f.relative_to(out).as_posix() not in pages:
                f.unlink()
