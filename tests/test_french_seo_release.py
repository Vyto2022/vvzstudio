import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://vvzstudio.com"
HOME = "/"
LANDING = "/creation-site-internet-tarbes.html"
LEADS = "/local-business-website-fr.html"
HOMEPAGES = {"fr": HOME, "en": "/index-en.html", "ru": "/index-ru.html", "x-default": HOME}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.parse_text = (ROOT / (path.lstrip("/") or "index.html")).read_text(encoding="utf-8")
        self.feed(self.parse_text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def elements(self, tag, **attrs):
        return [
            values for name, values in self.tags
            if name == tag and all(values.get(key) == value for key, value in attrs.items())
        ]

    def headings(self):
        return re.findall(r"<h1\b[^>]*>([^<]+)</h1>", self.parse_text)


class FrenchSeoReleaseTests(unittest.TestCase):
    def test_homepage_and_service_metadata(self):
        expected = {
            HOME: "Sites internet, automatisation et logiciels sur mesure",
            LANDING: "Création de sites vitrines à Tarbes pour artisans et TPE",
            LEADS: "Centralisez et suivez les demandes clients de votre entreprise",
        }
        titles = []
        for path, heading in expected.items():
            with self.subTest(path=path):
                page = Page(path)
                self.assertEqual(page.headings(), [heading])
                self.assertEqual(page.elements("html", lang="fr"), [{"lang": "fr"}])
                self.assertEqual([x["href"] for x in page.elements("link", rel="canonical")],
                                 [BASE_URL + path])
                self.assertEqual([x["content"] for x in page.elements("meta", property="og:url")],
                                 [BASE_URL + path])
                self.assertEqual(len(page.elements("meta", name="description")), 1)
                self.assertFalse(any("noindex" in x["content"] for x in page.elements("meta", name="robots")))
                titles.append(re.search(r"<title>([^<]+)</title>", page.parse_text).group(1))
        self.assertEqual(len(titles), len(set(titles)))
        self.assertEqual(Page(LANDING).elements("link", rel="alternate"), [])

    def test_homepage_alternates_and_service_links(self):
        for path in set(HOMEPAGES.values()):
            with self.subTest(path=path):
                page = Page(path)
                self.assertEqual(
                    {x["hreflang"]: x["href"] for x in page.elements("link", rel="alternate")},
                    {language: BASE_URL + url for language, url in HOMEPAGES.items()},
                )
        home = Page(HOME)
        links = {a["href"] for a in home.elements("a") if "href" in a}
        for target in (LANDING, LEADS, "#automatisation", "#application-metier", "#contact"):
            self.assertIn(target, links)
        self.assertTrue(Page(LANDING).elements("a", href=LEADS))
        self.assertTrue(Page(LEADS).elements("a", href="/presentations/erp-suite/#simulation"))

    def test_sitemap_routes_and_aliases(self):
        locs = [
            urlsplit(node.text).path
            for node in ElementTree.parse(ROOT / "sitemap.xml").findall(".//{*}loc")
        ]
        self.assertEqual(len(locs), len(set(locs)))
        for path in (HOME, LANDING, LEADS):
            self.assertIn(path, locs)
        for alias in ("/index.html", "/index-fr.html", "/landing-page-agency-fr.html"):
            self.assertNotIn(alias, locs)
        self.assertTrue(Page("/html-sitemap.html").elements("a", href=LANDING))

    def test_quote_form_preserves_fields_and_project_values(self):
        home = Page(HOME)
        form = home.parse_text.split('<form id="quoteForm"', 1)[1].split("</form>", 1)[0]
        parser = HTMLParser()
        fields = {}
        labels = set()
        parser.handle_starttag = lambda tag, attrs: collect(tag, dict(attrs))

        def collect(tag, attrs):
            if tag in {"input", "select", "textarea"}:
                fields[attrs["name"]] = (attrs["id"], "required" in attrs)
            if tag == "label":
                labels.add(attrs["for"])

        parser.feed("<form" + form + "</form>")
        self.assertEqual(set(fields), {"name", "phone", "email", "city", "business", "project", "message"})
        self.assertEqual({name for name, (_, required) in fields.items() if required},
                         {"name", "email", "city", "business", "message"})
        self.assertEqual(labels, {field_id for field_id, _ in fields.values()})
        self.assertIn('<option value="Python / Backend">Application sur mesure', form)

    def test_nginx_differentiates_direct_and_internal_index_requests(self):
        for filename in ("vvzstudio.conf", "vvzstudio-staging.conf"):
            with self.subTest(filename=filename):
                config = (ROOT / "deploy/nginx" / filename).read_text(encoding="utf-8")
                self.assertIn('if ($request_uri ~ "^/index[.]html(?:[?]|$)")', config)
                self.assertRegex(config, r"return 301 /\$is_args\$args;\s+}\s+try_files \$uri =404;")
                self.assertIn("return 301 /creation-site-internet-tarbes.html$is_args$args;", config)


if __name__ == "__main__":
    unittest.main()
