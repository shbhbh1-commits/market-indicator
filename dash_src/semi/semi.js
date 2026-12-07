(function(){
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const okUrl = (u) => typeof u === 'string' && /^https?:\/\//.test(u);
  const link = (u, x) => { const a = el('a', null, x); a.href = u; a.target = '_blank'; a.rel = 'noopener'; return a; };
  const obj = (id) => { const g = dash.data(id); return g.status === 'ok' && g.data && !Array.isArray(g.data) ? g.data : null; };
  const rows = (id) => { const g = dash.data(id); return g.status === 'ok' && Array.isArray(g.data) ? g.data : null; };
  const N = () => obj('semi_notes'), C = () => obj('cyc_calc');
  const sg = (v) => v == null ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) + '%';
  const nf = d3.format(',.0f');
  const txt = (name, src, fn) => dash.draw(name, (e) => { const d = src(); let v = null; if (d) v = fn(d); e.textContent = v == null ? '—' : v; });
  const body = (name, src, fn) => dash.draw(name, (tb) => { tb.replaceChildren(); const d = src(); if (!d) return; fn(d).forEach((cells) => { const tr = el('tr'); cells.forEach((c) => { const td = el('td', c && c.cls, null); if (c && c.url) td.appendChild(okUrl(c.url) ? link(c.url, c.x) : el('span', null, c.x)); else td.textContent = c && c.x !== undefined ? c.x : (c == null ? '—' : c); tr.appendChild(td); }); tb.appendChild(tr); }); });
  const cards = (name, fn) => dash.draw(name, (box) => { box.replaceChildren(); const n = N(); if (!n) return; fn(n).forEach((c) => { const g = el('div', 'cy-g'); if (c.m) g.appendChild(el('p', 'm', c.m)); g.appendChild(el('p', 't', c.t)); c.p.forEach(([b, x]) => { const p = el('p'); if (b) p.appendChild(el('b', null, b + ' ')); p.appendChild(document.createTextNode(x)); g.appendChild(p); }); if (okUrl(c.url)) { const p = el('p', 'm'); p.appendChild(link(c.url, '출처')); g.appendChild(p); } box.appendChild(g); }); });
  const list = (name, fn) => dash.draw(name, (ul) => { ul.replaceChildren(); const n = N(); if (n) fn(n).forEach((x) => { const li = el('li'); if (x.url) li.appendChild(link(x.url, x.t)); else li.textContent = x; ul.appendChild(li); }); });
  const st = (x) => ({x, cls: 'st'}), num = (x, bad) => ({x, cls: 'n' + (bad ? ' bad' : '')});

  txt('sm_asof', N, (n) => n.asof); txt('sm_fact', N, (n) => n.fact); txt('sm_judge', N, (n) => n.judge);
  txt('sm_px', C, (c) => c.kospi_date); txt('sm_hand_t', N, (n) => n.handover); txt('sm_cnj', N, (n) => n.cn_judge); txt('sm_euvl', N, (n) => n.euv_lead); txt('sm_scj', N, (n) => n.scen_j);
  cards('sm_bel', (n) => n.beliefs.map((b) => ({m: b.v, t: '“' + b.q + '”', p: [['', b.d]], url: b.url})));
  cards('sm_cyc', (n) => n.cycles.map((b) => ({t: b.t, p: [['왜 올랐나', b.up], ['무엇이 꺾었나', b.down], ['교훈', b.lesson]], url: b.url})));
  cards('sm_gap', (n) => n.gap.map((b) => ({t: b.t, p: [['', b.d]], url: b.url})));
  cards('sm_how', (n) => n.export_how.map((b) => ({t: b.t, p: [['', b.d]], url: b.url})));
  cards('sm_hbm', (n) => n.hbm.map((b) => ({m: b.i, t: b.t, p: [['', b.d]], url: b.url})));
  cards('rt_cards', (n) => n.rate_cards.map((b) => ({t: b.t, p: [['왜', b.why], ['얼마나', b.len], ['교훈', b.lesson]], url: b.url})));
  list('sm_les', (n) => n.lessons); list('sm_src', (n) => n.src); list('sm_cnsrc', (n) => n.cn_src); list('sm_pkt', (n) => n.park_txt); list('sm_pksrc', (n) => n.park_src);
  body('sm_cmp', N, (n) => n.cmp.map((r) => [r.i, st(r.a), st(r.b), st(r.c), st(r.r)]));
  body('sm_euv', N, (n) => n.euv.map((r) => [r.i, st(r.d), st(r.e), st(r.r)]));
  body('sm_cn', N, (n) => n.cn.map((r) => [r.i, st(r.p), st(r.c)]));
  body('sm_pk', N, (n) => n.park.map((r) => [st(r.i), r.v, st(r.d)]));
  body('sm_noise', N, (n) => n.noise.map((r) => [r.d, {x: r.n, url: r.url, cls: 'st'}, r.k, r.w, st(r.c)]));
  body('sm_scen', N, (n) => n.scen.map((r) => [st(r.n), st(r.like), st(r.assume), st(r.low), st(r.rec), st(r.chk)]));
  body('sm_watch', N, (n) => n.watch.map((r) => [st(r.w), st(r.t), st(r.g), st(r.b)]));
  // 계산 표
  const cyRows = (k) => (c) => c.cycles.filter((r) => k.includes(r.k)).map((r) => [r.now ? {x: r.asset + ' · 지금', cls: 'warn'} : r.asset + ' · ' + r.cycle, r.peak, r.trough + (r.now ? ' (현재까지)' : ''), num(sg(r.fall), true), num(r.down_m + '개월'), num(r.recover_m ? r.recover_m + '개월' : '—')]);
  body('sm_tb', C, cyRows(['hynix', 'samsung', 'sox'])); body('rt_kospi', C, cyRows(['kospi']));
  body('rt_tb', C, (c) => c.rates.map((r) => [r.bank + ' ' + r.cycle, r.last + ' (' + r.peak_rate.toFixed(2) + '%)', num(r.hold_m + '개월'), r.cut, r.k_trough, num(r.trough_vs_last < 0 ? Math.abs(r.trough_vs_last) + '개월 전' : r.trough_vs_last + '개월 뒤'), num(sg(r.ret_last), r.ret_last < 0), num(sg(r.ret_cut), r.ret_cut < 0)]));
  body('sm_wait', C, (c) => c.wait.map((r) => [r.asset, num(r.since + '개월'), num(sg(r.max_fall), true), num(sg(r.med_fall), true), num(r.short + ' / ' + r.mid + ' / ' + r.long + '개월'), r.d_mid + ' (최장 ' + r.d_long + ')', num(r.rec_mid ? r.rec_mid + '개월 · ' + r.d_rec : '—')]));
  dash.draw('sm_hand', (tb) => { tb.replaceChildren(); const c = C(); if (!c) return; const cy = [...new Set(c.hand.map((r) => r.cycle))], nm = [...new Set(c.hand.map((r) => r.name))];
    nm.forEach((n) => { const tr = el('tr'); tr.appendChild(el('td', null, n)); cy.forEach((y) => { const r = c.hand.find((h) => h.cycle === y && h.name === n); const t = el('td', 'n' + (r && r.gap >= 1 ? ' hi' : r && r.gap <= -1 ? ' lo' : ''), r ? (Math.abs(r.gap) < 1 ? '같은 때' : r.gap > 0 ? r.gap + '개월 뒤' : Math.abs(r.gap) + '개월 먼저') : '상장 전'); tr.appendChild(t); }); const l = c.hand.find((h) => h.cycle === '2026' && h.name === n); tr.appendChild(el('td', 'n bad', l && l.now != null ? sg(l.now) : '—')); tb.appendChild(tr); }); });
  txt('rt_sum', N, (n) => n.rate_sum);
  // 수출 문장
  txt('sm_x1', C, (c) => c.level_cor); txt('sm_x2', C, (c) => c.level_cor_kq); txt('sm_x3', C, (c) => c.best.lag); txt('sm_x4', C, (c) => c.best.old); txt('sm_x5', C, (c) => c.lag0.old);
  txt('sm_r0', C, (c) => c.ratio.now); txt('sm_r1', C, (c) => c.ratio.lo + '~' + c.ratio.hi); txt('sm_r2', C, (c) => c.ratio.peak); txt('sm_rm', C, (c) => c.ratio.month);
  body('sm_rt', C, (c) => { const r = c.ratio, d = (k) => num(sg(Math.round((k / c.kospi - 1) * 100)), k < c.kospi); return [['비관 · 2000~25년 하위 10%', num(r.lo), num(nf(r.k_lo)), d(r.k_lo)], ['보통 · 중앙값', num(r.mid), num(nf(r.k_mid)), d(r.k_mid)], ['낙관 · 상위 10%', num(r.hi), num(nf(r.k_hi)), d(r.k_hi)], ['2021년 고점 때', num(r.peak21), num(nf(r.peak21 * r.exp12)), d(r.peak21 * r.exp12)], ['2022년 바닥 때', num(r.trough22), num(nf(r.trough22 * r.exp12)), d(r.trough22 * r.exp12)]]; });
  txt('sm_base', C, (c) => c.base.map((b) => b.month + ' ' + sg(b.yoy)).join(' · ')); txt('sm_xm', C, (c) => c.exp_month + ' ' + nf(c.exp_last) + '억달러'); txt('sm_wl', C, (c) => { const k = c.wait.find((w) => w.key === 'kospi'); return k.since; });

  // ---- 차트
  const tip = (box) => { const t = el('div', 'md-tip'); t.hidden = true; box.appendChild(t); return t; };
  const place = (box, t, x, y) => { t.hidden = false; t.style.left = Math.max(0, Math.min(box.clientWidth - t.offsetWidth, x + 12)) + 'px'; t.style.top = Math.max(0, y - 10) + 'px'; };
  // series: [{name,color,w,dash,pts:[{x,y}]}]
  const chart = (box, src, o) => { const g = dash.data(src); if (g.status === 'loading') return; box.classList.remove('dash-skeleton'); box.replaceChildren(); if (g.status !== 'ok') { box.textContent = g.status === 'error' ? '불러오지 못했습니다' : '—'; return; }
    const S = o.series(g.data).filter((s) => s.pts.length); if (!S.length) { box.textContent = '자료 없음'; return; }
    const lg = el('div', 'sm-lg'); S.filter((s) => !s.nolg).forEach((s) => { const k = el('span'); const i = el('i'); i.style.background = s.color; k.append(i, document.createTextNode(s.name)); lg.appendChild(k); }); box.appendChild(lg);
    const W = box.clientWidth || 320, H = o.h || 280, ml = 46, mr = 28, mt = 8, mb = 24, all = S.flatMap((s) => s.pts);
    const plot = el('div'); plot.style.position = 'relative'; box.appendChild(plot);
    const x = (o.time ? d3.scaleUtc() : d3.scaleLinear()).domain(o.xd || d3.extent(all, (p) => p.x)).range([ml, W - mr]);
    const e = d3.extent(all, (p) => p.y); const y = (o.log ? d3.scaleLog() : d3.scaleLinear()).domain(o.log ? [e[0] * .9, e[1] * 1.1] : o.yd || (o.zero ? [Math.min(0, e[0]), Math.max(0, e[1])] : e)); if (!o.log && !o.yd) y.nice(); y.range([H - mb, mt]);
    const svg = d3.select(plot).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', o.label);
    if (o.band) svg.append('rect').attr('x', ml).attr('width', W - ml - mr).attr('y', y(o.band()[1])).attr('height', y(o.band()[0]) - y(o.band()[1])).style('fill', 'var(--cds-chart-grid)').attr('opacity', .5);
    const yt = o.log ? y.ticks().filter((v) => [1, 2, 5].includes(+String(v / Math.pow(10, Math.floor(Math.log10(v) + 1e-9))).slice(0, 1))) : y.ticks(5);
    yt.forEach((v) => { svg.append('line').attr('x1', ml).attr('x2', W - mr).attr('y1', y(v)).attr('y2', y(v)).style('stroke', v === 0 ? 'var(--cds-chart-reference)' : 'var(--cds-chart-grid)'); svg.append('text').attr('x', ml - 5).attr('y', y(v) + 4).attr('text-anchor', 'end').attr('class', 'sm-tk').text(o.yf(v)); });
    svg.append('g').attr('transform', `translate(0,${H - mb})`).call(d3.axisBottom(x).ticks(Math.max(2, Math.floor(W / 90))).tickFormat(o.xf).tickSizeOuter(0)).call((a) => { a.selectAll('text').attr('class', 'sm-tk'); a.selectAll('line,path').style('stroke', 'var(--cds-chart-axis)'); });
    S.forEach((s) => svg.append('path').datum(s.pts).attr('d', d3.line().x((p) => x(p.x)).y((p) => y(p.y))).attr('fill', 'none').style('stroke', s.color).attr('stroke-width', s.w || 2).attr('stroke-dasharray', s.dash || null).attr('opacity', s.op || 1));
    const now = S.find((s) => s.dot); if (now) { const p = now.pts[now.pts.length - 1]; svg.append('circle').attr('cx', x(p.x)).attr('cy', y(p.y)).attr('r', 4).style('fill', now.color); }
    const t = tip(plot), ln = svg.append('line').attr('y1', mt).attr('y2', H - mb).style('stroke', 'var(--cds-chart-reference)').attr('visibility', 'hidden'), bis = d3.bisector((p) => p.x).center;
    svg.append('rect').attr('x', ml).attr('y', 0).attr('width', Math.max(0, W - ml - mr)).attr('height', H - mb).attr('fill', 'transparent').on('pointermove', (ev) => { const [px, py] = d3.pointer(ev, plot), xv = x.invert(px); t.replaceChildren(el('div', 't', o.tx(xv))); ln.attr('x1', px).attr('x2', px).attr('visibility', 'visible');
      S.forEach((s) => { const p = s.pts[bis(s.pts, xv)]; if (Math.abs(x(p.x) - px) < 14) t.appendChild(el('div', null, s.name + ' ' + o.tf(p.y))); }); place(plot, t, px, py); }).on('pointerleave', () => { t.hidden = true; ln.attr('visibility', 'hidden'); }); };
  const pal = ['#8a8f98', '#b08968', '#7f9c8a', '#9a86a8', '#a8a05f', '#6f8fae'];
  window.smSt = window.smSt || {over: 'hynix', range: '2000-01', shift: false};
  const bind = (id, key, names) => document.querySelectorAll('#' + id).forEach((s) => s.addEventListener('change', () => { window.smSt[key] = s.type === 'checkbox' ? s.checked : s.value; names.forEach((n) => dash.draw(n)); }));
  bind('sm-over', 'over', ['sm_over']); bind('sm-range', 'range', ['sm_lvl', 'sm_yoy', 'sm_rat']); bind('sm-shift', 'shift', ['sm_yoy']);
  dash.draw('sm_over', (box) => chart(box, 'cyc_over', {h: 320, label: '고점을 100으로 놓고 겹쳐 본 과거 하락 사이클', xd: [0, 30], xf: (v) => v + '개월', yf: (v) => v, tx: (v) => '고점 뒤 ' + v.toFixed(1) + '개월', tf: (v) => v.toFixed(0), yd: [0, 130],
    series: (d) => { const R = d.filter((r) => r.k === window.smSt.over), cs = [...new Set(R.map((r) => r.cycle))]; return cs.map((c, i) => ({name: c, color: c === '지금' ? 'var(--color-bad)' : pal[i % 6], w: c === '지금' ? 3.5 : 1.6, dot: c === '지금', pts: (() => { const q = R.filter((r) => r.cycle === c).map((r) => ({x: +r.m, y: +r.v})), k = q.findIndex((p) => p.y > 130); return k < 0 ? q : q.slice(0, k); })()})); }}));
  const t0 = (s) => new Date(s + '-15T00:00:00Z'), ym = d3.utcFormat('%Y-%m'), yr = d3.utcFormat('%Y');
  const cut = (d) => d.filter((r) => r.date >= window.smSt.range);
  const ser = (R, f, n, c, o) => ({name: n, color: c, pts: R.filter((r) => r[f] != null).map((r) => ({x: t0(r.date), y: +r[f]})), ...o});
  dash.draw('sm_lvl', (box) => chart(box, 'cyc_month', {time: true, log: true, label: '총수출, 반도체 수출, 코스피, 코스닥 지수화', xf: yr, yf: (v) => nf(v), tx: (v) => ym(v), tf: (v) => nf(v),
    series: (d) => { d = d.map((r, i) => { const w = d.slice(Math.max(0, i - 11), i + 1); return {...r, semi12: w.length === 12 && w.every((q) => q.semi != null) ? d3.sum(w, (q) => q.semi) : null}; }); const R = cut(d); return [['kospi', '코스피', 0], ['exp12', '총수출(12개월 합)', 1], ['semi12', '반도체 수출(12개월 합)', 2], ['kosdaq', '코스닥', 3]].map(([f, n, i]) => { const s = ser(R, f, n, dash.colors[i]); const b = s.pts.length ? s.pts[0].y : 1; s.pts = s.pts.map((p) => ({x: p.x, y: p.y / b * 100})); return s; }); }}));
  dash.draw('sm_yoy', (box) => chart(box, 'cyc_month', {time: true, zero: true, label: '코스피와 수출의 전년 대비 증가율', xf: yr, yf: (v) => v + '%', tx: (v) => ym(v), tf: (v) => v.toFixed(1) + '%',
    series: (d) => { const R = cut(d), c = C(), L = window.smSt.shift && c ? c.best.lag : 0; const k = ser(R, 'kospi_yoy', L ? '코스피(' + L + '개월 뒤로 민 것)' : '코스피', dash.colors[0]); k.pts = k.pts.map((p) => ({x: d3.utcMonth.offset(p.x, L), y: p.y})); return [k, ser(R, 'exp_yoy3', '총수출(3개월 평균)', dash.colors[1]), ser(R, 'semi_yoy3', '반도체 수출(3개월 평균)', dash.colors[2], {dash: '4 3'})]; }}));
  dash.draw('sm_rat', (box) => { const c = C(); chart(box, 'cyc_month', {time: true, zero: true, h: 220, label: '코스피를 12개월 수출로 나눈 값', xf: yr, yf: (v) => v.toFixed(1), tx: (v) => ym(v), tf: (v) => v.toFixed(2), band: c ? () => [c.ratio.lo, c.ratio.hi] : null, series: (d) => [ser(cut(d), 'ratio', '코스피 ÷ 12개월 수출(억달러)', dash.colors[0], {dot: true})]}); });
  document.querySelectorAll('#sm-go').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); document.querySelectorAll('#tab-semi').forEach((b) => b.click()); }));
})();
