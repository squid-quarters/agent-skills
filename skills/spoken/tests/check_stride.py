"""Optional browser regression test. Requires agent-browser and FFmpeg on PATH."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

SKILL = Path(__file__).resolve().parents[1]


def main():
    session = "spoken-" + uuid4().hex[:12]

    def browser(*args):
        return subprocess.run(["agent-browser", "--session", session, *args],
                              text=True, capture_output=True, check=True, timeout=45).stdout

    def check(expression):
        result = json.loads(browser("eval", expression, "--json"))
        if result["data"]["result"] is not True:
            raise AssertionError(expression)

    def wait(expression):
        browser("wait", "--fn", expression)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for script, args in (("reader", ["demo", "--out", root / "plain"]),
                             ("upgrade", [root / "plain", "--out", root / "site"])):
            subprocess.run([sys.executable, "-B", SKILL / f"scripts/{script}.py", *args], check=True)
        try:
            browser("set", "viewport", "375", "667")
            browser("open", (root / "site/index.html").as_uri())
            wait("document.querySelector('audio').readyState >= 1 && document.fonts.status === 'loaded'")
            check("document.body.classList.contains('motion') && document.getElementById('byline').textContent === ''")
            subprocess.run([sys.executable, "-B", SKILL / "scripts/upgrade.py", root / "plain",
                            "--voice", "Kokoro Heart", "--out", root / "voiced"], check=True)
            browser("set", "viewport", "320", "700")
            browser("open", (root / "voiced/index.html").as_uri())
            wait("document.body.classList.contains('motion') && document.fonts.status === 'loaded'")
            check(r"""(() => {
                const credit = document.getElementById('byline');
                const rect = credit.getBoundingClientRect();
                return credit.innerText.split(/\s+/).join(' ') === 'AI voice Kokoro Heart'
                    && rect.height > 0 && rect.left >= document.getElementById('changeArt').getBoundingClientRect().right
                    && rect.right <= document.getElementById('sleep').getBoundingClientRect().left;
            })()""")
            browser("set", "viewport", "375", "667")
            browser("open", (root / "site/index.html").as_uri())
            wait("document.querySelector('audio').readyState >= 1 && document.fonts.status === 'loaded'")
            browser("eval", "document.querySelector('audio').muted = true")
            check("localStorage.getItem('spoken-motion:bird') === null")
            for name in ("Raspberry", "Herb", "Kumquat"):
                check(f"document.getElementById('artName').textContent === '{name}'")
                browser("click", "#changeArt")
            check("document.getElementById('artName').textContent === 'Raspberry'")

            # A paused still illustration redraws for each choice.
            browser("click", "#settings")
            check("document.getElementById('scene').value === 'perch'")
            browser("click", "#animate")
            browser("eval", """window.drawStride = ((draw) => (ctx, state) => {
                window.scenePaint = state.scene;
                draw(ctx, state);
            })(window.drawStride)""")
            for value in ("flight", "perch", "flight"):
                browser("eval", f"""(() => {{
                    const select = document.getElementById('scene');
                    select.value = '{value}';
                    select.dispatchEvent(new Event('change', {{bubbles: true}}));
                }})()""")
                wait(f"window.scenePaint === '{value}'")
            check("document.querySelector('audio').paused")
            browser("click", "#animate")
            browser("click", "#closeSheet")
            wait("!document.querySelector('#sheet').open")
            browser("open", (root / "site/index.html").as_uri() + "?scene=perch#herb")
            wait("document.getElementById('scene')?.value === 'perch'")
            check("document.getElementById('artName').textContent === 'Herb'")
            browser("open", (root / "site/index.html").as_uri())
            wait("document.getElementById('scene')?.value === 'flight'")
            check("document.getElementById('artName').textContent === 'Raspberry'")
            wait("document.querySelector('audio').readyState >= 1")

            browser("set", "viewport", "320", "700")
            # A chapter selected from Listen should reload with a reachable Resume
            # button. A direct transcript fragment is tested separately below.
            browser("click", "#chapter")
            browser("eval", """(() => {
                const a=document.querySelector('nav li:last-child a');
                a.firstChild.textContent='A long chapter heading with a great deal of text '.repeat(3);
                a.querySelector('.when').textContent='4:37:58';
            })()""")
            check("""(() => {
                const stamp=document.querySelector('nav li:last-child .when');
                const range=document.createRange(); range.selectNodeContents(stamp);
                const box=stamp.getBoundingClientRect();
                return range.getClientRects().length===1 && [stamp.closest('a'),document.querySelector('#sheet')].every(el=>{
                    const rect=el.getBoundingClientRect();
                    return rect.left<=box.left && box.right<=rect.right && el.scrollWidth<=el.clientWidth+1;
                });
            })()""")
            browser("click", "nav li:last-child a")
            wait("document.querySelector('audio').currentSrc.endsWith('the-return.wav') && "
                 "!document.querySelector('audio').seeking && !document.querySelector('#status').textContent")
            browser("reload")
            wait("document.body.classList.contains('motion') && document.querySelector('audio').readyState>=1")
            check("document.getElementById('resume').getClientRects().length > 0")
            browser("click", "#resume")
            wait("document.querySelector('audio').currentSrc.endsWith('the-return.wav') && "
                 "!document.querySelector('audio').seeking && !document.querySelector('#status').textContent")
            check("document.querySelector('audio').paused && document.querySelector('audio').currentTime === 0")
            browser("click", "#previous-section")
            wait("document.querySelector('audio').currentSrc.endsWith('the-bank.wav') && "
                 "!document.querySelector('audio').seeking && !document.querySelector('#status').textContent")
            browser("eval", "document.querySelector('audio').muted = true")

            browser("set", "viewport", "375", "667")
            browser("focus", "#mascot")
            browser("press", "Enter")
            following = "document.querySelector('#followNow').getAttribute('aria-pressed')==='true'"
            wait(following)
            check("document.activeElement.matches('.passage[aria-current]')")
            # Even single-pixel scroll events should add up to intentional movement.
            browser("eval", """(async()=>{for(let i=0;i<8;i++){
                window.scrollBy(0,1); await new Promise(requestAnimationFrame)
            }return scrollY})()""")
            check("!document.querySelector('#follow').checked")
            browser("click", "#followNow")
            check(following)
            browser("click", "#listenTab")
            browser("click", "#sleep")
            browser("click", "#sleepPanel button:last-child")
            wait("!document.querySelector('#sheet').open")
            browser("eval", "document.querySelector('audio').currentTime = 11.25")
            wait("!document.querySelector('audio').seeking")
            browser("click", "#toggle")
            wait("document.querySelector('audio').currentSrc.endsWith('the-return.wav') && "
                 "document.querySelector('audio').readyState >= 1 && !document.querySelector('#status').textContent")
            check("document.querySelector('audio').paused && document.querySelector('audio').currentTime === 0")
            browser("click", "#previous-section")
            wait("document.querySelector('audio').currentSrc.endsWith('the-bank.wav') && "
                 "document.querySelector('audio').readyState >= 1")
            browser("click", "#mascot")
            browser("scroll", "down", "650")
            wait("document.querySelector('#followNow').getAttribute('aria-pressed')==='false'")
            browser("click", "#followNow")
            wait(following)
            check("document.querySelector('audio').paused && document.querySelector('audio').currentTime === 0")
            check("document.querySelector('.passage[aria-current]').getBoundingClientRect().top < "
                  "document.querySelector('#player').getBoundingClientRect().top")
            browser("click", "#next-section")
            wait("document.querySelector('audio').currentTime === 0 && "
                 "document.querySelector('audio').currentSrc.endsWith('the-return.wav') && "
                 "document.querySelector('audio').readyState >= 1")
            browser("click", "#settings")
            browser("click", "#bigger")
            browser("click", "#closeSheet")
            wait("!document.querySelector('#sheet').open")
            check(following)
            browser("click", "#toggle")
            wait("document.querySelector('audio').currentTime > 0")
            browser("scroll", "up", "550")
            wait("document.querySelector('#followNow').getAttribute('aria-pressed')==='false'")
            browser("focus", "#followNow")
            browser("press", "Enter")
            wait(following)
            check("!document.querySelector('audio').paused && document.querySelector('#follow').checked")
            browser("click", "#listenTab")
            browser("click", "#changeArt")
            check("!document.querySelector('audio').paused")
            browser("click", "#readTab")
            check(following)
            browser("click", "#toggle")
            browser("open", (root / "site/index.html").as_uri() + "?scene=perch#content-the-return")
            browser("reload")
            wait("document.activeElement.id==='content-the-return' && document.body.classList.contains('reading')")
            check("document.querySelector('audio').paused && !document.querySelector('#follow').checked")

            # Leaving a linked passage for Listen must not reopen that stale
            # fragment after a different chapter has been selected.
            browser("click", "#listenTab")
            browser("click", "#chapter")
            browser("click", "nav li:first-child a")
            wait("document.querySelector('audio').currentSrc.endsWith('the-bank.wav') && "
                 "!document.querySelector('audio').seeking && !document.querySelector('#status').textContent")
            browser("click", "#forward")
            wait("!document.querySelector('audio').seeking && !document.querySelector('#status').textContent")
            browser("reload")
            wait("document.body.classList.contains('motion') && document.querySelector('audio').readyState>=1")
            check("document.getElementById('resume').getClientRects().length > 0")
            check("!location.hash && location.search==='?scene=perch' && "
                  "document.getElementById('listenTab').getAttribute('aria-pressed')==='true'")
            browser("click", "#resume")
            wait("document.querySelector('audio').currentSrc.endsWith('the-return.wav') && "
                 "!document.querySelector('audio').seeking && !document.querySelector('#status').textContent")
            check("document.querySelector('audio').paused && Math.abs(document.querySelector('audio').currentTime-3)<.01")

            # With an enhancement missing, the original controls must accept pointer input.
            for asset in ("stride.js", "motion.css"):
                file = root / "site" / asset
                file.rename(root / asset)
                browser("open", (root / "site/index.html").as_uri())
                browser("reload")
                wait("document.querySelector('audio').readyState>=1 && !document.getElementById('transport').hidden")
                check("""!document.body.classList.contains('motion') && ['audio','#next-section'].every(s=>{
                    const el=document.querySelector(s),r=el.getBoundingClientRect();
                    return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                })""")
                browser("click", "#next-section")
                wait("document.querySelector('audio').currentSrc.endsWith('the-return.wav')")
                (root / asset).rename(file)
            print("Stride browser checks passed")
        finally:
            browser("close")


if __name__ == "__main__":
    main()
