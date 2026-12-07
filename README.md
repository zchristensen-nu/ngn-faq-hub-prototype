# NGN University FAQs prototype

Prototype for moving the three FAQ links out of their own row in the Northeastern Global News masthead.

- `index.html`: the new "University FAQs" hub page
- `homepage.html`: the homepage with the announcements row removed and one "University FAQs" link in the umbrella nav, the menu and the footer

Both pages sit under the homepage's masthead, menu and footer. Those, the stylesheets and the theme scripts are copies of the live site's own (`ngn/`), fetched 2026-12-04; only `url()` paths were made absolute. Analytics, consent and other third-party scripts are removed. The hub's content is built from the live story-link and layout markup with the design system's utility classes; it adds no stylesheet of its own.

Each FAQ lists its sections as jump links. Federal Landscape's are the page's own. The other two pages have no sections today: theirs are proposed groupings, each linking to the first question of its group through the anchor that question already has.

Rebuild with `python3 build.py`; refresh the live copies first with `python3 build.py fetch`.

Not for publication. Pages are marked `noindex`.
