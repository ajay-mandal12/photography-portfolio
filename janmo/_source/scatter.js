/* ──────────────────────────────────────────────────────────────────────────
   JANMO — scattered prints ("Gallery"). Replaces the horizontal "Selected frames" strip.
   Prints lie on an ink table at different angles. Hover (or tap) lifts one,
   straightens it and dims every other print.
   Bundle globals: l React · Z jsx · H gsap · rc useGSAP · vl image · Hc lookup.
   ────────────────────────────────────────────────────────────────────────── */
var jsItems = [
  // id, desktop x / y / rotate / width, mobile x / y / rotate / width
  [`p02`, 14, 26, -7, 17, 27, 11, -6, 40],
  [`p10`, 35, 18, 4, 14, 73, 15, 5, 36],
  [`p06`, 56, 28, -3, 17, 30, 29, 4, 38],
  [`p03`, 79, 21, 6, 15, 71, 33, -5, 38],
  [`p12`, 89, 56, -5, 15, 26, 47, -3, 38],
  [`p14`, 68, 66, 5, 16, 72, 52, 6, 37],
  [`p08`, 42, 70, -6, 15, 29, 66, 5, 36],
  [`p13`, 17, 70, 4, 18, 70, 70, -4, 38],
  [`p01`, 53, 47, -2, 13, 31, 84, -6, 36],
  [`p04`, 30, 46, 8, 12, 74, 88, 4, 34],
];

function JScatter() {
  const root = l.useRef(null);

  rc(
    () => {
      const el = root.current,
        stage = el.querySelector(`.scatter__stage`),
        items = H.utils.toArray(`.sc`, el);
      let held = null;
      const focus = (n) => {
        if (held === n) return;
        held = n;
        items.forEach((it) => it.classList.toggle(`is-on`, it === n));
        stage.classList.toggle(`has-focus`, !!n);
      };
      const fine = window.matchMedia(`(hover: hover) and (pointer: fine)`).matches,
        off = [];
      items.forEach((it) => {
        const on = () => focus(it),
          out = () => focus(null);
        if (fine) {
          it.addEventListener(`pointerenter`, on);
          it.addEventListener(`pointerleave`, out);
        } else {
          it.addEventListener(`click`, (e) => { e.stopPropagation(); focus(held === it ? null : it); });
        }
        it.addEventListener(`focus`, (e) => e.currentTarget.matches(`:focus-visible`) && on());
        it.addEventListener(`blur`, out);
      });
      const away = (e) => { if (!e.target.closest(`.sc`)) focus(null); };
      document.addEventListener(`click`, away);
      off.push(() => document.removeEventListener(`click`, away));

      H.matchMedia().add(`(prefers-reduced-motion: no-preference)`, () => {
        H.from(items, {
          autoAlpha: 0, y: 70, duration: 0.85, stagger: 0.06, ease: `power3.out`,
          scrollTrigger: { trigger: stage, start: `top 78%`, once: true },
        });
        // slow drift: each print floats a few pixels at its own pace
        items.forEach((it, i) => H.to(it.querySelector(`.sc__in`), { y: (i % 2 ? 7 : -7), duration: 3 + (i % 4) * 0.6, ease: `sine.inOut`, repeat: -1, yoyo: true }));
      });
      return () => off.forEach((f) => f());
    },
    { scope: root },
  );

  return (0, Z.jsx)(`section`, {
    className: `scatter`,
    id: `gallery`,
    "aria-label": `Selected frames`,
    ref: root,
    children: [(0, Z.jsx)(`h2`, { className: `sr-only`, children: `Selected frames` }), (0, Z.jsxs)(`p`, { className: `scatter__cap`, children: [`Selected frames. `, (0, Z.jsx)(`span`, { className: `cap-hover`, children: `Hover a print to bring it forward.` }), (0, Z.jsx)(`span`, { className: `cap-tap`, children: `Tap a print to bring it forward.` })] }), (0, Z.jsx)(`div`, {
      className: `scatter__stage`,
      children: jsItems.map(([id, x, y, r, w, mx, my, mr, mw], i) => {
        const m = Hc(id);
        return (0, Z.jsx)(`figure`, {
          className: `sc`,
          tabIndex: 0,
          "aria-label": `${m.title}, ${m.label}`,
          style: { "--x": `${x}%`, "--y": `${y}%`, "--r": `${r}deg`, "--w": `${w}%`, "--mx": `${mx}%`, "--my": `${my}%`, "--mr": `${mr}deg`, "--mw": `${mw}%`, zIndex: i + 1 },
          children: (0, Z.jsxs)(`div`, {
            className: `sc__in`,
            children: [
              (0, Z.jsx)(`div`, { className: `sc__ph`, children: (0, Z.jsx)(vl, { id, alt: m.alt, sizes: `(max-width: 760px) 40vw, 24vw` }) }),
              (0, Z.jsx)(`figcaption`, { children: m.title }),
            ],
          }),
        }, id);
      }),
    })],
  });
}
