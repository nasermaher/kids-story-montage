// صفحة سوروبان بأسلوب كتب التلوين: حدود سوداء، حدّ ملوّن بالشمع، وخلفية ملوّنة بالشمع.
// التشغيل: node book/soroban/crayon.js [رقم الطبعة] [العدد 0-9]
const path = require('path');
const { chromium } = require('playwright');

const edition = +(process.argv[2] || 1), n = +(process.argv[3] || 7);
let seed = edition * 101 + n;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const j = (a) => (rnd() - 0.5) * a;
let uid = 0;

function crayon(d, color, opacity = 0.55) { // تظليل مائل داخل أي شكل
  const id = 'c' + uid++;
  let s = `<clipPath id="${id}"><path d="${d}"/></clipPath><g clip-path="url(#${id})"><g filter="url(#wax)" stroke="${color}" stroke-linecap="round" opacity="${opacity}">`;
  for (let i = -1500; i < 2970; i += 15)
    s += `<path d="M${i + j(30)} ${2130 + j(60)} L${i + 1300 + j(30)} ${-30 + j(60)}" stroke-width="${12 + rnd() * 12}"/>`;
  return s + '</g></g>';
}

function shape(d, guide) { // أبيض + حدّ شمع ملوّن من الداخل + خط أسود
  const id = 'g' + uid++;
  return `<clipPath id="${id}"><path d="${d}"/></clipPath><path d="${d}" fill="#fff"/>` +
    (guide ? `<g clip-path="url(#${id})"><path d="${d}" fill="none" stroke="${guide}" stroke-width="44" filter="url(#wax)"/></g>` : '') +
    `<path d="${d}" fill="none" stroke="#1d1d1d" stroke-width="9" stroke-linejoin="round"/>`;
}

const oval = (x, y, rx, ry) => `M${x - rx} ${y}a${rx} ${ry} 0 1 0 ${2 * rx} 0a${rx} ${ry} 0 1 0 ${-2 * rx} 0Z`;
const rect = (x, y, w, h, r) => `M${x + r} ${y}h${w - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}v${h - 2 * r}a${r} ${r} 0 0 1 ${-r} ${r}h${2 * r - w}a${r} ${r} 0 0 1 ${-r} ${-r}v${2 * r - h}a${r} ${r} 0 0 1 ${r} ${-r}Z`;
const eye = (x, y) => `<circle cx="${x}" cy="${y}" r="24" fill="#fff" stroke="#1d1d1d" stroke-width="7"/><circle cx="${x + 5}" cy="${y + 4}" r="12" fill="#1d1d1d"/>`;
const smile = (x, y) => `<path d="M${x - 34} ${y}q34 34 68 0" fill="none" stroke="#1d1d1d" stroke-width="8" stroke-linecap="round"/>`;

// لكل طبعة: شكل العدّ والخلفية
const THEMES = [
  { sky: '#5db8ea', ground: '#e8b23c', deco: '#3f9b46', item: () =>
    shape('M-90 0C-55-95 70-95 115 0C70 95-55 95-90 0L-165-70Q-135 0-165 70Z', '#f07c1f') + eye(55, -20) + smile(45, 25) },
  { sky: '#8fd0f5', ground: '#62ad45', deco: '#e2559a', item: () =>
    shape([...Array(10)].map((_, i) => { const r = i % 2 ? 72 : 145, a = -Math.PI / 2 + i * Math.PI / 5; return (i ? 'L' : 'M') + r * Math.cos(a) + ' ' + r * Math.sin(a); }).join('') + 'Z', '#f2b705') + eye(-32, -5) + eye(32, -5) + smile(0, 35) },
  { sky: '#a9c9f2', ground: '#b9854f', deco: '#8a54b8', item: () =>
    shape(oval(0, -30, 100, 125), '#e2453c') + shape('M-22 112L0 92L22 112Z', '#e2453c') + '<path d="M0 112q-35 40 0 75" fill="none" stroke="#1d1d1d" stroke-width="7"/>' + eye(-32, -50) + eye(32, -50) + smile(0, 0) },
];
const t = THEMES[(edition - 1) % THEMES.length];

let s = crayon('M0 0H2790V1500H0Z', t.sky, 0.4) + crayon('M0 1500Q700 1430 1400 1500T2790 1490V2100H0Z', t.ground, 0.6);
for (const [x, y] of [[120, 1520], [330, 1560], [2420, 1500], [2560, 1560]]) {
  const bush = oval(x, y, 190 + j(60), 120 + j(40));
  s += `<path d="${bush}" fill="#fff"/>` + crayon(bush, t.deco, 0.85) + `<path d="${bush}" fill="none" stroke="${t.deco}" stroke-width="10" filter="url(#wax)"/>`;
}

// السوروبان: العمود الأيمن آحاد، والخرزة تُحسب حين تلمس الجسر
s += shape(rect(1600, 420, 960, 1230, 90), '#9a5b2c') + shape(rect(1670, 640, 820, 940, 30), null);
const bead = (x, y, guide) => shape(`M${x - 110} ${y}Q${x - 60} ${y - 52} ${x} ${y - 52}T${x + 110} ${y}Q${x + 60} ${y + 52} ${x} ${y + 52}T${x - 110} ${y}Z`, guide);
[1800, 2080, 2360].forEach((x, r) => {
  const v = r === 2 ? n : 0, up = v >= 5;
  s += `<path d="M${x} 640V1580" stroke="#1d1d1d" stroke-width="9"/>`;
  s += bead(x, up ? 848 : 694, up ? '#f2b705' : null);
  for (let i = 0; i < 4; i++) s += bead(x, i < v % 5 ? 1006 + i * 106 : 1526 - (3 - i) * 106, i < v % 5 ? '#f2b705' : null);
});
s += shape(rect(1670, 900, 820, 52, 8), '#9a5b2c') + eye(2000, 505) + eye(2160, 505) + smile(2080, 560);

// n أشكال للعدّ على اليسار
const rows = { 0: [], 1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [3, 2], 6: [3, 3], 7: [4, 3], 8: [4, 4], 9: [3, 3, 3] }[n];
rows.forEach((k, r) => {
  const step = Math.min(380, 1400 / k);
  for (let i = 0; i < k; i++)
    s += `<g transform="translate(${800 + (i - (k - 1) / 2) * step + j(20)} ${1050 + (r - (rows.length - 1) / 2) * 370 + j(40)}) rotate(${j(16)}) scale(${k > 3 ? 0.95 : 1.15})">${t.item()}</g>`;
});

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1485, height: 1050 } });
  await page.setContent(`<body style="margin:0"><svg width="1485" height="1050" viewBox="0 0 2970 2100" style="display:block;background:#fff">
<filter id="wax" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves="3" result="n"/>
<feColorMatrix in="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -6 3.9" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in"/></filter>${s}</svg>`);
  const out = path.join(__dirname, 'out', `crayon-${edition}-${n}.png`);
  await page.screenshot({ path: out });
  await browser.close();
  console.log(out);
})();
