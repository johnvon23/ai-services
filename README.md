# Systems with Judgment: AI Systems for Founders and Small Teams

A static landing page for John von Seggern and Tsotne Arbolishvili’s AI systems work with founders and small teams, rooted in music education and music technology.

## The homepage

The homepage (`index.html`, at `/`) speaks to the owner of any small business:
"Hand your busywork to AI. Keep the final say.", with a 3D model of a small shop,
the apps an owner already has, and an ordinary day in four examples to try. (From
December 20 to 21, 2026 it was the digital twin page, which now has an address of
its own, below.) It is not built by `_assemble.py`. Its source is in `_home/`
(React, Vite, Tailwind and the Liquid Glass UI kit; GitHub Pages does not serve a
folder whose name starts with `_`), and the built page is committed here:
`index.html`, its script and stylesheet in `app/`, the model's first pictures in
`twins/`, a few images in `assets/`, and the kit's licence in `licenses/`.

To change it, edit its words in `_home/content/homepage/01-small-business.md` (the
same `copy:` comments as `index.md`; words it does not set come from
`_home/content/home.md`), or its code in `_home/src/`, then:

```sh
cd _home
npm ci
npm run build:live     # builds the page into _home/dist-live/
npm run check:live
npm run place:live     # the homepage: writes ../index.html, replaces ../app/ and ../twins/
cd ..
npm run check
```

and commit. Requires Node.js 20.19+. The deploy workflow does not build this
page: what is committed is what is live. `_home/README.md` has the details, and
the other pages that were tested beside this one (their preview is at
https://tsotnetunes.github.io/swj-simple-home-hveotkybd549/versions/).

The page reads this site's `site-config.js` (the Cal.com event, the PostHog key)
and sends the same events as the other pages, with the model steps and choices
in addition (`twin_step_changed`, `answer_selected`).

### The digital twin page, at /digital-twin/

`/digital-twin/` is "Create a digital twin of your music business". It takes the
place of the second brain page: what `/secondbrain` says about Nova is there in
the twin's own words (what a twin does that a chatbot does not, one real day of
ours, what is inside, the limits it works within).

Since December 24, 2026 `/secondbrain` sends visitors on to `/digital-twin/`, with
the rest of the address (`#book`, `?utm_source=...`). GitHub Pages cannot answer
with a redirect, so `secondbrain.html` is a small page that does it at once; it is
not in the sitemap, and the site checks fail when a page links to the old address.
The list of such addresses is `FORWARDS` in `_assemble.py`. The second brain page's
words (`secondbrain.md`) and template (`_secondbrain.body.html`) are still here: to
bring it back, take its line out of `FORWARDS`, take the check for it out of
`scripts/check-site.mjs`, and run `npm run build`.

Its words are in `_home/content/twins/04-twin-all.md`. It is built from `_home/`
like the homepage, into the folder `digital-twin/`, which holds all it needs:
`index.html`, its own `app/`, `twins/` and `assets/`. Nothing in that folder
changes when the homepage is rebuilt and placed. To update it on purpose:

```sh
cd _home
npm run build:live && npm run check:live
npm run place:live -- digital-twin
cd ..
npm run check
```

It is public and in the sitemap, with its own canonical address.
`_home/live.json` lists both pages. A change to the code both share
(`_home/src/`) reaches each page only when that page is placed.

### The homepage before both, at /classic

The homepage until December 2026 ("AI systems for founders and small teams") is
still built from `index.md` and `_page.body.html`, now as `classic.html`
(`/classic`). It carries a `noindex` tag and is not in the sitemap, so search
engines keep one homepage. The industry, landing and partner pages link to its
sections (`/classic#case-studies`, `/classic#segments`).

To make it the homepage again: in `_assemble.py`, write it to `index.html` with
`path="/"` and without `noindex=True`; in `scripts/check-site.mjs`, read `html`
from `index.html` and remove the block of checks on `homepage`; point the
`/classic#` links in the three templates back to `/#`; delete `classic.html`,
`app/` and `twins/`; then `npm run build` and `npm run check`. Or revert the
commit that made the change.

## Local preview

Requires Node.js 20+ and Python 3.

```sh
npm run build
npm run check
npm run dev
```

Then open `http://localhost:3000`.

Edit `index.md` to change any text of the /classic page, then run `npm run build`
to regenerate `classic.html`. (The homepage and /digital-twin/ have their own steps,
above.) Keep the `copy:` comments in place; the paragraph below each comment is the
editable value. Markdown emphasis such as `*this*` is supported.

For layout or behavior changes, edit `_page.body.html` (the /classic template),
`_page.css`, or `_page.js`.
The press page is hand-written HTML in `_press.body.html`, and the 404 page in
`_404.body.html`. Run `npm run build` after any of these changes. All pages
share one inlined stylesheet and script, assembled by `_assemble.py`. A
template can pull in a shared fragment with `{{include:_file.html}}`.
`npm run check` confirms the generated HTML is current and runs the copy checks.

## Deploys

The live site is **GitHub Pages**, serving the `main` branch as committed
(`CNAME` points `systemswithjudgment.com` at it). Pages are served as flat
files, so `press.html` answers at `/press` and `classic.html` at
`/classic`. `vercel.json` is kept for a possible Vercel move but is not what
serves the site today.

Every push to `main` runs `.github/workflows/build-pages.yml`, which rebuilds
every page (including `404.html`, which GitHub Pages shows for any missing
address) and `sitemap.xml` from the Markdown copy, runs the checks, and commits
the result back to `main` if it differs. So editing `index.md` or a page in
`use-cases/` on GitHub and committing is enough to deploy a copy change;
running `npm run build` locally first just makes the bot commit a no-op. The
workflow does not rebuild the homepage: see "The homepage" above.

## Booking

Every page that books ends with the same Cal.com calendar (`#book`): the
homepage, /digital-twin/, /press, the industry pages and the landing page. The
embed code lives once, in `_booking.html`, exactly as Cal.com supplies it,
together with the "Open the calendar in a new tab" link. To change the event,
paste Cal.com's new embed code there and update `bookingUrl` in
`site-config.js`; the site checks fail if the two disagree. Every booking
button reads "Free 30-minute session" and jumps to the calendar on its own page.

## Analytics

Button clicks (`book_session_click`, with the button's placement), scroll
depth, the calendar scrolled into view (`calendar_viewed`), the calendar drawn
by Cal.com (`calendar_loaded`), a completed booking (`booking_completed`) and a
calendar that fails to load (`calendar_failed`) are pushed to
`window.dataLayer`. They also go to PostHog once `posthogKey` in
`site-config.js` holds a project key; while it is empty, no analytics script
loads. No setting stores cookies. `posthogCookieless: true` counts returning
visitors with PostHog's daily anonymous hash, but only after "Cookieless
tracking" is switched on in the PostHog project's settings (otherwise PostHog
drops the events); `false` counts every page load as a new visitor.

Links to the site from outreach (PDFs, emails) should carry UTM tags, for
example `?utm_source=plus8&utm_medium=pdf&utm_campaign=one-pager`. PostHog
records them with the page view, and the calendar passes them on to Cal.com.

## Search

`sitemap.xml` is generated by the build from every public page, and
`robots.txt` points to it. The 404 page, `/classic` and the old design snapshot
`index-b.html` carry a `noindex` tag so they stay out of search results. The
homepage is drawn by its script: its `<head>` carries the title, description,
canonical address, share card and structured data as plain HTML.

## Site checks

`npm run check` requires a few exact strings of the /classic page: the H1, the
button label "Free 30-minute session", several section headings and the NDA
sentence. For the homepage it checks that the built page is the public one at
`/` and that every file it asks for is committed. It fails when a footer links to
the second brain page. It also
fails on text under 13px, spaced capitals or a blinking animation in
`_page.css`. Rewording a required string on GitHub makes the deploy workflow
fail, so change `scripts/check-site.mjs` in the same commit.

## Social share card

The homepage has its own card, `assets/og-home-2.png`: its headline, the line
under it and its 3D model. `/digital-twin/` has `assets/og-home-1.png`. They are
drawn in `_home/` (`npm run card`), named in `_home/live.json`, and placed here
with the pages. To change one, give it a new file name there (`og-home-3.png`),
since platforms keep a card by its address; `_home/README.md` has the steps.

Every other page shares `assets/og-image.png`, which is generated, not
hand-drawn. Regenerate it after any brand change:

```sh
python3 scripts/make-og-image.py
```

It needs Pillow, and caches the two typefaces in `.fontcache/` on first run.
The colours at the top of the script mirror the tokens in `_page.css`.

## Favicons

`favicon.svg`, `favicon.ico` and `apple-touch-icon.png` are generated from
the decision-node mark (grey process boxes, coral decision diamond):

```sh
python3 scripts/make-favicons.py
```

## Previous design

`index-b.html` is a self-contained snapshot of the earlier cream-and-serif
page, kept for reference. It is not linked from the site.

## Landing page for the referral one-pager

`/music-tech.html` ("AI automation for music, audio tech and education teams")
repeats the referral one-pager's promise, steps and examples, so a reader who
follows the PDF's link finds the same page they just read. Edit its copy in
`landing/music-tech.md` and its layout in `_landing.body.html`. Another
campaign page is one more Markdown file in `landing/`.

## Unlisted partner landing pages

Private member-offer pages live in `partners/*.md` and use `_partner.body.html`
(for example, `partners/mamas-in-music.md` builds `/mamas-in-music.html`). They
carry a `noindex` tag and are excluded from `sitemap.xml` and homepage links so
they stay link-only.

## Industry outreach pages

Six short landing pages cover record labels, publishers, distributors, venues
and promoters, artists and managers, and schools and education. Edit their copy
in `use-cases/*.md` and layout in `_usecase.body.html`, then run `npm run build`.
The /classic page links to each page. Use the explicit `.html` URLs when sharing;
they work on both GitHub Pages and the local Python preview server.
All pages use the shared styles, script, booking configuration, and social metadata.
The build workflow regenerates these pages along with the original three pages.
