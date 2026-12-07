#!/usr/bin/env python3
"""Builds the two prototype pages from copies of the live site.

  index.html     the "University FAQs" hub page (new), under the same masthead
  homepage.html  the homepage with the announcements row removed and one
                 "University FAQs" link in the umbrella nav, menu and footer

Run fetch (python3 build.py fetch) to refresh src/ and ngn/ from the live
site, then python3 build.py to rebuild the pages. Header, footer, stylesheets
and theme scripts are the live site's own; only url() paths are made absolute.
"""
import html
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).parent
SRC = ROOT / "src"
ORIGIN = "https://news.northeastern.edu"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
HUB_LABEL = "University FAQs"
HUB_HREF = "./"

# Order: most recently updated first. Copy is drawn from each FAQ's own
# sections and questions; dates are the "Last updated" line on each page.
#
# Sections: Federal Landscape's are the page's own. The other two pages have
# no sections today, so theirs are proposed groupings; each links to the first
# question of its group through the anchor that question already has.
FAQS = [
    {
        "title": "Federal Landscape",
        "href": f"{ORIGIN}/federal-landscape-faq/",
        "updated": "December 2, 2026",
        "blurb": "How changes in federal policy affect research and teaching, student support, immigration and international issues, and belonging at Northeastern.",
        "image": f"{ORIGIN}/wp-content/uploads/2025/01/research_1400.jpg",
        "alt": "Researchers in blue lab coats work at benches in a Northeastern laboratory.",
        "sections": [
            ("General", "#general"),
            ("Research and Teaching", "#research-and-teaching"),
            ("Student Support", "#student-support"),
            ("Immigration and International Issues", "#immigration-and-international-issues"),
            ("Belonging", "#belonging"),
        ],
    },
    {
        "title": "Marymount Manhattan College Merger",
        "href": f"{ORIGIN}/marymount-manhattan-college-merger-faq/",
        "updated": "July 9, 2025",
        "blurb": "Why Marymount Manhattan College merged with Northeastern, and what it means for the college’s name and its campus in New York City.",
        "image": f"{ORIGIN}/wp-content/uploads/2024/05/Marymount1400.jpg",
        "alt": "The Marymount Manhattan College building in New York City.",
        "sections": [
            ("The Merger", "#h-why-did-marymount-manhattan-college-merge-with-northeastern-university"),
            ("Academic Programs", "#h-how-did-the-merger-affect-mmc-s-existing-degree-programs"),
            ("Tuition and Financial Aid", "#h-how-does-the-merger-affect-tuition-and-financial-aid-for-currently-enrolled-mmc-students"),
            ("Faculty and Staff", "#h-how-does-the-merger-affect-the-employment-of-mmc-faculty-and-staff"),
            ("Legacy and Growth", "#h-how-will-northeastern-university-new-york-city-preserve-mmc-s-unique-legacy"),
        ],
    },
    {
        "title": "Safe Campuses, Civil Discourse",
        "href": f"{ORIGIN}/safe-campuses-civil-discourse-faq/",
        "updated": "October 28, 2024",
        "blurb": "University policy on demonstrations and campus safety, and how to report bias, harassment or discrimination.",
        "image": f"{ORIGIN}/wp-content/uploads/2023/12/neu_4f22p968g.jpg",
        "alt": "Northeastern’s Boston campus.",
        "sections": [
            ("University Statements", "#h-did-northeastern-s-leadership-release-a-statement-following-the-attack-on-israel"),
            ("Campus Safety", "#h-what-is-the-administration-doing-to-protect-nbsp-students-on-northeastern-s-campuses"),
            ("Protests and Demonstrations", "#h-what-are-the-university-s-policies-for-holding-protests-demonstrations-on-campus"),
            ("Discipline and Policy", "#h-what-is-the-disciplinary-process-for-students-who-violate-the-university-s-policy-on-events-or-hate-speech"),
            ("The Encampment", "#h-what-are-the-basic-facts-surrounding-the-encampment-that-took-place-on-northeastern-s-boston-campus"),
            ("Support and Reporting", "#h-where-can-students-find-support-and-resources"),
        ],
    },
]


def curl(url: str) -> bytes:
    return subprocess.run(["curl", "-sSL", "-A", UA, url], check=True, capture_output=True).stdout


def fetch() -> None:
    SRC.mkdir(exist_ok=True)
    bust = int(time.time())  # the edge cache can serve a months-old copy
    (SRC / "home.html").write_bytes(curl(f"{ORIGIN}/?proto={bust}"))


# --- assets ---------------------------------------------------------------

assets: dict[str, str] = {}  # live URL -> local path


def localize(url: str, kind: str) -> str:
    url = html.unescape(url)
    if url.startswith("//"):
        url = "https:" + url
    if url not in assets:
        ext = "css" if kind == "css" else "js"
        folder = ROOT / "ngn" / ("js" if kind == "js" else "")
        folder.mkdir(parents=True, exist_ok=True)
        n = sum(1 for v in assets.values() if v.endswith("." + ext)) + 1
        rel = f"ngn/{'js/' if kind == 'js' else ''}{n:02d}.{ext}"
        if not (ROOT / rel).exists() or "fetch" in sys.argv:
            body = curl(url).decode("utf-8", "replace")
            if kind == "css":
                base = url.split("?")[0]
                body = re.sub(
                    r"url\(\s*(['\"]?)(?!data:|https?:|//|#)([^'\")]+)\1\s*\)",
                    lambda m: f"url({m.group(1)}{urljoin(base, m.group(2))}{m.group(1)})",
                    body,
                )
            (ROOT / rel).write_text(body)
        assets[url] = rel
    return assets[url]


def is_theme_script(src: str) -> bool:
    src = html.unescape(src)
    ours = "ngn-theme/build" in src or "ngn-app/build" in src
    return ours and "adobe-target" not in src


# --- shared page surgery --------------------------------------------------


def strip_and_localize(page: str, title: str) -> str:
    # Stylesheets: copy the site's own; fonts stay on their CDNs.
    def css(m: re.Match) -> str:
        href = re.search(r"href=(['\"])(.*?)\1", m.group(0)).group(2)
        if ORIGIN not in html.unescape(href):
            return m.group(0)
        return f'<link rel="stylesheet" href="{localize(href, "css")}">'

    page = re.sub(r"<link[^>]+rel=['\"]stylesheet['\"][^>]*>", css, page)

    # Scripts: keep only the theme's own bundles (menu, app bar, layout).
    def script(m: re.Match) -> str:
        src = re.search(r"src=(['\"])(.*?)\1", m.group(1) or "")
        if src and is_theme_script(src.group(2)):
            rel = localize(src.group(2), "js")
            if (ROOT / rel).stat().st_size:  # CSS-only entries ship an empty .js
                return f'<script defer src="{rel}"></script>'
        return ""

    page = re.sub(r"<script\b([^>]*)>.*?</script>", script, page, flags=re.S)
    page = re.sub(r"<noscript\b.*?</noscript>", "", page, flags=re.S)
    page = re.sub(r"<link[^>]+rel=['\"](?:canonical|alternate|shortlink|preload|modulepreload|dns-prefetch|preconnect|EditURI|https://api\.w\.org/)['\"][^>]*>", "", page)
    page = re.sub(r"<meta[^>]+(?:name|property)=['\"](?:robots|og:[^'\"]+|twitter:[^'\"]+|article:[^'\"]+|description|parsely-[^'\"]+)['\"][^>]*>", "", page)
    page = re.sub(r"<title>.*?</title>", f'<title>{title}</title>\n<meta name="robots" content="noindex,nofollow">', page, count=1, flags=re.S)

    # Root-relative links point at the live site.
    page = re.sub(r"""(href|action)=(['"])/(?!/)""", rf"\1=\2{ORIGIN}/", page)
    return page


def add_hub_links(page: str) -> str:
    """One hub link in the umbrella nav, the fullscreen menu and the footer."""
    # Umbrella nav, App Bar masthead (homepage): links are bare <a> in a <nav>.
    m = re.search(r'(<nav[^>]*aria-label="Umbrella navigation"[^>]*>)(.*?)(</nav>)', page, flags=re.S)
    if m:
        link_class = re.search(r'<a class="([^"]+)"', m.group(2)).group(1)
        link = f'<a class="{link_class}" href="{HUB_HREF}">{HUB_LABEL}</a>'
        page = page[: m.end(2)] + link + page[m.end(2) :]

    # Menu lists (legacy header umbrella, fullscreen menu, footer): the item
    # goes after "Faculty & Staff" in the umbrella lists, after "Newsletter"
    # in the footer's.
    item = f'<li class="menu-item menu-item-type-post_type menu-item-object-page"><a href="{HUB_HREF}">{HUB_LABEL}</a></li>'
    page, n_umbrella = re.subn(
        r'(<li[^>]*menu-item-242854[^>]*><a href="[^"]*">Faculty &(?:amp|#038); Staff</a></li>)', rf"\1 {item}", page
    )
    footer_start = page.find("<footer")
    head, footer = page[:footer_start], page[footer_start:]
    footer, n_footer = re.subn(r'(<li[^>]*><a href="[^"]*">Newsletter</a></li>)', rf"\1 {item}", footer, count=1)
    assert n_umbrella >= 1 and n_footer == 1, (n_umbrella, n_footer)
    return head + footer


def remove_announcements(page: str) -> str:
    """Drops the announcements row and the same menu inside the fullscreen menu."""
    # The App Bar row: the .ngn-bar whose nav is labeled "Announcements".
    page, n_bar = re.subn(
        r'<div class="ngn-bar[^"]*"><div class="bar__wrapper[^"]*"><nav[^>]*aria-label="Announcements"[^>]*>.*?</nav></div></div>',
        "",
        page,
        flags=re.S,
    )
    page, n_menu = re.subn(
        r'<div class="fullscreen-menu__primary-menu">\s*<ul id="menu-university-announcements[^"]*"[^>]*>.*?</ul>\s*</div>',
        "",
        page,
        flags=re.S,
    )
    assert n_menu == 1, n_menu
    return page


# --- the hub page ---------------------------------------------------------
# Every class below is a design-system utility or a class the homepage's own
# story links and layouts carry; the page adds no stylesheet.

TITLE = (  # Display_SM_Light, stepping up to Display_LG_Light from the expanded breakpoint
    "is-family-serif-display is-weight-light is-size-34 has-line-height-40 has-letter-spacing-none "
    "expanded:is-size-48 expanded:has-line-height-48 has-my-none"
)
DEK = "is-family-sans is-weight-light is-size-19 has-line-height-28 has-letter-spacing-comfortable has-mt-compact has-mb-none"
HEADLINE = (
    "is-family-display-condensed is-weight-medium is-size-23 has-line-height-28 has-letter-spacing-minimal "
    "medium:is-family-display-condensed medium:is-weight-medium medium:is-size-28 medium:has-line-height-36 medium:has-letter-spacing-minimal "
    "hover:group:has-color-shift active:group:has-color-shift"
)
BLURB = "blurb is-family-sans is-weight-light is-size-15 has-line-height-20 has-letter-spacing-comfortable has-mt-micro hover:group:has-color-shift active:group:has-color-shift"
META = "is-family-sans is-weight-normal is-size-13 has-line-height-16 has-letter-spacing-slight has-mt-base has-mb-none"
LABEL = "is-family-sans is-weight-bold is-size-13 has-line-height-16 has-letter-spacing-slight is-uppercase has-mt-none has-mb-base"
SECTION_LINK = (
    "is-family-sans is-weight-normal is-size-15 has-line-height-20 has-inherit-color has-decoration-none "
    "hover:has-decoration-underline focus-visible:has-decoration-underline"
)


def story_link(faq: dict) -> str:
    """The homepage's story link, text beside a 3:2 image from the expanded breakpoint."""
    src = faq["image"]
    return (
        '<div class="story-link-v3 is-mode-rich">'
        f'<a href="{faq["href"]}" class="group focus-visible:has-outline has-decoration-none is-flex-col compact:is-flex-col '
        'expanded:is-flex-row-reverse expanded:is-justify-between has-gap-medium">'
        '<div class="has-grow-off has-shrink-on is-aspect-3-2 has-basis-half">'
        f'<img width="840" height="560" src="{src}?w=840" srcset="{src}?w=840 840w, {src}?w=1260 1260w" '
        'sizes="(min-width: 840px) 420px, 100vw" class="is-max-width should-fill-width is-aspect-3-2 is-fit-cover" '
        f'alt="{html.escape(faq["alt"])}" decoding="async"></div>'
        '<div class="is-post-link-elements-text is-flex is-flex-col has-basis-half">'
        f'<h2 class="{HEADLINE}">{faq["title"]}</h2>'
        f'<div class="{BLURB}">{faq["blurb"]}</div>'
        f'<p class="{META}">Last updated {faq["updated"]}</p>'
        "</div></a></div>"
    )


def section_list(faq: dict) -> str:
    """A FAQ's sections, each a jump link into the live page."""
    links = "".join(
        f'<div class="layout__cell is-flex is-flex-col"><a class="{SECTION_LINK}" href="{faq["href"]}{anchor}">{label}</a></div>'
        for label, anchor in faq["sections"]
    )
    return (
        f'<nav class="layout" aria-label="{faq["title"]} sections">'
        f'<h3 class="{LABEL}">Sections</h3>'
        f'<section class="layout__body is-list has-gap-compact">{links}</section>'
        "</nav>"
    )


def faq_row(faq: dict) -> str:
    return (
        '<div class="layout__cell is-flex is-flex-col"><section class="layout">'
        '<section class="layout__body is-list expanded:is-grid-large has-gap-expanded has-horizontal-divider expanded:has-vertical-divider">'
        f'<div class="layout__cell is-flex is-flex-col has-basis-full expanded:is-col-span-16">{story_link(faq)}</div>'
        f'<div class="layout__cell is-flex is-flex-col has-basis-full expanded:is-col-span-8">{section_list(faq)}</div>'
        "</section></section></div>"
    )


def hub_main() -> str:
    rows = "".join(faq_row(f) for f in FAQS)
    return f"""
<div class="page__content">
<section class="layout alignregion is-screen-px-responsive has-mt-extra-large has-mb-section">
<header class="layout__header">
<h1 class="{TITLE}">University FAQs</h1>
<p class="{DEK}">Northeastern’s answers on university-wide developments, updated as new information becomes available.</p>
</header>
</section>
<section class="layout alignregion is-screen-px-responsive has-mb-region has-top-section-divider">
<section class="layout__body is-list has-gap-expanded has-horizontal-divider has-pt-compact">{rows}</section>
</section>
</div>
"""


def build() -> None:
    home = strip_and_localize((SRC / "home.html").read_text(), "Northeastern Global News (prototype)")
    home = add_hub_links(remove_announcements(home))
    home = home.replace(f'href="{ORIGIN}" rel="home"', 'href="homepage.html" rel="home"')
    (ROOT / "homepage.html").write_text(home)

    # The hub sits under the same masthead, menu and footer as the homepage.
    hub, n = re.subn(r"(<main\b[^>]*>).*?(</main>)", lambda m: m.group(1) + hub_main() + m.group(2), home, count=1, flags=re.S)
    assert n == 1
    hub = re.sub(r'<body class="[^"]*"', '<body class="wp-singular page-template-default page wp-theme-ngn-theme"', hub, count=1)
    hub = hub.replace("<title>Northeastern Global News (prototype)</title>", f"<title>{HUB_LABEL} - Northeastern Global News (prototype)</title>")
    (ROOT / "index.html").write_text(hub)
    (ROOT / ".nojekyll").write_text("")
    print("built", len(home), len(hub), "assets", len(assets))


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    build()
