# NGN University FAQs prototype

Prototype for moving the three FAQ links out of their own row in the Northeastern Global News masthead.

- `index.html`: the new "University FAQs" hub page
- `homepage.html`: the homepage with the announcements row removed and one "University FAQs" link in the umbrella nav, the menu and the footer

Header, footer, stylesheets and theme scripts are copies of the live site's own (`ngn/`), fetched 2026-12-04; only `url()` paths were made absolute. Analytics, consent and other third-party scripts are removed. The hub's content is built from the live story-link and layout markup with the design system's utility classes; it adds no stylesheet of its own.

Rebuild with `python3 build.py`; refresh the live copies first with `python3 build.py fetch`.

Not for publication. Pages are marked `noindex`.
