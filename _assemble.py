from html import escape
from pathlib import Path
import json
import re
import sys


SITE_URL = "https://systemswithjudgment.com"
COPY_MARKER = re.compile(r"^<!--\s*copy:([a-z0-9_.-]+)\s*-->$")
COPY_PLACEHOLDER = re.compile(r"\{\{(copy|attr|entity):([a-z0-9_.-]+)\}\}")
INCLUDE_PLACEHOLDER = re.compile(r"\{\{include:([A-Za-z0-9_.-]+)\}\}")
EMPHASIS = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
FAQ_QUESTION = re.compile(r"^faq\.question_(\d+)$")

# Addresses that only send visitors on to another page. To bring a page back, take its
# line out here and run `npm run build`: its copy and template are still in the repository.
FORWARDS = {
    # Since December 24, 2026: /digital-twin/ says what the second brain page said.
    "/secondbrain": "/digital-twin/",
}
SHARE_CARD = re.compile(
    r'<title>[^<]*</title>'
    r'|<meta (?:name="(?:description|twitter:[a-z:]+)"|property="og:[a-z:_]+")[^>]*>'
)


class PageCopy:
    def __init__(self, values, path):
        self.values = values
        self.path = path
        self.used = set()

    def raw(self, key):
        try:
            value = self.values[key]
        except KeyError as error:
            raise ValueError(f"Missing copy value in {self.path}: {key}") from error
        self.used.add(key)
        return value

    def inline_html(self, key):
        value = escape(self.raw(key))
        return EMPHASIS.sub(r"<em>\1</em>", value)

    def attribute(self, key):
        return escape(self.raw(key), quote=True)

    def entity(self, key):
        return "".join(
            f"&#{ord(character)};"
            if ord(character) > 127
            else escape(character, quote=True)
            for character in self.raw(key)
        )

    def assert_all_used(self):
        unused = sorted(set(self.values) - self.used)
        if unused:
            raise ValueError(
                f"Copy values in {self.path} are not used by the page build: "
                + ", ".join(unused)
            )


def read_copy(path):
    lines = Path(path).read_text(encoding="utf8").splitlines()
    values = {}

    for line_number, line in enumerate(lines):
        match = COPY_MARKER.fullmatch(line.strip())
        if not match:
            continue

        key = match.group(1)
        if key in values:
            raise ValueError(f"Duplicate copy key in {path}: {key}")

        value_lines = []
        for candidate in lines[line_number + 1 :]:
            if not candidate.strip():
                break
            value_lines.append(candidate.strip())

        if not value_lines:
            raise ValueError(
                f"Copy key {key} must be followed immediately by a paragraph"
            )
        values[key] = " ".join(value_lines)

    if not values:
        raise ValueError(f"No copy values found in {path}")

    return PageCopy(values, path)


def expand_includes(text, source):
    """Replace {{include:_file.html}} with that file's contents.

    Shared fragments, such as the Cal.com booking calendar in _booking.html,
    live in one file and appear on every page that includes them.
    """

    def replace(match):
        path = Path(match.group(1))
        if not path.exists():
            raise ValueError(f"{source} includes {path}, which does not exist")
        return path.read_text(encoding="utf8").strip()

    return INCLUDE_PLACEHOLDER.sub(replace, text)


def assert_no_placeholders(body, source):
    if any(token in body for token in ("{{copy:", "{{attr:", "{{entity:", "{{include:")):
        raise ValueError(f"Unresolved placeholder in {source}")
    return body


def read_static_body(path):
    """A hand-written page body that may pull in shared fragments."""
    text = Path(path).read_text(encoding="utf8").strip()
    return assert_no_placeholders(expand_includes(text, path), path)


def fill_template(template_path, copy):
    template = expand_includes(
        Path(template_path).read_text(encoding="utf8").strip(), template_path
    )

    def replace(match):
        mode, key = match.groups()
        if mode == "attr":
            return copy.attribute(key)
        if mode == "entity":
            return copy.entity(key)
        return copy.inline_html(key)

    body = COPY_PLACEHOLDER.sub(replace, template)
    if any(token in body for token in ("{{copy:", "{{attr:", "{{entity:")):
        raise ValueError(f"Unresolved copy placeholder in {template_path}")
    return body


def faq_numbers(copy):
    numbers = sorted(
        int(match.group(1))
        for match in (FAQ_QUESTION.match(key) for key in copy.values)
        if match
    )
    if numbers != list(range(1, len(numbers) + 1)):
        raise ValueError(
            f"FAQ questions in {copy.path} must be numbered 1 to {len(numbers)} "
            f"without gaps; found {numbers}"
        )
    return numbers


def build_homepage_jsonld(copy):
    questions = []
    for number in faq_numbers(copy):
        questions.append(
            {
                "@type": "Question",
                "name": copy.raw(f"faq.question_{number}"),
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": copy.raw(f"faq.answer_{number}"),
                },
            }
        )

    return json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": ["Organization", "ProfessionalService"],
                    "@id": f"{SITE_URL}/#org",
                    "name": copy.raw("organization.name"),
                    "url": f"{SITE_URL}/",
                    "description": copy.raw("organization.description"),
                    "areaServed": "Music",
                    "founder": [
                        {"@id": f"{SITE_URL}/#john"},
                        {"@id": f"{SITE_URL}/#tsotne"},
                    ],
                },
                {
                    "@type": "Person",
                    "@id": f"{SITE_URL}/#john",
                    "name": copy.raw("founders.john.name"),
                    "url": "https://www.linkedin.com/in/johnvon/",
                    "sameAs": ["https://www.linkedin.com/in/johnvon/"],
                    "jobTitle": copy.raw("schema.founder_job_title"),
                    "worksFor": {"@id": f"{SITE_URL}/#org"},
                },
                {
                    "@type": "Person",
                    "@id": f"{SITE_URL}/#tsotne",
                    "name": copy.raw("founders.tsotne.name"),
                    "url": "https://www.linkedin.com/in/tsotnetunes/",
                    "sameAs": ["https://www.linkedin.com/in/tsotnetunes/"],
                    "jobTitle": copy.raw("schema.founder_job_title"),
                    "worksFor": {"@id": f"{SITE_URL}/#org"},
                },
                {
                    "@type": "FAQPage",
                    "@id": f"{SITE_URL}/#faq",
                    "mainEntity": questions,
                },
            ],
        },
        indent=2,
        ensure_ascii=False,
    ).replace("</", "<\\/")


def build_press_jsonld():
    return json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "Press and interviews",
            "url": f"{SITE_URL}/press",
            "about": {
                "@type": "Person",
                "name": "John von Seggern",
                "url": "https://www.linkedin.com/in/johnvon/",
                "sameAs": ["https://www.linkedin.com/in/johnvon/"],
            },
            "isPartOf": {
                "@type": "WebSite",
                "name": "Systems with Judgment",
                "url": f"{SITE_URL}/",
            },
        },
        indent=2,
        ensure_ascii=False,
    )


def build_secondbrain_jsonld(title, description):
    return json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "@id": f"{SITE_URL}/secondbrain#article",
            "headline": title,
            "description": description,
            "url": f"{SITE_URL}/secondbrain",
            "mainEntityOfPage": f"{SITE_URL}/secondbrain",
            "about": {
                "@type": "DefinedTerm",
                "name": "Second brain",
                "description": (
                    "An AI agent that holds a company's context, does the recurring "
                    "work on a schedule, and knows what to escalate to a person."
                ),
            },
            "author": {
                "@type": "Person",
                "name": "John von Seggern",
                "url": "https://www.linkedin.com/in/johnvon/",
                "sameAs": ["https://www.linkedin.com/in/johnvon/"],
            },
            "publisher": {
                "@type": "Organization",
                "name": "Systems with Judgment",
                "url": f"{SITE_URL}/",
            },
            "isPartOf": {
                "@type": "WebSite",
                "name": "Systems with Judgment",
                "url": f"{SITE_URL}/",
            },
        },
        indent=2,
        ensure_ascii=False,
    ).replace("</", "<\\/")


def render_html(
    *,
    title,
    description,
    path,
    body,
    structured_data,
    site_name,
    og_image_alt,
    noindex=False,
):
    fonts = Path("_fonts.css").read_text(encoding="utf8").strip()
    css = Path("_page.css").read_text(encoding="utf8")
    js = Path("_page.js").read_text(encoding="utf8")

    # Social scrapers need absolute URLs. The query string is bumped when the
    # card art changes so platforms fetch the new version.
    og_image = f"{SITE_URL}/assets/og-image.png?v=3"

    # A page that should not appear in search (the 404 page) gets a robots tag
    # instead of a canonical URL.
    indexing = (
        '<meta name="robots" content="noindex">'
        if noindex
        else f'<link rel="canonical" href="{SITE_URL}{path}">'
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{escape(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{escape(description, quote=True)}">
{indexing}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{escape(site_name, quote=True)}">
<meta property="og:url" content="{SITE_URL}{path}">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(description, quote=True)}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{escape(og_image_alt, quote=True)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(title, quote=True)}">
<meta name="twitter:description" content="{escape(description, quote=True)}">
<meta name="twitter:image" content="{og_image}">
<meta name="twitter:image:alt" content="{escape(og_image_alt, quote=True)}">
<meta name="theme-color" content="#0B0D12">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script type="application/ld+json">
{structured_data}
</script>
<script>
(function () {{
  try {{
    if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {{
      document.documentElement.classList.add('wf-play');
    }}
  }} catch (e) {{}}
}})();
</script>
<style>
{fonts}

{css}
</style>
</head>
{body}
<script src="/site-config.js"></script>
<script>
{js}
</script>
</body>
</html>
"""


def render_forward(target):
    """The page at an address that has moved.

    GitHub Pages cannot answer with a redirect, so the page itself sends the visitor on,
    before it is drawn. The rest of the address goes with them (#book, ?utm_source=...),
    and the Back button still leads to where they came from. Without scripts the refresh
    does it; it is in a <noscript> because the two together race, and the refresh, which
    drops the rest of the address, can win. The canonical address and the share card are
    those of the new page, for search engines and for links shared earlier.
    """
    new_page = Path(target.strip("/"), "index.html").read_text(encoding="utf8")
    card = "\n".join(SHARE_CARD.findall(new_page))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<link rel="canonical" href="{SITE_URL}{target}">
<script>location.replace("{target}" + location.search + location.hash)</script>
<noscript><meta http-equiv="refresh" content="0; url={target}"></noscript>
{card}
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>
:root {{ color-scheme: light dark; }}
/* only a visitor who is still here after a moment sees the words */
body {{ margin: 20vh auto 0; max-width: 34ch; padding: 0 20px; font: 17px/1.5 system-ui, sans-serif; text-align: center; opacity: 0; animation: late 0s 1.5s forwards; }}
@keyframes late {{ to {{ opacity: 1; }} }}
</style>
</head>
<body>
<p>This page has moved. <a href="{target}">Go to the new page</a></p>
</body>
</html>
"""


def build_secondbrain():
    """The second brain page: shown only when its address does not forward (FORWARDS)."""
    copy = read_copy("secondbrain.md")
    title = copy.raw("page.title")
    description = copy.raw("page.description")
    html = render_html(
        title=title,
        description=description,
        path="/secondbrain",
        body=fill_template("_secondbrain.body.html", copy),
        structured_data=build_secondbrain_jsonld(title, description),
        site_name=copy.raw("organization.name"),
        og_image_alt=copy.raw("page.share_image_alt"),
    )
    copy.assert_all_used()
    return html


def write_or_check(path, html, check_only):
    output = Path(path)
    if check_only:
        if not output.exists() or output.read_text(encoding="utf8") != html:
            raise SystemExit(
                f"{path} is out of date. Run `npm run build` and commit the result."
            )
        return

    with output.open("w", encoding="utf8", newline="\n") as handle:
        handle.write(html)
    print("wrote", path, output.stat().st_size)


def main():
    unknown_args = [arg for arg in sys.argv[1:] if arg != "--check"]
    if unknown_args:
        raise SystemExit(f"Unknown argument: {unknown_args[0]}")
    check_only = "--check" in sys.argv[1:]

    # The homepage (index.html) is not built here any more: it is the page built
    # from _home/ (see "The homepage" in README.md). The page built from index.md
    # was the homepage until December 2026 and stays at /classic, out of search
    # results, so there is one homepage for search engines.
    copy = read_copy("index.md")
    home_body = fill_template("_page.body.html", copy)
    home_jsonld = build_homepage_jsonld(copy)
    home_html = render_html(
        title=copy.raw("page.title"),
        description=copy.raw("page.description"),
        path="/classic",
        body=home_body,
        structured_data=home_jsonld,
        site_name=copy.raw("organization.name"),
        og_image_alt=copy.raw("page.share_image_alt"),
        noindex=True,
    )
    copy.assert_all_used()

    press_title = "Press and Interviews | John von Seggern | Systems with Judgment"
    press_description = (
        "Selected press, interviews, and podcasts with John von Seggern on where AI "
        "genuinely helps, where it oversells itself, and what still needs a person in the loop."
    )
    press_body = read_static_body("_press.body.html")
    press_html = render_html(
        title=press_title,
        description=press_description,
        path="/press",
        body=press_body,
        structured_data=build_press_jsonld(),
        site_name="Systems with Judgment",
        og_image_alt=(
            "John von Seggern and Tsotne Arbolishvili. AI automation for music companies. "
            "45 daily tasks at Futureproof, 3x Icon enrollment, 15K to 60K followers."
        ),
    )

    if "/secondbrain" in FORWARDS:
        secondbrain_html = render_forward(FORWARDS["/secondbrain"])
    else:
        secondbrain_html = build_secondbrain()

    # GitHub Pages serves 404.html for any address that does not exist.
    not_found_html = render_html(
        title="Page not found | Systems with Judgment",
        description=(
            "This page does not exist. Systems with Judgment builds AI systems "
            "for founders and small teams; start at the homepage or book a free "
            "30-minute session."
        ),
        path="/404",
        body=read_static_body("_404.body.html"),
        structured_data=json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": "Page not found",
                "isPartOf": {
                    "@type": "WebSite",
                    "name": "Systems with Judgment",
                    "url": f"{SITE_URL}/",
                },
            },
            indent=2,
            ensure_ascii=False,
        ),
        site_name="Systems with Judgment",
        og_image_alt=copy.raw("page.share_image_alt"),
        noindex=True,
    )

    write_or_check("classic.html", home_html, check_only)
    write_or_check("press.html", press_html, check_only)
    write_or_check("secondbrain.html", secondbrain_html, check_only)
    write_or_check("404.html", not_found_html, check_only)

    # Search engines get every public page, by its canonical address. "/" is the
    # homepage built from _home/, and "/digital-twin/" a page built from it too.
    # An address that forwards is not a page.
    public = ["/", "/digital-twin/", "/secondbrain", "/press"]
    indexed = [path for path in public if path not in FORWARDS]

    # Industry pages (use-cases/*.md), campaign landing pages (landing/*.md),
    # and unlisted partner pages (partners/*.md) share one build: copy from
    # Markdown, layout from their template.
    page_sets = [
        ("use-cases", "_usecase.body.html", False),
        ("landing", "_landing.body.html", False),
        ("partners", "_partner.body.html", True),
    ]
    for folder, template, noindex in page_sets:
        for source in sorted(Path(folder).glob("*.md")):
            page = read_copy(source)
            title = page.raw("page.title")
            description = page.raw("page.description")
            path = f"/{source.stem}.html"
            body = fill_template(template, page)
            html = render_html(
                title=title, description=description, path=path, body=body,
                structured_data=json.dumps({
                    "@context": "https://schema.org", "@type": "WebPage",
                    "name": title, "description": description, "url": SITE_URL + path,
                }, ensure_ascii=False).replace("</", "<\\/"),
                site_name="Systems with Judgment",
                og_image_alt="Systems with Judgment: John von Seggern and Tsotne Arbolishvili",
                noindex=noindex,
            )
            page.assert_all_used()
            write_or_check(f"{source.stem}.html", html, check_only)
            if not noindex:
                indexed.append(path)

    write_or_check("sitemap.xml", build_sitemap(indexed), check_only)

    if check_only:
        print("Built pages are up to date.")


def build_sitemap(paths):
    urls = "\n".join(
        f"  <url>\n    <loc>{SITE_URL}{path}</loc>\n  </url>" for path in paths
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n"
        "</urlset>\n"
    )


if __name__ == "__main__":
    main()
