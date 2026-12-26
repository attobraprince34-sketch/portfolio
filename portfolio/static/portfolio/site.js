(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

  /* works with or without motion */
  const copy = $('.copy');
  copy.addEventListener('click', async () => {
    const label = copy.textContent;
    try { await navigator.clipboard.writeText(copy.dataset.copy); copy.textContent = 'Adresse copiée'; }
    catch { copy.textContent = 'Copie impossible'; }
    setTimeout(() => { copy.textContent = label; }, 2000);
  });
  const clock = $('.clock'), time = $('time', clock);
  const tick = () => { time.textContent = new Date().toLocaleTimeString('fr-FR', { timeZone: 'Africa/Abidjan', hour: '2-digit', minute: '2-digit' }); };
  tick(); clock.hidden = false; setInterval(tick, 10000);
  $$('[data-letters]').forEach(el => { el.innerHTML = [...el.textContent.trim()].map(c => `<i>${c}</i>`).join(''); });

  const root = document.documentElement;
  if (!root.classList.contains('motion')) return;
  gsap.registerPlugin(ScrollTrigger);

  /* smooth scrolling */
  const lenis = new Lenis({ lerp: .11 });
  lenis.on('scroll', ScrollTrigger.update);
  gsap.ticker.add(t => lenis.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
  $$('a[href^="#"]').forEach(a => a.addEventListener('click', e => {
    const target = $(a.getAttribute('href')); if (!target) return;
    e.preventDefault(); history.pushState(null, '', a.hash);
    lenis.scrollTo(target, { duration: 1.4 });
    target.setAttribute('tabindex', '-1'); target.focus({ preventScroll: true });
  }));

  /* portrait */
  const img = $('.portrait'), opening = $('.opening');
  if (img) createPortrait($('.stage canvas'), img).then(state => {
    root.classList.add('gl');
    gsap.to(state, { intro: 1, duration: 2.8, ease: 'power2.out' });
    gsap.to(state, { morph: 1, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom -10%', scrub: .6 } });
    ScrollTrigger.create({ trigger: opening, start: 'top bottom', end: 'bottom top', onToggle: s => { state.visible = s.isActive; } });
  }).catch(err => { console.warn(err); root.classList.add('no-gl'); });

  /* kinetic letters: they widen near the cursor, and the line keeps its width */
  $$('.kinetic').forEach(line => {
    const letters = $$('i', line).map(el => ({ el, w: 75, x: 0 }));
    let mouse = null, on = false;
    const measure = () => letters.forEach(l => { const r = l.el.getBoundingClientRect(); l.x = r.left + r.width / 2; });
    addEventListener('pointermove', e => {
      const r = line.getBoundingClientRect();
      const dy = Math.max(r.top - e.clientY, 0, e.clientY - r.bottom);
      mouse = e.pointerType !== 'touch' && dy < 160 ? { x: e.clientX, k: 1 - dy / 160 } : null;
    });
    new IntersectionObserver(([e]) => { on = e.isIntersecting; }).observe(line);
    let odd = false;
    gsap.ticker.add(t => {
      // Changing letter widths costs a layout: the slow idle wave runs at half rate.
      odd = !odd;
      if (!on || (odd && !mouse)) return;
      measure();
      letters.forEach((l, i) => {
        const idle = 100 + 9 * Math.sin(t * 1.2 - i * .55);
        const d = mouse ? (l.x - mouse.x) / (innerWidth * .11) : 0;
        const goal = mouse ? idle + (81 + 44 * Math.exp(-d * d) - idle) * mouse.k : idle;
        l.w += (goal - l.w) * .1;
        l.el.style.setProperty('--w', l.w.toFixed(1));
        l.el.style.setProperty('--g', (600 + (l.w - 75) * 6).toFixed(0));
      });
    });
    gsap.from(letters.map(l => l.el), {
      yPercent: 120, opacity: 0, duration: 1.3, ease: 'expo.out', stagger: .035, delay: line.matches('.name') ? .35 : 0,
      scrollTrigger: { trigger: line, start: 'top 95%' },
    });
  });
  gsap.from('.hero-side > *', { y: 24, opacity: 0, duration: 1.1, ease: 'expo.out', stagger: .1, delay: .9 });
  gsap.to('.hero-side', { opacity: 0, y: -60, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: '55% top', scrub: true } });

  /* statement: words light up with the scroll */
  const words = $('[data-words]');
  words.innerHTML = words.textContent.trim().split(/\s+/).map(w => `<span>${w.replace(/[&<>]/g, c => `&#${c.charCodeAt(0)};`)}</span>`).join(' ');
  gsap.fromTo(words.children, { opacity: .14 }, { opacity: 1, stagger: .1, ease: 'none', scrollTrigger: { trigger: words, start: 'top 78%', end: 'bottom 48%', scrub: .4 } });

  /* from screen to server: the stack opens, then a request goes down one layer at a time */
  const layers = $('.layers');
  if (layers) {
    const slabs = $$('.slab', layers), texts = $$('.layers li', document), ball = $('.ball', layers), n = slabs.length;
    const s = { open: 0, at: 0 };
    let shown = -1;
    const place = () => {
      const size = slabs[0].offsetWidth, gap = size * (.07 + .23 * s.open);
      const active = Math.min(Math.round(s.at), n - 1);
      const level = i => ((n - 1) / 2 - i) * gap;
      slabs.forEach((el, i) => {
        const near = Math.max(0, 1 - Math.abs(i - s.at));
        // Layers above the current one slide aside so that its face can be read.
        const away = Math.min(Math.max(s.at - i, 0), 1) * s.open;
        el.style.transform = `translate3d(${(away * size * .95).toFixed(1)}px,${(-away * size * .95).toFixed(1)}px,${(level(i) + away * size * .25).toFixed(1)}px)`;
        el.style.opacity = (1 - away * .88).toFixed(3);
        el.style.setProperty('--on', `${(30 + 70 * near).toFixed(0)}%`);
      });
      ball.style.transform = `translateZ(${(level(s.at) + size * .16).toFixed(1)}px)`;
      if (active !== shown) {
        const down = active > shown; shown = active;
        texts.forEach((t, i) => gsap.to(t, i === active
          ? { opacity: 1, y: 0, duration: .6, ease: 'expo.out', overwrite: true, startAt: { y: down ? 50 : -50 } }
          : { opacity: 0, duration: .2, overwrite: true }));
      }
    };
    gsap.timeline({ onUpdate: place, scrollTrigger: { trigger: layers, start: 'top 60%', end: 'bottom bottom', scrub: .5, onRefresh: place } })
      .to(s, { open: 1, duration: .8, ease: 'power2.out' })
      .to(s, { at: n - 1, duration: n - 1, ease: t => { const k = t * (n - 1), f = Math.floor(k), r = k - f; return (f + r * r * r * (r * (r * 6 - 15) + 10)) / (n - 1); } }, '>-.1')
      .to({}, { duration: .5 });
    place();
  }

  /* step diagrams run only while on screen */
  const run = new IntersectionObserver(es => es.forEach(e => e.target.classList.toggle('run', e.isIntersecting)));
  $$('.flow').forEach(el => run.observe(el));

  /* project panels */
  const panels = $$('.panel'), stacked = matchMedia('(min-width:60rem) and (min-height:42rem)').matches;
  panels.forEach((panel, i) => {
    const visual = $('.panel-visual > *', panel), phone = $('.phone', panel);
    if (phone) gsap.fromTo(phone, { y: 260, rotate: 14 }, { y: 0, rotate: -4, ease: 'power2.out', scrollTrigger: { trigger: panel, start: 'top 60%', end: 'top -5%', scrub: .7 } });
    if (visual) gsap.fromTo(visual, { rotateX: 32, rotateY: -14, y: 140, scale: .86 }, {
      rotateX: 0, rotateY: 0, y: 0, scale: 1, ease: 'power2.out',
      scrollTrigger: { trigger: panel, start: 'top 90%', end: 'top 5%', scrub: .5 },
    });
    gsap.fromTo($('h2', panel), { fontStretch: '75%' }, { fontStretch: '118%', ease: 'none', scrollTrigger: { trigger: panel, start: 'top 80%', end: 'top 10%', scrub: .4 } });
    if (stacked && panels[i + 1]) gsap.to($('.panel-in', panel), {
      scale: .9, opacity: .25, ease: 'none',
      scrollTrigger: { trigger: panels[i + 1], start: 'top bottom', end: 'top top', scrub: true },
    });
  });

  /* section titles stretch open */
  $$('[data-stretch]').forEach(el => gsap.fromTo(el, { fontStretch: '75%' }, { fontStretch: '125%', ease: 'none', scrollTrigger: { trigger: el, start: 'top bottom', end: 'top 35%', scrub: .4 } }));

  /* other projects: colour enters from the side the cursor came from, preview follows it */
  const preview = $('.preview');
  if (preview && matchMedia('(hover:hover)').matches) {
    const pic = $('img', preview);
    const x = gsap.quickTo(preview, 'x', { duration: .5, ease: 'power3' }), y = gsap.quickTo(preview, 'y', { duration: .5, ease: 'power3' });
    const tilt = gsap.quickTo(preview, 'rotation', { duration: .6, ease: 'power3' });
    // [value, value] starts the tween on the spot instead of flying in from the corner
    const at = e => [Math.min(e.clientX + 28, innerWidth - 390), e.clientY - 250].map(v => [v, v]);
    $$('.row').forEach(row => {
      const side = e => { const r = row.getBoundingClientRect(); row.style.setProperty('--from', e.clientY < r.top + r.height / 2 ? '0%' : '100%'); };
      row.addEventListener('pointerenter', e => {
        side(e);
        if (!row.dataset.preview) return;
        pic.src = row.dataset.preview;
        x(...at(e)[0]); y(...at(e)[1]);
        gsap.fromTo(preview, { scale: .6, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: .5, ease: 'expo.out', overwrite: 'auto' });
      });
      row.addEventListener('pointerleave', e => { side(e); gsap.to(preview, { scale: .7, autoAlpha: 0, duration: .25, overwrite: 'auto' }); });
      row.addEventListener('pointermove', e => {
        x(at(e)[0][0]); y(at(e)[1][0]); tilt(gsap.utils.clamp(-9, 9, e.movementX * .8));
      });
    });
  }

  /* path */
  $$('.steps > li').forEach(li => {
    gsap.fromTo(li, { '--line': 0 }, { '--line': 1, ease: 'none', scrollTrigger: { trigger: li, start: 'top 70%', end: 'bottom 60%', scrub: .3 } });
    gsap.from(li.children, { x: 60, opacity: 0, duration: 1, ease: 'expo.out', stagger: .08, scrollTrigger: { trigger: li, start: 'top 85%' } });
  });

  gsap.from('.cv', { y: 90, rotate: 2.5, scale: .94, ease: 'power2.out', scrollTrigger: { trigger: '.cv', start: 'top 100%', end: 'top 60%', scrub: .5 } });

  /* skills: every pill is a rigid body */
  const pit = $('.pit'), pills = $$('.pill', pit);
  const { Engine, Bodies, Body, Composite, Constraint } = Matter;
  let world = null;
  function build() {
    const W = pit.clientWidth, H = pit.clientHeight, T = 400;
    const engine = Engine.create({ gravity: { y: 1.1 } });
    const wall = (x, y, w, h) => Bodies.rectangle(x, y, w, h, { isStatic: true, friction: .6 });
    Composite.add(engine.world, [wall(W / 2, H + T / 2, W + 2 * T, T), wall(-T / 2, 0, T, H * 8), wall(W + T / 2, 0, T, H * 8)]);
    const items = pills.map((el, i) => {
      const w = el.offsetWidth, h = el.offsetHeight;
      const x = w / 2 + 10 + Math.random() * Math.max(W - w - 20, 0);
      const body = Bodies.rectangle(x, -h - i * 70, w, h, {
        chamfer: { radius: h / 2 - .5 }, restitution: .35, friction: .35, frictionAir: .012, angle: (Math.random() - .5) * .9,
      });
      el.style.visibility = 'visible';
      return { el, body, w, h };
    });
    Composite.add(engine.world, items.map(i => i.body));
    return { engine, items, W, H, grab: null };
  }
  let active = false;
  const observer = new IntersectionObserver(([e]) => { active = e.isIntersecting; if (active && !world) world = build(); }, { threshold: .15 });
  document.fonts.ready.then(() => observer.observe(pit));
  gsap.ticker.add(() => {
    if (!active || !world) return;
    Engine.update(world.engine, 1000 / 60);
    for (const { el, body, w, h } of world.items) {
      if (body.position.y > world.H + 200 || Math.abs(body.position.x - world.W / 2) > world.W) {
        Body.setPosition(body, { x: world.W / 2, y: -100 }); Body.setVelocity(body, { x: 0, y: 0 });
      }
      el.style.transform = `translate(${(body.position.x - w / 2).toFixed(1)}px,${(body.position.y - h / 2).toFixed(1)}px) rotate(${body.angle.toFixed(3)}rad)`;
    }
  });
  const local = e => { const r = pit.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const release = () => {
    if (!world?.grab) return;
    Composite.remove(world.engine.world, world.grab.link); world.grab.el.classList.remove('held'); world.grab = null;
  };
  pit.addEventListener('pointerdown', e => {
    const item = world?.items.find(i => i.el === e.target); if (!item) return;
    release();
    const p = local(e), c = item.body.position;
    const link = Constraint.create({ pointA: p, bodyB: item.body, pointB: { x: p.x - c.x, y: p.y - c.y }, length: 0, stiffness: .12, damping: .1 });
    Composite.add(world.engine.world, link); item.el.classList.add('held');
    world.grab = { link, el: item.el };
  });
  addEventListener('pointermove', e => { if (world?.grab) world.grab.link.pointA = local(e); });
  addEventListener('pointerup', release); addEventListener('pointercancel', release);
  $$('.filters button').forEach(b => b.addEventListener('click', () => {
    const on = b.getAttribute('aria-pressed') !== 'true';
    $$('.filters button').forEach(o => o.setAttribute('aria-pressed', String(on && o === b)));
    pills.forEach(p => p.classList.toggle('off', on && p.dataset.cat !== b.dataset.filter));
    if (on) world?.items.forEach(({ el, body }) => { if (!el.classList.contains('off')) Body.setVelocity(body, { x: (Math.random() - .5) * 8, y: -13 - Math.random() * 6 }); });
  }));
  let width = innerWidth;
  addEventListener('resize', () => {
    if (innerWidth === width) return; // mobile address bars only change the height
    width = innerWidth; release();
    if (world) { Engine.clear(world.engine); world = build(); }
  });

  addEventListener('load', () => ScrollTrigger.refresh());
})();
