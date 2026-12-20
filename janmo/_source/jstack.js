/* ExploreLens — three-row infinite marquee. Each row owns its own GSAP tween, so hovering/touching one row
   slows only that row to a stop and eases it back up on leave. Tracks are duplicated for a seamless loop. */
var jdMeta = /*S_META*/{},
  jdCards = [
    { id: `s01`, title: `Mother and Calf`, pos: `50% 58%`, alt: `Elephant calf sheltering beside its chained mother` },
    { id: `s02`, title: `Temple at Dusk`, pos: `50% 42%`, alt: `Pagoda-roofed temple under a sunset sky` },
    { id: `s03`, title: `The Troop`, pos: `60% 50%`, alt: `Macaque mother grooming her young` },
    { id: `s04`, title: `Night Pagoda`, pos: `50% 56%`, alt: `Illuminated pagoda temple and square at night` },
    { id: `s05`, title: `Twilight Pair`, pos: `50% 80%`, alt: `Two cockatiels perched on a branch in low light` },
    { id: `s06`, title: `The Lane`, pos: `58% 40%`, alt: `Temple spire rising above a crowded lane at golden hour` },
    { id: `s07`, title: `Green Iguana`, pos: `50% 55%`, alt: `Green iguana in profile against a dark background` },
    { id: `s08`, title: `Marigold`, pos: `45% 36%`, alt: `Orange marigolds in soft focus` },
    { id: `s09`, title: `Quiet Perch`, pos: `50% 72%`, alt: `White budgerigar on a bare branch` },
  ],
  jdSet = (id) => jdMeta[id].widths.map((w) => `./img/${id}-${w}.webp ${w}w`).join(`, `);



var jmRows = [
  [`s01`,`p02`,`s04`,`p05`,`s07`,`p09`,`s02`,`p12`],
  [`p01`,`s03`,`p06`,`s08`,`p10`,`s05`,`p13`,`p03`],
  [`s06`,`p04`,`s09`,`p07`,`p11`,`p14`,`p08`,`p15`],
],
  jmDir = [-1, 1, -1],
  jmSpeed = [46, 38, 54],
  jmAlt = { s01:`Elephant calf beside its mother`, s02:`Temple at dusk`, s03:`Macaque mother grooming her young`, s04:`Pagoda temple at night`, s05:`Two cockatiels on a branch`, s06:`Temple spire above a crowded lane`, s07:`Green iguana in profile`, s08:`Orange marigolds`, s09:`White budgerigar on a branch` },
  jmSrc = (id) => id[0] === `s` ? { set: jdSet(id) } : { set: `./img/${id}-480.webp 480w, ./img/${id}-800.webp 800w` };

function JStack() {
  const root = l.useRef(null);
  l.useEffect(() => {
    const el = root.current;
    if (!el || window.matchMedia(`(prefers-reduced-motion: reduce)`).matches) return;
    const st = [...el.querySelectorAll(`.mq3__row`)].map((row, i) => ({ row, track: row.querySelector(`.mq3__track`), dir: jmDir[i], speed: jmSpeed[i], tween: null, timer: 0 }));
    const build = (s) => {
      const prog = s.tween ? s.tween.progress() : 0, ts = s.tween ? s.tween.timeScale() : 1;
      if (s.tween) s.tween.kill();
      const half = s.track.scrollWidth / 2;
      if (!half) return;
      H.set(s.track, { x: s.dir < 0 ? 0 : -half });
      s.tween = H.to(s.track, { x: s.dir < 0 ? -half : 0, duration: half / s.speed, ease: `none`, repeat: -1 });
      s.tween.progress(prog);
      s.tween.timeScale(ts);
    };
    const ease = (s, v) => s.tween && H.to(s.tween, { timeScale: v, duration: v ? .8 : .55, ease: `power2.out`, overwrite: !0 });
    const off = [];
    st.forEach((s) => {
      build(s);
      const on = (t, f) => { s.row.addEventListener(t, f); off.push(() => s.row.removeEventListener(t, f)); };
      on(`pointerenter`, (e) => { if (e.pointerType !== `touch`) { clearTimeout(s.timer); ease(s, 0); } });
      on(`pointerleave`, (e) => { if (e.pointerType !== `touch`) ease(s, 1); });
      on(`pointerdown`, (e) => { if (e.pointerType === `touch`) { clearTimeout(s.timer); ease(s, 0); } });
      const rel = (e) => { if (e.pointerType === `touch`) { clearTimeout(s.timer); s.timer = setTimeout(() => ease(s, 1), 700); } };
      on(`pointerup`, rel); on(`pointercancel`, rel);
    });
    const ro = new ResizeObserver(() => st.forEach(build));
    ro.observe(el);
    const io = new IntersectionObserver(([en]) => st.forEach((s) => s.tween && (en.isIntersecting ? s.tween.resume() : s.tween.pause())), { rootMargin: `120px` });
    io.observe(el);
    return () => { ro.disconnect(); io.disconnect(); off.forEach((f) => f()); st.forEach((s) => { clearTimeout(s.timer); s.tween && s.tween.kill(); }); };
  }, []);

  const row = (ids, ri) => (0, Z.jsx)(`div`, { className: `mq3__row`, children:
    (0, Z.jsx)(`div`, { className: `mq3__track`, children: [0, 1].map((k) =>
      (0, Z.jsx)(`ul`, { className: `mq3__list`, "aria-hidden": k ? `true` : void 0, children: ids.map((id, i) =>
        (0, Z.jsx)(`li`, { className: `mq3__item v${(i + ri * 2) % 5}`, children:
          (0, Z.jsx)(`img`, { width: 480, height: 600, src: `./img/${id}-480.webp`, srcSet: jmSrc(id).set, sizes: `(max-width: 760px) 44vw, 22vw`, alt: k ? `` : (jmAlt[id] || `Photograph from the portfolio`), style: id === `s05` ? { filter: `brightness(1.45) contrast(.95)` } : void 0, loading: `lazy`, decoding: `async`, draggable: !1 }) }, id)) }, k)) }) }, ri);
  return (0, Z.jsxs)(`section`, { className: `mq3`, "aria-label": `Featured work`, ref: root, children: [
    (0, Z.jsx)(`h2`, { className: `sr-only`, children: `Featured work` }),
    (0, Z.jsx)(`p`, { className: `mq3__cap`, children: `Recent frames: portraits, performances and wildlife.` }),
    (0, Z.jsx)(`div`, { className: `mq3__tilt`, children: jmRows.map(row) }),
  ] });
}
