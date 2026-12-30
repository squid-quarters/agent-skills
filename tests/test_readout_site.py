"""Check actual Readout typography on the marketing page and its report."""
import json
from pathlib import Path
import subprocess
import unittest
from uuid import uuid4

SITE = Path(__file__).resolve().parents[1] / "docs" / "readout"


class ReadoutSite(unittest.TestCase):
    def setUp(self):
        self.session = "readout-site-" + uuid4().hex[:12]
        self.addCleanup(self.browser, "close")

    def browser(self, *args):
        return subprocess.run(["agent-browser", "--session", self.session, *args],
                              capture_output=True, text=True, check=True, timeout=45).stdout

    def evaluate(self, script):
        result = json.loads(self.browser("eval", script, "--json"))
        self.assertTrue(result["success"], result)
        return result["data"]["result"]

    def test_prose_and_controls(self):
        for path in (SITE / "index.html", SITE / "sample/index.html"):
            self.browser("open", path.as_uri())
            self.browser("wait", "--fn", "document.fonts.status==='loaded'")
            for width in (1280, 375):
                with self.subTest(page=path, width=width):
                    self.browser("set", "viewport", str(width), "800")
                    self.assertEqual(self.evaluate("""(() => {
                      const errors = [];
                      const slides = document.querySelectorAll('main > section.slide');
                      if (!slides.length || !document.querySelector('main h1 span')) errors.push('opening');
                      if (document.documentElement.scrollWidth > innerWidth) errors.push('page overflow');
                      for (const slide of slides) {
                        const prose = slide.querySelectorAll('p:not(.costs, figure *, li *, blockquote *)');
                        if (slide.querySelectorAll('h1,h2').length !== 1 || prose.length > 1)
                          errors.push('slide shape: ' + slide.id);
                        for (const p of prose) {
                          const style = getComputedStyle(p);
                          if (!p.matches('.say') || Math.abs(parseFloat(style.textIndent) / parseFloat(style.fontSize) - 1.4) > 0.01
                              || style.textAlign !== (p.querySelector('code,.ref') ? 'start' : 'justify')
                              || style.textAlignLast !== 'start' || style.hyphens !== 'auto')
                            errors.push(p.textContent);
                        }
                      }
                      if (!document.querySelector('main p.say')) errors.push('missing prose');
                      for (const el of document.querySelectorAll('code,figcaption,.costs,blockquote,button,[role=status]'))
                        if (parseFloat(getComputedStyle(el).textIndent)) errors.push('indented ' + el.tagName);
                      return errors;
                    })()"""), [])
            if path.parent == SITE:
                self.assertEqual(self.evaluate("document.querySelector('#guests').value"), '36')
                self.assertEqual(self.evaluate("document.querySelector('#motion').dataset.icon"), 'play')
                self.evaluate("document.querySelector('#guests').focus(); true")
                self.browser("press", "End")
                self.assertEqual(self.evaluate("document.querySelector('#total').textContent"), "2 boats · $480")
                self.assertEqual(self.evaluate("document.querySelector('#guests').value"), '80')


if __name__ == "__main__":
    unittest.main()
