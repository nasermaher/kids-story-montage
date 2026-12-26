// يولّد صفحات كتاب الأنشطة (A4 بالعرض، التجليد على اليمين) إلى PDF و PNG.
// التشغيل: node book/build.js   (يتطلب playwright)
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const OUT = path.join(__dirname, 'out');
const font = fs.readFileSync(path.join(__dirname, '../video/public/cairo-700.woff2')).toString('base64');

let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const j = (a) => (rnd() - 0.5) * a;
let uid = 0;

// تلوين يشبه الشمع: خطوط متجهية مائلة داخل مستطيل
function crayon(x, y, w, h, color, opacity = 0.45) {
  const id = 'c' + uid++;
  let s = `<clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath><g clip-path="url(#${id})" stroke="${color}" stroke-linecap="round" opacity="${opacity}">`;
  for (let i = x - h; i < x + w; i += 17)
    for (let k = 0; k < 2; k++)
      s += `<path d="M${i + j(22)} ${y + h + j(30)} L${i + h * 0.6 + j(22)} ${y + j(30)}" stroke-width="${5 + rnd() * 8}"/>`;
  return s + '</g>';
}

// سورو: إحداثيات محلية 1850×1150، والعمود الأيمن يمثّل العدد
function soroo(mode, n = 3) {
  const color = mode === 'color';
  // خط أسود خارجي + حد ملوّن داخلي يدل الطفل على اللون
  const shape = (tag, attrs, fill, guide) => {
    if (color) return `<${tag} ${attrs} fill="${fill}" stroke="#222" stroke-width="9"/>`;
    const id = 'g' + uid++;
    return `<clipPath id="${id}"><${tag} ${attrs}/></clipPath><${tag} ${attrs} fill="#fff"/>` +
      (guide ? `<${tag} ${attrs} fill="none" stroke="${guide}" stroke-width="40" clip-path="url(#${id})"/>` : '') +
      `<${tag} ${attrs} fill="none" stroke="#222" stroke-width="9"/>`;
  };
  const brown = '#9a5b2c', yellow = '#f4c20d';
  let s = shape('rect', 'x="0" y="0" width="1850" height="1150" rx="110"', '#c98a4b', brown);
  s += shape('rect', 'x="80" y="280" width="1690" height="800" rx="30"', '#fdf1d8', null);
  const up = Math.floor(n / 5), low = n % 5;
  for (let r = 0; r < 5; r++) {
    const x = 250 + r * 337.5, v = r === 4;
    s += `<line x1="${x}" y1="280" x2="${x}" y2="1080" stroke="#222" stroke-width="8"/>`;
    const bead = (y, on) => shape('path',
      `d="M${x - 125} ${y} Q${x - 70} ${y - 52} ${x} ${y - 52} Q${x + 70} ${y - 52} ${x + 125} ${y} Q${x + 70} ${y + 52} ${x} ${y + 52} Q${x - 70} ${y + 52} ${x - 125} ${y}Z"`,
      on ? '#ffc928' : '#fffaf0', on ? yellow : null);
    s += bead(v && up ? 428 : 334, v && up);
    for (let i = 0; i < 4; i++) {
      const on = v && i < low;
      s += bead(on ? 588 + i * 106 : 1026 - (3 - i) * 106, on);
    }
  }
  s += shape('rect', 'x="80" y="482" width="1690" height="52"', '#8a5a33', brown);
  for (const cx of [760, 1090])
    s += `<circle cx="${cx}" cy="120" r="62" fill="#fff" stroke="#222" stroke-width="9"/><circle cx="${cx + 10}" cy="128" r="30" fill="#222"/><circle cx="${cx + 20}" cy="116" r="9" fill="#fff"/>`;
  s += `<path d="M845 195 Q925 265 1005 195" fill="none" stroke="#222" stroke-width="12" stroke-linecap="round"/>`;
  for (const cx of [620, 1230]) s += shape('ellipse', `cx="${cx}" cy="190" rx="65" ry="40"`, '#f59a9a', '#e05a6a');
  return s;
}

// المشهد الملوّن (1600×1200) المستخدم في صفحتي التركيب
function scene() {
  seed = 99;
  let s = `<rect width="1600" height="1200" fill="#cfeaf8"/>` + crayon(0, 0, 1600, 850, '#62b4e6', 0.5);
  s += `<circle cx="230" cy="190" r="115" fill="#ffd43b" stroke="#e8890c" stroke-width="10"/>`;
  s += `<rect y="850" width="1600" height="350" fill="#c98f5a"/>` + crayon(0, 850, 1600, 350, '#8a4f22', 0.55);
  return s + `<g transform="translate(245 370) scale(0.6)">${soroo('color')}</g>`;
}

const text = (x, y, size, str, extra = '') =>
  `<text x="${x}" y="${y}" font-size="${size}" text-anchor="start" direction="rtl" ${extra}>${str}</text>`;

const header = (title, lines) =>
  `<rect x="2370" y="55" width="400" height="160" rx="50" fill="#e8590c"/>` +
  `<text x="2570" y="170" font-size="100" text-anchor="middle" fill="#fff" direction="rtl">${title}</text>` +
  lines.map((l, i) => text(2330, 120 + i * 75, 52, l)).join('');

const fact = (x, y, a, b) =>
  `<rect x="${x}" y="${y}" width="900" height="210" rx="35" fill="#fff" stroke="#8a2432" stroke-width="5" stroke-dasharray="18 12"/>` +
  `<rect x="${x + 560}" y="${y - 40}" width="310" height="85" rx="25" fill="#8a2432"/>` +
  `<text x="${x + 715}" y="${y + 18}" font-size="37" fill="#fff" text-anchor="middle" direction="rtl">معلومة ممتعة!</text>` +
  text(x + 860, y + 105, 40, a) + text(x + 860, y + 170, 40, b);

const footer = (num) =>
  `<rect x="850" y="1975" width="1370" height="95" rx="30" fill="#fff" stroke="#e8890c" stroke-width="4"/>` +
  text(2180, 2038, 40, 'ملاحظة المعلّم:') +
  ['جيّد', 'ممتاز', 'رائع'].map((t, i) =>
    `<rect x="${1620 - i * 300}" y="2000" width="46" height="46" rx="8" fill="#fff" stroke="#333" stroke-width="4"/>` + text(1860 - i * 300, 2038, 40, t)).join('') +
  `<circle cx="2620" cy="2020" r="52" fill="#3b3f9a"/><text x="2620" y="2037" font-size="46" fill="#fff" text-anchor="middle">${num}</text>` +
  text(480, 2038, 36, 'كتاب ريّان وسورو');

// قصّ التركيب: 4 أعمدة × 3 صفوف، كل قطعة 400×400
const COLS = 4, ROWS = 3, P = 400;
const tab = [[[.38,0]], [[.43,0],[.42,.05],[.39,.09]], [[.33,.19],[.40,.25],[.5,.25]], [[.60,.25],[.67,.19],[.61,.09]], [[.58,.05],[.57,0],[.62,0]], [[1,0]]];
seed = 3;
const dirs = () => (rnd() < 0.5 ? -1 : 1);
const H = Array.from({ length: ROWS - 1 }, () => Array.from({ length: COLS }, dirs));
const V = Array.from({ length: ROWS }, () => Array.from({ length: COLS - 1 }, dirs));
function edge(a, b, d) { // مقاطع الحافة من a إلى b
  const dx = b[0] - a[0], dy = b[1] - a[1];
  let prev = a;
  return tab.map((seg) => {
    const pts = seg.map(([t, n]) => [a[0] + dx * t - dy * n * d, a[1] + dy * t + dx * n * d]);
    const item = { from: prev, pts };
    prev = pts[pts.length - 1];
    return item;
  });
}
const fwd = (segs) => segs.map((s) => (s.pts.length === 1 ? 'L' : 'C') + s.pts.join(' ')).join('');
const back = (segs) => [...segs].reverse().map((s) => (s.pts.length === 1 ? 'L' + s.from : 'C' + [s.pts[1], s.pts[0], s.from].join(' '))).join('');
function piece(r, c) {
  const x = c * P, y = r * P, tl = [x, y], tr = [x + P, y], br = [x + P, y + P], bl = [x, y + P];
  return 'M' + tl +
    (r === 0 ? 'L' + tr : fwd(edge(tl, tr, H[r - 1][c]))) +
    (c === COLS - 1 ? 'L' + br : fwd(edge(tr, br, V[r][c]))) +
    (r === ROWS - 1 ? 'L' + bl : back(edge(bl, br, H[r][c]))) +
    (c === 0 ? 'L' + tl : back(edge(tl, bl, V[r][c - 1]))) + 'Z';
}
const all = [...Array(ROWS * COLS)].map((_, i) => [Math.floor(i / COLS), i % COLS]);

function colouringPage() {
  seed = 11;
  let s = crayon(0, 280, 2790, 1330, '#7cc0ea', 0.3) + crayon(0, 1610, 2790, 320, '#a5642c', 0.35);
  s += header('سورو', ['لوّن سورو حسب لون الحدود،', 'ولوّن خرزات العدد ٣ بالأصفر.']);
  s += `<g transform="translate(470 480)">${soroo('guide')}</g>`;
  s += fact(90, 90, 'السوروبان عدّادة يابانية،', 'وخرزتها العلوية تساوي ٥.');
  return s + footer('١');
}

function puzzlePage() {
  const sc = scene();
  seed = 21;
  let s = crayon(0, 0, 420, 1930, '#8a6a9a', 0.3) + crayon(2370, 960, 420, 970, '#8a6a9a', 0.3);
  s += header('ركّب', ['انظر إلى الصورة، ثم قصّ القطع من الصفحة التالية', 'ورتّبها في المكان الفارغ قبل لصقها.']);
  s += `<g transform="translate(2030 330) scale(0.44)">${sc}<rect width="1600" height="1200" fill="none" stroke="#222" stroke-width="10"/></g>`;
  s += `<g transform="translate(330 380)">` + all.map(([r, c]) => `<path d="${piece(r, c)}" fill="#fff" stroke="#444" stroke-width="5"/>`).join('') + `</g>`;
  s += fact(1990, 1040, 'الصبر والمحاولة مرة بعد مرة', 'يفتحان كل باب.');
  return s + footer('٢');
}

function piecesPage() {
  const sc = scene();
  seed = 5;
  const order = all.map((p) => [rnd(), p]).sort((a, b) => a[0] - b[0]).map((p) => p[1]);
  let s = `<defs><g id="scene">${sc}</g></defs>` + text(2760, 80, 48, '✂ قصّ القطع على الخطوط (للكبار مع الطفل)');
  order.forEach(([r, c], i) => {
    const x = 210 + (i % 4) * 650 - c * P, y = 230 + Math.floor(i / 4) * 640 - r * P;
    s += `<g transform="translate(${x} ${y})"><clipPath id="p${i}"><path d="${piece(r, c)}"/></clipPath><use href="#scene" clip-path="url(#p${i})"/><path d="${piece(r, c)}" fill="none" stroke="#222" stroke-width="5"/></g>`;
  });
  return s;
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const pages = [colouringPage(), puzzlePage(), piecesPage()];
  const html = `<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:Cairo;src:url(data:font/woff2;base64,${font})}
@page{size:297mm 210mm;margin:0}body{margin:0}
svg{display:block;width:297mm;height:210mm;font-family:Cairo;page-break-after:always;background:#fff}
</style>${pages.map((p) => `<svg viewBox="0 0 2970 2100">${p}</svg>`).join('')}`;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1123, height: 794 } });
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({ path: path.join(OUT, 'sample-book.pdf'), printBackground: true, preferCSSPageSize: true });
  const svgs = await page.$$('svg');
  for (let i = 0; i < svgs.length; i++) await svgs[i].screenshot({ path: path.join(OUT, `page-${i + 1}.png`) });
  await browser.close();
})();
