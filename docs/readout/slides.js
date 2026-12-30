// The same theme preference and slide keys as the standalone report.
(() => {
  const root = document.documentElement;
  const system = matchMedia('(prefers-color-scheme: dark)');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const themeKey = 'readout-theme';
  function restoreTheme(value) {
    if (value === 'light' || value === 'dark') root.dataset.theme = value;
    else delete root.dataset.theme;
  }
  try { restoreTheme(localStorage.getItem(themeKey)); } catch { /* Private browsing. */ }
  window.addEventListener('storage', event => {
    if (event.key === themeKey) restoreTheme(event.newValue);
  });
  document.querySelector('#theme').onclick = () => {
    const dark = root.dataset.theme ? root.dataset.theme === 'dark' : system.matches;
    restoreTheme(dark ? 'light' : 'dark');
    try { localStorage.setItem(themeKey, root.dataset.theme); } catch { /* Keep the change locally. */ }
  };
  const header = document.querySelector('.mast');
  const slides = [...document.querySelectorAll('main > .slide')];
  const progress = document.querySelector('.reading-progress');
  document.querySelector('.bar').hidden = false;

  let target = null, settle;
  function unlock() { target = null; clearTimeout(settle); }
  function step(direction) {
    // Give taller slides another screen before moving to the next heading.
    const y = target ?? scrollY;
    const view = innerHeight - header.offsetHeight;
    const starts = slides.map(slide => slide.offsetTop - header.offsetHeight);
    const index = Math.max(0, starts.findLastIndex(top => top <= y + view / 2));
    const top = starts[index];
    const end = top + slides[index].offsetHeight - view;
    let dest;
    if (direction > 0) {
      dest = y < end - 5 ? Math.min(end, y + view * .9) : starts[index + 1] ?? root.scrollHeight - innerHeight;
    } else {
      dest = y > top + 5 ? Math.max(top, y - view * .9) : Math.max(starts[index - 1] ?? 0, top - view);
    }
    unlock();
    if (!reduced.matches) {
      target = dest;
      settle = setTimeout(unlock, 900);
    }
    window.scrollTo({top: dest, behavior: reduced.matches ? 'instant' : 'smooth'});
  }
  for (const event of ['wheel', 'touchstart', 'scrollend', 'resize']) {
    window.addEventListener(event, unlock, {passive:true});
  }
  document.querySelector('#prev').onclick = () => step(-1);
  document.querySelector('#next').onclick = () => step(1);
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.altKey || event.metaKey || event.ctrlKey || event.shiftKey) return;
    if (document.querySelector('dialog[open]') || event.target.closest('input,select,textarea,[contenteditable]')) return;
    if (['ArrowRight', 'PageDown', 'ArrowLeft', 'PageUp'].includes(event.key)) {
      event.preventDefault();
      step(event.key === 'ArrowRight' || event.key === 'PageDown' ? 1 : -1);
    }
  });
  function position() {
    const range = root.scrollHeight - innerHeight;
    progress.style.transform = 'scaleX(' + (range > 0 ? Math.max(0, Math.min(1, scrollY / range)) : 0) + ')';
  }
  window.addEventListener('scroll', position, {passive:true});
  window.addEventListener('resize', position);
  position();
})();
