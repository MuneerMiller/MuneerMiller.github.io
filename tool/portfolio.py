#!/usr/bin/env python3
"""Builds portfolio/index.html, the printable portfolio, from the site.

The projects, their text, images and links are read from the Portfolio
section of index.html, so the PDF always matches the website. After changing
the portfolio on the site, run:

    python3 tool/portfolio.py && node tool/portfolio-pdf.js

The second step prints portfolio/index.html to "Mogamat Muneer Miller Portfolio.pdf".
"""
import datetime
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://muneermiller.github.io/"


def text(fragment):
    """Inner text of an HTML fragment, with tags removed and spaces tidied."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def first(pattern, source, default=""):
    match = re.search(pattern, source, re.S)
    return match.group(1) if match else default


def absolute(url):
    """Site-relative links become full links, so they work from the PDF."""
    return url if url.startswith("http") else SITE + url


def short(url):
    """A readable version of a link for print: no scheme, anchor or file path."""
    url = re.sub(r"^https?://(www\.)?", "", url).split("#")[0]
    url = re.sub(r"/releases/.*", "/releases", url)
    url = re.sub(r"/tree/[^/]+/", "/", url)
    return url.rstrip("/")


def parse_project(article):
    featured = "project-featured" in article[:80]
    title_html = first(r"<h3>(.*?)</h3>", article)
    title = text(re.sub(r'<span class="tag">.*?</span>', "", title_html))
    body = article[article.index("</h3>"):]
    project = {
        "featured": featured,
        "title": title,
        "link": absolute(first(r'<h3>\s*<a href="([^"]+)"', article)),
        "stack": text(first(r'class="project-stack">(.*?)</p>', article)),
        "summary": text(first(r"<p>(.*?)</p>", body)),
        "features": [text(li) for li in re.findall(r"<li>(.*?)</li>", first(r'<ul class="feature-list">(.*?)</ul>', article))],
        "chips": [text(li) for li in re.findall(r"<li>(.*?)</li>", first(r'<ul class="chips">(.*?)</ul>', article))],
        "release": text(first(r'<p class="release-line">(.*?)</p>', article)).split(" · ")[0],
        "banner": "",
        "gallery": [],
        "links": [],
    }
    if featured:
        project["banner"] = first(r'class="project-media[^"]*" href="([^"]+)"', article)
        gallery = first(r'<div class="gallery">(.*?)</div>\s*</div>', article)
        for href, caption in re.findall(r'<a href="(images/[^"]+)" data-lightbox[^>]*>.*?<span>(.*?)</span>', gallery, re.S):
            project["gallery"].append((href, text(caption)))
        actions = first(r'<div class="project-actions">(.*?)</div>', article) + first(r'<p class="release-line">(.*?)</p>', article)
        for href, label in re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', actions):
            label = text(label)
            if label and label not in {"All releases"}:
                project["links"].append((label, absolute(href)))
    else:
        project["image"] = first(r'<img [^>]*src="([^"]+)"', article)
    return project


def read_site():
    source = (ROOT / "index.html").read_text()
    hero = source[source.index('<section class="hero">'):]
    hero = hero[:hero.index("</section>")]
    portfolio = source[source.index('id="portfolio"'):source.index('id="contact"')]
    articles = re.findall(r'<article class="project[^"]*".*?</article>', portfolio, re.S)
    return {
        "name": text(first(r"<h1>(.*?)</h1>", hero)),
        "role": text(first(r'<p class="hero-role">(.*?)</p>', hero)),
        "lede": text(first(r'<p class="hero-lede">(.*?)</p>', hero)),
        "location": text(first(r'<p class="eyebrow">(.*?)</p>', hero)),
        "projects": [parse_project(a) for a in articles],
    }


def esc(value):
    return html.escape(value, quote=True)


def img(path):
    # The page lives in portfolio/, the images one level up.
    return "../" + path


def thumb(path):
    """The smaller copy of a screenshot, when the site has one: plenty for print."""
    smaller = re.sub(r"(\.\w+)$", r"-thumb\1", path)
    return smaller if (ROOT / smaller).exists() else path


def breakable(url):
    """Lets a long link wrap after its slashes instead of mid-word."""
    return esc(url).replace("/", "/<wbr>")


def link_list(links):
    rows = "".join(
        f'<li><span>{esc(label)}</span><a href="{esc(url)}">{breakable(short(url))}</a></li>' for label, url in links
    )
    return f'<ul class="links">{rows}</ul>'


def featured_page(project, number, total):
    gallery = "".join(
        f'<figure><img src="{esc(img(thumb(src)))}" alt=""><figcaption>{esc(caption)}</figcaption></figure>'
        for src, caption in project["gallery"]
    )
    features = "".join(f"<li>{esc(f)}</li>" for f in project["features"])
    chips = "".join(f"<li>{esc(c)}</li>" for c in project["chips"])
    release = f'<p class="release">{esc(project["release"])}</p>' if project["release"] else ""
    return f"""
<section class="page project">
  <div class="media">
    <img class="banner" src="{esc(img(project['banner']))}" alt="">
    <div class="gallery">{gallery}</div>
  </div>
  <div class="info">
    <p class="count">Project {number:02d} of {total:02d}</p>
    <p class="stack">{esc(project['stack'])}</p>
    <h2><a href="{esc(project['link'])}">{esc(project['title'])}</a></h2>
    {release}
    <p class="summary">{esc(project['summary'])}</p>
    <ul class="features">{features}</ul>
    <ul class="chips">{chips}</ul>
    {link_list(project['links'])}
  </div>
</section>"""


def more_page(projects):
    cards = "".join(
        f"""<article>
      <img src="{esc(img(p['image']))}" alt=""{' class="logo"' if p['image'].endswith('400x400.jpg') else ''}>
      <p class="stack">{esc(p['stack'])}</p>
      <h3>{esc(p['title'])}</h3>
      <p>{esc(p['summary'])}</p>
      <a href="{esc(p['link'])}">{breakable(short(p['link']))}</a>
    </article>"""
        for p in projects
    )
    return f"""
<section class="page more">
  <header><p class="count">More projects</p><h2>Smaller builds and coursework</h2></header>
  <div class="grid">{cards}</div>
</section>"""


def cover_page(site, featured):
    index = "".join(
        f'<li><span>{i:02d}</span><b>{esc(p["title"])}</b><em>{esc(p["stack"])}</em></li>' for i, p in enumerate(featured, 1)
    )
    month = datetime.date.today().strftime("%B %Y")
    return f"""
<section class="page cover">
  <div class="cover-text">
    <p class="eyebrow">Portfolio · {esc(month)}</p>
    <h1>{esc(site['name'])}</h1>
    <p class="role">{esc(site['role'])}</p>
    <p class="lede">{esc(site['lede'])}</p>
    <ul class="contact">
      <li><a href="mailto:muneermilleror@gmail.com">muneermilleror@gmail.com</a></li>
      <li><a href="tel:+27671324695">+27 67 132 4695</a></li>
      <li><a href="{SITE}">muneermiller.github.io</a></li>
      <li><a href="https://github.com/MuneerMiller">github.com/MuneerMiller</a></li>
      <li><a href="https://www.linkedin.com/in/muneer-miller">linkedin.com/in/muneer-miller</a></li>
      <li>{esc(site['location'])}</li>
    </ul>
  </div>
  <div class="cover-side">
    <img class="portrait" src="../images/Profile_Pic.jpg" alt="">
    <p class="count">In this portfolio</p>
    <ol class="index">{index}<li><span>+</span><b>More projects</b><em>Smaller builds and coursework</em></li></ol>
  </div>
</section>"""


STYLE = """
@page { size: A4 landscape; margin: 0; }
* { box-sizing: border-box; }
:root { --ink: #1b1f1d; --muted: #5d6662; --line: #e2e0d8; --accent: #0f766e; --soft: #dff1ee; --bg: #f6f5f1; }
html, body { margin: 0; background: #fff; color: var(--ink); font-family: 'Inter', Arial, sans-serif;
  font-size: 9.5pt; line-height: 1.45; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
a { color: inherit; text-decoration: none; }
h1, h2, h3, p, ul, ol, figure { margin: 0; padding: 0; }
ul, ol { list-style: none; }
.page { width: 297mm; height: 210mm; padding: 16mm 18mm 18mm; overflow: hidden; page-break-after: always; position: relative; }
.page:last-child { page-break-after: auto; }
@media screen { body { background: #d9d8d2; } .page { margin: 12px auto; background: #fff; box-shadow: 0 4px 20px rgba(0,0,0,.12); } }
.count { color: var(--accent); font-size: 7.5pt; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; }
.stack { color: var(--accent); font-size: 8pt; font-weight: 600; letter-spacing: .03em; }

/* Cover */
.cover { display: grid; grid-template-columns: 1.35fr 1fr; gap: 16mm; background: var(--bg); }
.cover::before { content: ''; position: absolute; right: -40mm; top: -50mm; width: 170mm; height: 170mm; border-radius: 50%;
  background: radial-gradient(closest-side, rgba(15,118,110,.14), transparent); }
.cover-text { display: flex; flex-direction: column; justify-content: center; position: relative; }
.eyebrow { align-self: flex-start; margin-bottom: 7mm; padding: 1.2mm 3.5mm; border-radius: 99px; background: var(--soft);
  color: #0b5c55; font-size: 8.5pt; font-weight: 600; }
h1 { font-family: 'Fraunces', Georgia, serif; font-weight: 600; font-size: 38pt; line-height: 1.02; letter-spacing: -.02em; }
.role { margin: 4mm 0 5mm; color: var(--accent); font-size: 13pt; font-weight: 600; }
.lede { max-width: 120mm; color: var(--muted); font-size: 11pt; line-height: 1.55; }
.contact { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5mm 8mm; margin-top: 10mm; padding-top: 6mm;
  border-top: 1px solid var(--line); font-size: 9pt; font-weight: 500; }
.cover-side { position: relative; display: flex; flex-direction: column; justify-content: center; }
.portrait { width: 52mm; height: 58mm; object-fit: cover; object-position: 50% 30%; border-radius: 6mm; margin-bottom: 8mm;
  box-shadow: 0 2mm 8mm rgba(20,30,25,.12); }
.index { margin-top: 3mm; border-top: 1px solid var(--line); }
.index li { display: grid; grid-template-columns: 9mm 1fr; padding: 2.4mm 0; border-bottom: 1px solid var(--line); }
.index span { grid-row: span 2; color: var(--accent); font-weight: 700; font-size: 9pt; }
.index b { font-size: 10.5pt; font-weight: 600; }
.index em { color: var(--muted); font-style: normal; font-size: 8pt; }

/* Featured project */
.project { display: grid; grid-template-columns: 158mm 1fr; gap: 11mm; }
.media { display: flex; flex-direction: column; gap: 4mm; min-height: 0; }
.banner { width: 100%; aspect-ratio: 2 / 1; object-fit: cover; border-radius: 3mm; border: 1px solid var(--line); background: #0f3d39; }
.gallery { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; flex: 1; min-height: 0; }
.gallery figure { display: flex; flex-direction: column; min-height: 0; }
.gallery img { width: 100%; flex: 1; min-height: 0; object-fit: cover; object-position: top; border-radius: 2.5mm;
  border: 1px solid var(--line); background: #efeee8; }
.gallery figcaption { margin-top: 1.5mm; color: var(--muted); font-size: 7.5pt; font-weight: 500; }
.info { display: flex; flex-direction: column; min-width: 0; }
.info .stack { margin-top: 3mm; }
.info h2 { margin-top: 1mm; font-family: 'Fraunces', Georgia, serif; font-size: 24pt; font-weight: 600; line-height: 1.1; letter-spacing: -.01em; }
.release { margin-top: 1.5mm; color: var(--muted); font-size: 8.5pt; font-weight: 500; }
.summary { margin-top: 3.5mm; font-size: 9.5pt; }
.features { margin-top: 3.5mm; }
.features li { position: relative; padding-left: 4mm; margin-bottom: 1.4mm; color: var(--muted); font-size: 8.8pt; }
.features li::before { content: ''; position: absolute; left: 0; top: .68em; width: 2mm; height: .5mm; background: var(--accent); }
.chips { display: flex; flex-wrap: wrap; gap: 1.5mm; margin-top: 3mm; }
.chips li { padding: .8mm 2.6mm; border-radius: 1.5mm; background: #efeee8; font-size: 7.8pt; font-weight: 500; }
.links { margin-top: auto; padding-top: 4mm; border-top: 1px solid var(--line); }
.links li { display: grid; grid-template-columns: 27mm 1fr; gap: 2mm; padding: .8mm 0; font-size: 8pt; }
.links span { color: var(--muted); }
.links a { color: var(--accent); font-weight: 500; overflow-wrap: break-word; }

/* More projects */
.more header { margin-bottom: 6mm; }
.more h2 { margin-top: 1mm; font-family: 'Fraunces', Georgia, serif; font-size: 22pt; font-weight: 600; }
.grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6mm 7mm; }
.grid article { display: flex; flex-direction: column; min-width: 0; }
.grid img { width: 100%; height: 36mm; object-fit: cover; object-position: top; border-radius: 2.5mm; border: 1px solid var(--line);
  background: #e9ecef; margin-bottom: 2.5mm; }
.grid img.logo { object-fit: contain; padding: 4mm; }
.grid h3 { margin: .8mm 0 1mm; font-size: 10.5pt; font-weight: 600; }
.grid p:not(.stack) { color: var(--muted); font-size: 8.2pt; line-height: 1.4; }
.grid a { margin-top: 1.5mm; color: var(--accent); font-size: 7.8pt; font-weight: 500; overflow-wrap: break-word; }
"""


def build():
    site = read_site()
    featured = [p for p in site["projects"] if p["featured"]]
    others = [p for p in site["projects"] if not p["featured"]]
    pages = [cover_page(site, featured)]
    pages += [featured_page(p, i, len(featured)) for i, p in enumerate(featured, 1)]
    for start in range(0, len(others), 6):
        pages.append(more_page(others[start:start + 6]))
    document = f"""<!DOCTYPE html>
<html lang="en-ZA">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(site['name'])} Portfolio</title>
<meta name="robots" content="noindex">
<!-- Generated by tool/portfolio.py from index.html. Edit the site, then rebuild; don't edit this file by hand. -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Inter:wght@400;500;600;700&display=swap">
<style>{STYLE}</style>
</head>
<body>{''.join(pages)}
</body>
</html>
"""
    out = ROOT / "portfolio" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(document)
    print(f"Wrote {out.relative_to(ROOT)}: {len(featured)} featured projects, {len(others)} more")


if __name__ == "__main__":
    build()
