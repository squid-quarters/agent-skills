"""Offline checks for the static Pages tree. Run with python3 -B tests/test_site.py."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit, unquote
from hashlib import sha256
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'docs'


class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = []
        self.links = []
        self.resources = []
        self.feed(path.read_text())
        self.close()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == 'id':
                self.ids.append(value)
            elif name == 'href' and tag == 'a':
                self.links.append(value)
            elif name in ('href', 'src', 'poster'):
                self.resources.append(value)


class Pages(unittest.TestCase):
    def test_public_directory(self):
        self.assertTrue((SITE / '.nojekyll').is_file())
        for path in SITE.rglob('*'):
            with self.subTest(path=path):
                self.assertFalse(path.is_symlink())
                self.assertFalse(path.name.startswith('.') and path != SITE / '.nojekyll')
                self.assertNotIn(path.suffix.lower(), {'.md', '.py', '.sh'})

    def test_static_paths_work_below_project_prefix(self):
        pages = {path: Links(path) for path in SITE.rglob('*.html')}
        for page, parsed in pages.items():
            with self.subTest(page=page):
                self.assertEqual(len(parsed.ids), len(set(parsed.ids)))
                for address in parsed.links + parsed.resources:
                    url = urlsplit(address)
                    if url.netloc or url.scheme:
                        self.assertNotIn(address, parsed.resources)
                        self.assertEqual(url.scheme, 'https')
                        self.assertEqual(url.netloc, 'github.com')
                        continue
                    path = unquote(url.path)
                    if path.startswith('/'):
                        self.assertEqual(page.name, '404.html')
                        self.assertTrue(path.startswith('/agent-skills/'))
                        target = SITE / path[len('/agent-skills/'):]
                    else:
                        target = page.parent / path if path else page
                    self.assertTrue(target.resolve().is_relative_to(SITE))
                    if target.is_dir():
                        target = target / 'index.html'
                    self.assertTrue(target.is_file(), address)
                    if url.fragment:
                        self.assertIn(url.fragment, pages[target.resolve()].ids)
        for css in SITE.rglob('*.css'):
            for path in re.findall(r'url\(["\x27]?([^"\x27)]+)', css.read_text()):
                if not path.startswith('data:'):
                    self.assertTrue((css.parent / path).is_file(), path)

    def test_release_commands_and_examples(self):
        for name in ('spoken', 'readout'):
            index = (SITE / name / 'index.html').read_text()
            self.assertIn('npx skills add squid-quarters/agent-skills --skill ' + name, index)
            self.assertIn('href="sample/index.html"', index)
            self.assertLess(index.index('class="explain"'), index.index('id="example"'))
            self.assertLess(index.index('id="example"'), index.index('id="install"'))
        reader = SITE / 'spoken/sample'
        for asset in ('stride.js', 'player.js', 'motion.js', 'motion.css', 'reader.css', 'fraunces.woff2', 'OFL.txt'):
            self.assertEqual((reader/asset).read_bytes(), (ROOT/'skills/spoken/assets'/asset).read_bytes())
        timeline = json.loads((reader/'timeline.json').read_text())
        track, = timeline['tracks']
        self.assertEqual(sha256((reader/track['src']).read_bytes()).hexdigest(), track['sha256'])
        self.assertEqual(timeline['cues'][0]['end_ms'], 8136)
        article = json.loads((ROOT/'skills/spoken/fixtures/article.json').read_text())
        self.assertIn(article['title'], (reader/'index.html').read_text())
        self.assertEqual([item['id'] for section in article['sections'] for item in section['passages']],
                         [cue['id'] for cue in timeline['cues']])

    def test_static_ferry_matches_the_starting_manifest(self):
        drawing = ElementTree.parse(SITE / 'readout/crossing.svg')
        seats = drawing.findall('.//*[@data-seat]')
        self.assertEqual(sorted(int(x.get('data-seat')) for x in seats), list(range(40)))
        self.assertEqual(sum('aboard' in x.get('class') for x in seats), 36)


if __name__ == '__main__':
    unittest.main()
