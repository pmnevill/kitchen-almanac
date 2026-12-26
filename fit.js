// Runs in each page before it is photographed. Real names and plans can be any length, and nothing scrolls on
// paper: this shrinks a line that is too long, and tidies away what matters least when a page is too full.
{
  const over = e => e.scrollWidth > e.clientWidth + 1;
  const tall = e => {                       // by where its parts lie: letters may hang a little below their line
    const parts = [...e.children].map(c => c.getBoundingClientRect());
    return parts.length > 0 && Math.max(...parts.map(r => r.bottom)) - Math.min(...parts.map(r => r.top)) > e.clientHeight + 1;
  };
  const size = e => parseFloat(getComputedStyle(e).fontSize);

  // Too long for its line: smaller type, down to data-fit's share of its size. Then a second line if data-wrap
  // allows one, or else the end is cut at a word.
  function fit(e) {
    if (!over(e)) return;
    const inner = [e, ...e.querySelectorAll('*')].map(x => [x, size(x)]), least = +e.dataset.fit;
    for (let share = .98; share >= least - .001 && over(e); share -= .02) for (const [x, px] of inner) x.style.fontSize = px * share + 'px';
    if (!over(e)) return;
    if ('wrap' in e.dataset) { e.style.whiteSpace = 'normal'; return; }
    const longest = [...e.childNodes].filter(n => n.nodeType === 3).sort((a, b) => b.data.length - a.data.length)[0];
    while (longest && over(e) && longest.data.includes(' ')) longest.data = longest.data.replace(/[\s,·]*\s\S*$/, '').replace(/…?$/, '…');
    if (over(e)) { e.style.overflow = 'hidden'; e.style.textOverflow = 'ellipsis'; }
  }

  document.fonts.ready.then(async () => {
    await Promise.all([...document.images].map(i => i.decode().catch(() => {})));
    document.querySelectorAll('[data-fit]').forEach(fit);

    // Too full: the plans of the furthest days go first, then the second saint, then everything is set smaller.
    // Today's plans are never dropped.
    for (const box of document.querySelectorAll('.home .events, .panel')) {
      const plans = box.matches('.events') ? box : null;
      if (plans && tall(box)) document.querySelector('.saints p[data-fit] + p')?.remove();
      const spares = [...box.querySelectorAll('[data-spare]')];
      if (plans && tall(box) && spares.length > 2) {
        const more = document.createElement('li');          // say so when a day's plans are left off
        more.innerHTML = '<span class="caps"></span><span class="more" style="margin: 0">and more later in the week</span>';
        spares.at(-1).replaceWith(more); spares.pop();
      }
      while (tall(box) && spares.length > (plans ? 2 : 0)) spares.pop().remove();
      for (let share = .97; share > .5 && tall(box); share -= .03) for (const part of box.children) part.style.zoom = share;
    }
    document.body.dataset.ready = [...document.querySelectorAll('.panel, .panel .events, [data-fit], .events .today')]
      .filter(e => e.matches('[data-fit]') ? over(e) && getComputedStyle(e).overflow !== 'hidden' : tall(e)).map(e => e.className || e.textContent).join('; ');
  });
}
