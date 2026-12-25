// Runs in every slide once its fonts are in. Sizes code and terminal text so the
// longest line fills its window, shrinks pictures that are too tall for the
// slide, grows a browser window into spare room, and reports what could not be
// made to fit and a slide that is left mostly empty.
// Wrapped in a function so nothing leaks between slides.
(function () {
  const MAX_GROW = 1.45;      // code and terminal text grows up to this much to fill its window
  const MAX_PAGE_GROW = 1.7;  // the page inside a browser window grows up to this much into spare room
  const EMPTY_LIMIT = 360;    // px left empty above the footer; the emptiest slide of Part 01 leaves 347
  const MIN_TEXT = 21;        // px; below this, window text cannot be read on a phone
  const MIN_SCALE = 0.72;     // pictures never shrink below this to make room
  const WARN_SCALE = 0.86;
  const root = document.documentElement;
  document.fonts.ready.then(function () {
    const problems = [];
    const slide = document.querySelector('.slide');
    const foot = document.querySelector('.foot');
    const floor = foot.getBoundingClientRect().top - 30;
    const parts = [...slide.children].filter(function (el) { return el !== foot; });
    const bottom = function () { return Math.max.apply(null, parts.map(function (el) { return el.getBoundingClientRect().bottom; })); };

    const windows = [...document.querySelectorAll('.window')].map(function (win) {
      const pre = win.querySelector('pre');
      const size = parseFloat(getComputedStyle(win).fontSize);
      if (win.classList.contains('browser')) return { win: win, browser: true, size: size };
      if (!pre) return { win: win };
      pre.style.width = 'max-content';
      const natural = pre.offsetWidth;
      pre.style.width = '';
      return { win: win, pre: pre, size: size * Math.min(MAX_GROW, pre.clientWidth / natural) };
    });
    let scale = 1;
    while (true) {
      windows.forEach(function (w) {
        if (w.size) w.win.style.fontSize = (w.size * scale) + 'px'; else w.win.style.zoom = scale;
      });
      if (bottom() <= floor || !windows.length || scale <= MIN_SCALE) break;
      scale -= 0.02;
    }
    // Room to spare: the page inside a browser window grows to use it, so a slide is
    // not left half empty. The address bar keeps its size.
    const pages = scale === 1 ? [...document.querySelectorAll('.window.browser .page')] : [];
    let grow = 1;
    const setGrow = function () { pages.forEach(function (page) { page.style.fontSize = grow + 'em'; }); };
    while (pages.length && grow < MAX_PAGE_GROW && bottom() < floor - 70) {
      grow += 0.03;
      setGrow();
      if (bottom() > floor) { grow -= 0.03; setGrow(); break; }
    }
    const empty = floor - bottom();
    if (empty > EMPTY_LIMIT) problems.push('the slide is left ' + Math.round(empty) + ' px empty above the footer; add a picture, a caption or a line');
    if (scale < WARN_SCALE) problems.push('the pictures had to shrink to ' + Math.round(scale * 100) + '% to fit; shorten one or split the slide');
    windows.forEach(function (w) {
      if (w.pre && w.size * scale < MIN_TEXT) problems.push('window text is ' + Math.round(w.size * scale) + ' px; shorten the longest line');
    });
    if (bottom() > floor) problems.push('the slide runs into the footer');
    document.querySelectorAll('.slide > *, .points li, .bar > *').forEach(function (el) {
      const r = el.getBoundingClientRect();
      if (r.width && (r.left < 40 || r.right > 1160)) problems.push((el.className || el.tagName) + ' leaves the slide sideways');
    });
    root.dataset.problems = problems.join('; ');
    root.dataset.ready = '1';
  });
})();
