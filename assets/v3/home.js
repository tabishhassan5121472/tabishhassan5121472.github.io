// tabishapps.com home page: smooth scroll, section states for the 3D stage, reveals, counters.
(function () {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  document.getElementById('year').textContent = new Date().getFullYear();

  // mobile menu
  const btn = $('.menu-btn'), menu = $('.mobile-menu');
  btn.addEventListener('click', () => { const o = document.body.classList.toggle('menu-open'); btn.setAttribute('aria-expanded', o); });
  $$('a', menu).forEach(a => a.addEventListener('click', () => { document.body.classList.remove('menu-open'); btn.setAttribute('aria-expanded', false); }));

  // stage states: the module may load before or after this script
  let wanted = 'hero';
  const apply = () => window.__stage && window.__stage.setState(wanted);
  window.addEventListener('stage-ready', apply);
  function go(state) {
    if (state === wanted) return; wanted = state; apply();
    document.body.dataset.state = state;
    $$('.pager span').forEach(s => s.classList.toggle('on', s.dataset.for === state));
    const step = { one: 1, two: 2, three: 3, four: 4 }[state] || 0;
    $$('.digits span').forEach((d, i) => { d.classList.toggle('on', i < step); d.classList.toggle('now', i === step - 1); });
    cycleCard(state === 'work');
  }
  document.body.dataset.state = 'hero';

  // the card the hand holds in "Work" cycles through the numbers
  let cardTimer = null, cardI = 0;
  function cycleCard(on) {
    clearInterval(cardTimer); if (!on) return;
    const cards = window.HOME_CARDS || [];
    const show = () => { const c = cards[cardI++ % cards.length]; window.__stage && window.__stage.drawCard(c[0], c[1]); };
    show(); if (!reduce) cardTimer = setInterval(show, 2600);
  }

  function init() {
    if (!window.gsap || !window.ScrollTrigger) { // scripts blocked: still pick states on scroll
      const io = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && go(e.target.dataset.state)), { rootMargin: '-45% 0px -45% 0px' });
      $$('[data-state]').forEach(el => io.observe(el)); return;
    }
    gsap.registerPlugin(ScrollTrigger);
    if (!reduce && window.Lenis) {
      const lenis = new Lenis({ lerp: 0.1, smoothWheel: true });
      lenis.on('scroll', ScrollTrigger.update);
      gsap.ticker.add(t => lenis.raf(t * 1000)); gsap.ticker.lagSmoothing(0);
      $$('a[href^="#"]').forEach(a => a.addEventListener('click', e => { const t = a.getAttribute('href'); if (t.length > 1 && $(t)) { e.preventDefault(); lenis.scrollTo($(t), { offset: -20 }); } }));
    }
    $$('[data-state]').forEach(el => ScrollTrigger.create({
      trigger: el, start: 'top 55%', end: 'bottom 55%',
      onToggle: self => self.isActive && go(el.dataset.state),
    }));
    if (reduce) return;
    // reveals
    gsap.from('.hero .reveal', { y: 40, opacity: 0, duration: 1.1, ease: 'expo.out', stagger: 0.09, delay: 0.15 });
    gsap.from('.ledger > div', { y: 24, opacity: 0, duration: 1, ease: 'expo.out', stagger: 0.08, delay: 0.6 });
    $$('.svc, .step').forEach(p => gsap.from(p.children, { y: 36, opacity: 0, duration: 0.9, ease: 'expo.out', stagger: 0.06, scrollTrigger: { trigger: p, start: 'top 70%', toggleActions: 'play none none reverse' } }));
    $$('.work h2, .work .lead, .process-head, .ways h2, .block h2, .block .lead, .contact h2, .contact .lead').forEach(el => gsap.from(el, { y: 40, opacity: 0, duration: 1, ease: 'expo.out', scrollTrigger: { trigger: el, start: 'top 85%' } }));
    $$('.rows .row, .way, .sys, .tpl, .app, .prod').forEach(el => gsap.from(el, { y: 30, opacity: 0, duration: 0.8, ease: 'expo.out', scrollTrigger: { trigger: el, start: 'top 92%' } }));
    gsap.from('.word', { yPercent: 40, opacity: 0, duration: 1.4, ease: 'expo.out', scrollTrigger: { trigger: '.word', start: 'top 95%' } });
    // counters
    $$('[data-count]').forEach(el => { const n = +el.dataset.count, o = { v: 0 }; gsap.to(o, { v: n, duration: 1.6, ease: 'power2.out', delay: 0.7, onUpdate: () => el.textContent = Math.round(o.v) }); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
