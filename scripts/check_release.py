"""Check the built archive and rehearse the Sunday release in a disposable tree."""
from datetime import datetime, timedelta
import json
import os
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SLUG = "release-check-example"
PROBE = "Synthetic release check"
ENV = dict(os.environ, JEKYLL_ENV="production",
           PAGES_REPO_NWO="Just-Insane/just-insane.github.io")


class Links(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.links = []
        self.nodes = []
        self.read = file.read_text()
        self.feed(self.read)


    def handle_starttag(self, tag, pairs):
        item = dict(pairs)
        self.nodes.append((tag, item))
        href = item.get("href") if tag in ("a", "link") else item.get("src")
        if href and href.startswith("/") and not href.startswith("//"):
            self.links.append(href)

    def by_class(self, name):
        return [attrs for tag, attrs in self.nodes
                if name in attrs.get("class", "").split()]


def build(tree, target):
    subprocess.run(["bundle", "exec", "jekyll", "build", "--safe",
                    "--source", str(tree), "--destination", str(target)],
                   cwd=ROOT, env=ENV, check=True)


def check(site):
    pages = list(site.rglob("*.html"))
    search = json.loads((site / "search.json").read_text())
    archive = Links(site / "archive/index.html")
    articles = [x["href"] for x in archive.by_class("post")]
    assert articles and articles == list(search), "Archive/search ordering or paths differ"
    assert len(articles) == len(set(articles))
    home = Links(site / "index.html")
    assert home.by_class("cta")[0]["href"] == articles[0]
    for tag, attrs in home.nodes:
        if tag == "img":
            assert attrs.get("alt"), "Add feature_alt for the homepage illustration"
    feed = ET.parse(site / "feed.xml").findall("{*}entry")
    ids = [entry.findtext("{*}id") for entry in feed]
    assert len(ids) == len(set(ids)) and ids
    # Atom is newest first. Break equal timestamps by slug before truncating.
    order = [(-datetime.fromisoformat(entry.findtext("{*}published")).timestamp(),
              entry.findtext("{*}id").rstrip("/").split("/")[-1]) for entry in feed]
    assert order == sorted(order), "Unstable Atom order for simultaneous posts"
    assert urlsplit(feed[0].find("{*}link").get("href")).path == articles[0]
    sitemap = {urlsplit(x.text).path for x in ET.parse(site / "sitemap.xml").findall("{*}url/{*}loc")}
    assert set(articles) <= sitemap
    for series in (site / "series").glob("*/index.html"):
        sequence = [a["href"] for a in Links(series).by_class("post")]
        assert sequence and len(sequence) == len(set(sequence)), series
        for i, path in enumerate(sequence):
            member = Links(site / unquote(path).lstrip("/") / "index.html")
            for label, index in (("prev", i - 1), ("next", i + 1)):
                expected = [sequence[index]] if 0 <= index < len(sequence) else []
                assert [a["href"] for a in member.by_class(label)] == expected, path
    for file in pages:
        page = Links(file)
        for href in page.links:
            local = site / unquote(urlsplit(href).path).lstrip("/")
            assert (local / "index.html" if local.is_dir() else local).is_file(), (file, href)
        if page.by_class("body"):
            canonical = [a for tag, a in page.nodes if tag == "link" and a.get("rel") == "canonical"]
            assert len(canonical) == 1 and canonical[0]["href"].startswith("https://"), file
            for tag, attrs in page.nodes:
                if tag == "img":
                    assert attrs.get("alt"), file
    print(f"Verified {len(articles)} articles and {len(pages)} HTML pages")
    return articles, ids


def main():
    original, old_ids = check(ROOT / "_site")
    with tempfile.TemporaryDirectory() as temp:
        tree = Path(temp).resolve() / "source"
        site = Path(temp).resolve() / "render"
        shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns(
            ".git", ".bundle", "vendor", "_site", "node_modules", ".jekyll-cache"))
        draft = tree / "_drafts" / (SLUG + ".md")
        draft.write_text(f"---\ntitle: {PROBE}\ncategories: [Blog]\n---\n\nA harmless sample.\n")
        future = tree / "_posts" / ("2099-01-01-" + SLUG + ".md")
        future.write_text(draft.read_text())
        build(tree, site)
        assert check(site) == (original, old_ids)
        assert not any(site.rglob("*" + SLUG + "*"))
        future.unlink()
        # Use a whole-second timestamp with an explicit offset, as in a real
        # release. Keep the test independent of the CI host's timezone/clock.
        latest = ET.parse(ROOT / "_site/feed.xml").findtext("{*}entry/{*}published")
        stamp = datetime.fromisoformat(latest) + timedelta(seconds=1)
        # Give the disposable render its own clock, after the synthetic post.
        with (tree / "_config.yml").open("a") as config:
            config.write((stamp + timedelta(seconds=1)).strftime('\ntime: "%Y-%m-%d %H:%M:%S %z"\n'))
        released = tree / "_posts" / (stamp.strftime("%Y-%m-%d-") + SLUG + ".md")
        released.write_text(draft.read_text().replace("title:", "date: " + stamp.strftime('"%Y-%m-%d %H:%M:%S %z"') + "\ntitle:"))
        draft.unlink()
        build(tree, site)
        after, ids = check(site)
        assert after[1:] == original and SLUG in after[0], (stamp, after, original)
        assert SLUG in ids[0] and ids[1:] == old_ids[:len(ids)-1]
        assert not Links(site / "index.html").by_class("art")
        assert PROBE in (site / "index.html").read_text()
        assert "A harmless sample.".lower() in json.loads((site / "search.json").read_text())[after[0]]
        print("Passed draft exclusion, future exclusion and isolated release promotion")


if __name__ == "__main__":
    main()
