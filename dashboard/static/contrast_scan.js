// สแกนความคมชัดของตัวอักษรทุกจุดที่มองเห็นในหน้าเว็บ (เกณฑ์ WCAG: 4.5:1 ปกติ, 3:1 ตัวใหญ่)
// วิธีใช้: วางทั้งไฟล์ในคอนโซลของเบราว์เซอร์ขณะเปิดหน้านั้นอยู่ (หรือใช้ผ่านเครื่องมือเบราว์เซอร์ของ Claude)
// คืนค่า JSON: จำนวนที่ตรวจ จำนวนที่ไม่ผ่าน และรายการที่ไม่ผ่านพร้อมสี/ขนาด/ข้อความ
(() => {
  const parse = (c) => {
    const m = (c || '').match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(parseFloat);
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const over = (fg, bg) => ({ r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a),
                              b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1 });
  const lum = (c) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
  };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const root = parse(getComputedStyle(document.querySelector('.stApp') || document.body).backgroundColor)
               || { r: 255, g: 255, b: 255, a: 1 };

  // พื้นหลังจริงของ element: ซ้อนสีจากบรรพบุรุษขึ้นไปจนเจอพื้นทึบ (ไล่สี = ใช้ทุกจุดหยุดของสี)
  const backgrounds = (el) => {
    const layers = []; let e = el, grad = null;
    const tr = el.getBoundingClientRect(), cx = tr.left + tr.width / 2, cy = tr.top + tr.height / 2;
    while (e && e.nodeType === 1) {
      const br = e.getBoundingClientRect();
      // พื้นหลังของชั้นนี้มีผลเฉพาะเมื่อกล่องของมันครอบตำแหน่งของข้อความจริง (กันป้ายที่ลอยออกนอกกล่องแม่)
      if (!(cx >= br.left - 1 && cx <= br.right + 1 && cy >= br.top - 1 && cy <= br.bottom + 1)) { e = e.parentElement; continue; }
      const cs = getComputedStyle(e);
      const bi = cs.backgroundImage;
      if (bi && bi !== 'none' && /gradient/.test(bi)) {
        grad = [...bi.matchAll(/rgba?\([^)]+\)/g)].map((m) => parse(m[0])).filter(Boolean);
        break;
      }
      const bg = parse(cs.backgroundColor);
      if (bg && bg.a > 0) { layers.push(bg); if (bg.a >= 1) break; }
      e = e.parentElement;
    }
    let base = root;
    for (let i = layers.length - 1; i >= 0; i--) base = over(layers[i], base);
    return grad ? grad.map((g) => over(g, base)) : [base];
  };

  const seen = new Map(); let checked = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const txt = n.textContent.trim();
    if (!txt) continue;
    const el = n.parentElement;
    if (!el || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName)) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const rects = el.getClientRects();
    if (!rects.length || rects[0].width < 2 || rects[0].height < 2) continue;
    let hidden = false, op = 1, a = el;
    while (a && a.nodeType === 1) {
      const s = getComputedStyle(a);
      if (s.display === 'none' || s.visibility === 'hidden') { hidden = true; break; }
      op *= parseFloat(s.opacity); a = a.parentElement;
    }
    if (hidden || op < 0.05) continue;
    const isSvg = el instanceof SVGElement;
    let fg = parse(isSvg ? cs.fill : cs.color);
    if (!fg) continue;
    fg.a = fg.a * op;
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 600;
    const need = (size >= 24 || (size >= 18.66 && bold)) ? 3 : 4.5;
    let worst = 99, worstBg = null;
    for (const bg of backgrounds(el)) {
      const r = ratio(over(fg, bg), bg);
      if (r < worst) { worst = r; worstBg = bg; }
    }
    checked++;
    if (worst < need) {
      const key = txt.slice(0, 40) + '|' + el.tagName + '|' + (el.className && el.className.baseVal === undefined ? String(el.className).slice(0, 40) : '');
      if (!seen.has(key)) {
        seen.set(key, { text: txt.slice(0, 48), ratio: +worst.toFixed(2), need, size,
          fg: `rgb(${Math.round(fg.r)},${Math.round(fg.g)},${Math.round(fg.b)})`,
          bg: `rgb(${Math.round(worstBg.r)},${Math.round(worstBg.g)},${Math.round(worstBg.b)})`,
          tag: el.tagName.toLowerCase(), cls: isSvg ? 'svg' : String(el.className).slice(0, 50),
          testid: (el.closest('[data-testid]') || {getAttribute: () => ''}).getAttribute('data-testid') });
      }
    }
  }
  const fails = [...seen.values()].sort((x, y) => x.ratio - y.ratio);
  return JSON.stringify({ page: location.pathname + location.search, checked, failed: fails.length, items: fails.slice(0, 25) });
})()
