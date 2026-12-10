(function(){
  const BUY = ['신규 5%', '증가'], SELL = ['감소', '5% 미만 이탈'];
  const SWAP = '외국 증권사(스왑·헤지)';
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const td = (t, c) => el('td', c, t == null || t === '' ? '—' : String(t));
  const okUrl = (u) => typeof u === 'string' && /^https?:\/\//.test(u);
  const link = (u, t) => { if (okUrl(u)) { const a = el('a', null, t); a.href = u; a.target = '_blank'; a.rel = 'noopener'; return a; } return el('span', null, t); };
  const f1 = d3.format(',.1f'), f0 = d3.format(',.0f');
  const sg = (v) => v == null ? '—' : (v > 0 ? '+' : '') + f0(v);
  const tip = (box) => { let t = box.querySelector('.md-tip'); if (!t) { t = el('div', 'md-tip'); t.hidden = true; box.appendChild(t); } return t; };
  const place = (box, t, x, y) => { const w = box.clientWidth; t.hidden = false; const tw = t.offsetWidth; t.style.left = Math.max(0, Math.min(w - tw, x + 12)) + 'px'; t.style.top = Math.max(0, y - 10) + 'px'; };

  const since = (notes) => (notes && notes.since) || '2026-11-05';
  const mkt = (rows, notes) => rows.filter((r) => r.date >= since(notes));

  dash.calc('inst_by_type', {title: '투자자 유형별 5% 보고(급락 이후)', description: '급락 기준일 이후 시장 매매 보고를 보고자 유형별로 센 표. 추정 순매매는 증감 주식 수×최근 종가 합(신규 5% 보고 제외), 신규 보유액은 신규 5% 보고의 보유 전체 금액.', inputs: ['inst_moves', 'inst_notes'], fn: (inst_moves, inst_notes) => {
    const g = {}; mkt(inst_moves, inst_notes).forEach((r) => { const x = g[r.ftype] || (g[r.ftype] = {ftype: r.ftype, n_new: 0, n_up: 0, n_dn: 0, n_out: 0, flow: 0, hold_new: 0});
      if (r.action === '신규 5%') { x.n_new++; x.hold_new += +r.hold_eok || 0; } else if (r.action === '증가') x.n_up++; else if (r.action === '감소') x.n_dn++; else if (r.action === '5% 미만 이탈') x.n_out++;
      if (r.action !== '신규 5%') x.flow += +r.flow_eok || 0; });
    const ord = ['국민연금', '연기금·공제회', '국내 운용사', '외국계', '증권·보험·은행'];
    return Object.values(g).map((x) => ({...x, flow: Math.round(x.flow), hold_new: Math.round(x.hold_new)})).sort((a, b) => ord.indexOf(a.ftype) - ord.indexOf(b.ftype));
  }});
  dash.calc('inst_by_sector', {title: '섹터별 5% 보고(급락 이후)', description: '외국 증권사 스왑 보고를 뺀 시장 매매 보고를 섹터별로 센 표. 산 보고=신규 5%·증가, 판 보고=감소·5% 미만 이탈.', inputs: ['inst_moves', 'inst_notes'], fn: (inst_moves, inst_notes) => {
    const g = {}; mkt(inst_moves, inst_notes).filter((r) => r.ftype !== SWAP).forEach((r) => { const x = g[r.sector] || (g[r.sector] = {sector: r.sector, buy: 0, sell: 0, flow: 0, nm: {}});
      if (BUY.includes(r.action)) x.buy++; else if (SELL.includes(r.action)) x.sell++; if (r.action !== '신규 5%') x.flow += +r.flow_eok || 0; x.nm[r.corp] = (x.nm[r.corp] || 0) + 1; });
    return Object.values(g).map((x) => ({sector: x.sector, buy: x.buy, sell: x.sell, flow: Math.round(x.flow), names: Object.entries(x.nm).sort((a, b) => b[1] - a[1]).slice(0, 5).map((e) => e[0]).join(', ')})).sort((a, b) => (b.buy - b.sell) - (a.buy - a.sell) || b.buy - a.buy);
  }});
  dash.calc('inst_by_corp', {title: '종목별 5% 보고(급락 이후)', description: '급락 기준일 이후 종목별로 산 보고(신규·증가)와 판 보고(감소·이탈) 수, 보고한 운용사와 보고 후 지분율, 가장 최근 보고 시점의 52주 고점 대비 낙폭.', inputs: ['inst_moves', 'inst_notes'], fn: (inst_moves, inst_notes) => {
    const g = {}; mkt(inst_moves, inst_notes).forEach((r) => { const x = g[r.corp] || (g[r.corp] = {corp: r.corp, sector: r.sector, buy: 0, sell: 0, w: [], off_high: null, d: ''});
      const b = BUY.includes(r.action); if (b) x.buy++; else if (SELL.includes(r.action)) x.sell++; else return;
      x.w.push((b ? '▲' : '▼') + r.filer.replace(/(주식회사|\(주\)|자산운용|COMPANY|LLC|INC\.?|LIMITED|L\.P\.)/gi, '').trim() + ' ' + r.pct_after + '%');
      if (r.date >= x.d && r.off_high != null) { x.d = r.date; x.off_high = r.off_high; } });
    return Object.values(g).map((x) => ({corp: x.corp, sector: x.sector, buy: x.buy, sell: x.sell, who: x.w.join(', '), off_high: x.off_high})).sort((a, b) => (b.buy - b.sell) - (a.buy - a.sell) || (b.buy + b.sell) - (a.buy + a.sell));
  }});
  dash.calc('inst_by_filer', {title: '운용사별 5% 보고(급락 이후)', description: '보고자별로 산 종목(신규·증가)과 판 종목(감소·이탈)을 모은 표. 보고 수가 많은 순 상위 30곳.', inputs: ['inst_moves', 'inst_notes'], fn: (inst_moves, inst_notes) => {
    const g = {}; mkt(inst_moves, inst_notes).forEach((r) => { const x = g[r.filer] || (g[r.filer] = {filer: r.filer, ftype: r.ftype, buy: 0, sell: 0, b: [], s: []});
      if (BUY.includes(r.action)) { x.buy++; x.b.push(r.corp + (r.action === '신규 5%' ? '(신규 ' : '(') + r.pct_after + '%)'); } else if (SELL.includes(r.action)) { x.sell++; x.s.push(r.corp + '(' + r.pct_after + '%)'); } });
    return Object.values(g).map((x) => ({filer: x.filer, ftype: x.ftype, buy: x.buy, sell: x.sell, buys: [...new Set(x.b)].join(', '), sells: [...new Set(x.s)].join(', ')})).sort((a, b) => (b.buy + b.sell) - (a.buy + a.sell)).slice(0, 30);
  }});
  dash.calc('inst_by_week', {title: '주별 5% 보고', description: '보고일이 속한 주(월요일 시작)별 산 보고·판 보고 수. 외국 증권사 스왑 제외.', inputs: ['inst_moves'], fn: (inst_moves) => {
    const g = {}; inst_moves.filter((r) => r.ftype !== SWAP).forEach((r) => { const x = g[r.week] || (g[r.week] = {week: r.week, buy: 0, sell: 0}); if (BUY.includes(r.action)) x.buy++; else if (SELL.includes(r.action)) x.sell++; });
    return Object.values(g).sort((a, b) => String(a.week).localeCompare(String(b.week)));
  }});

  const notes = () => { const g = dash.data('inst_notes'); return g.status === 'ok' && g.data && !Array.isArray(g.data) ? g.data : null; };
  const moves = () => { const g = dash.data('inst_moves'); return g.status === 'ok' ? g.data : null; };
  const mk = () => { const m = moves(); return m ? mkt(m, notes()).filter((r) => r.ftype !== SWAP) : null; };
  dash.draw('is_n', (e) => { const m = mk(); e.textContent = m ? String(m.length) : '—'; });
  dash.draw('is_up', (e) => { const m = mk(); e.textContent = m ? String(m.filter((r) => BUY.includes(r.action)).length) : '—'; });
  dash.draw('is_dn', (e) => { const m = mk(); e.textContent = m ? String(m.filter((r) => SELL.includes(r.action)).length) : '—'; });
  dash.draw('is_range', (e) => { const n = notes(); e.textContent = n ? n.from + ' ~ ' + n.to + ' · 급락 기준일 ' + n.since + ' · 해설 ' + n.written : '—'; });
  const list = (name, key) => dash.draw(name, (ul) => { ul.replaceChildren(); const n = notes(); (n && n[key] || []).forEach((s) => ul.appendChild(el('li', null, s))); });
  list('is_verdict', 'verdict'); list('is_devil', 'devil');
  dash.draw('is_method', (e) => { const n = notes(); e.textContent = n && n.method ? '방법: ' + n.method : '—'; });
  dash.draw('is_watch', (tb) => { tb.replaceChildren(); const n = notes(); (n && n.watch || []).forEach((w) => { const tr = el('tr'); tr.append(td(w.when), td(w.what, 'wrap'), td(w.why, 'wrap')); tb.appendChild(tr); }); });
  dash.draw('is_themes', (box) => { box.replaceChildren(); const n = notes(); (n && n.themes || []).forEach((t) => { const c = el('div', 'hl-th'); c.append(el('p', 't', t.title), el('p', null, t.d)); const p = el('p', 'm'); p.appendChild(link(t.url, t.src || '출처')); c.appendChild(p); box.appendChild(c); }); });

  const calcRows = (id) => { const g = dash.data(id); return g.status === 'ok' && Array.isArray(g.data) ? g.data : null; };
  dash.draw('is_type_tb', (tb) => { tb.replaceChildren(); const d = calcRows('inst_by_type'); if (!d) return;
    d.forEach((r) => { const tr = el('tr'); tr.dataset.key = r.ftype; const fl = td(sg(r.flow), 'n ' + (r.flow > 0 ? 'up' : r.flow < 0 ? 'dn' : '')); tr.append(td(r.ftype), td(r.n_new, 'n'), td(r.n_up, 'n'), td(r.n_dn, 'n'), td(r.n_out, 'n'), fl, td(f0(r.hold_new), 'n')); tb.appendChild(tr); }); });
  dash.draw('is_sec_tb', (tb) => { tb.replaceChildren(); const d = calcRows('inst_by_sector'); if (!d) return;
    d.forEach((r) => { const tr = el('tr'); tr.dataset.key = r.sector; tr.append(td(r.sector), td(r.buy, 'n' + (r.buy > r.sell ? ' up' : '')), td(r.sell, 'n' + (r.sell > r.buy ? ' dn' : '')), td(sg(r.flow), 'n'), td(r.names, 'wrap')); tb.appendChild(tr); }); });
  const pc = (v) => v == null ? '—' : (v > 0 ? '+' : '') + f1(v) + '%';
  dash.draw('is_corp_tb', (tb) => { tb.replaceChildren(); const d = calcRows('inst_by_corp'); if (!d) return;
    d.forEach((r) => { const tr = el('tr'); tr.dataset.key = r.corp; tr.append(td(r.corp), td(r.sector), td(r.buy, 'n' + (r.buy ? ' up' : '')), td(r.sell, 'n' + (r.sell ? ' dn' : '')), td(r.who, 'wrap'), td(pc(r.off_high), 'n')); tb.appendChild(tr); }); });
  dash.draw('is_filer_tb', (tb) => { tb.replaceChildren(); const d = calcRows('inst_by_filer'); if (!d) return;
    d.forEach((r) => { const tr = el('tr'); tr.dataset.key = r.filer; tr.append(td(r.filer), td(r.ftype), td(r.buy, 'n up'), td(r.sell, 'n dn'), td(r.buys, 'wrap'), td(r.sells, 'wrap')); tb.appendChild(tr); }); });

  dash.draw('is_week_ch', (box) => { const g = dash.data('inst_by_week'); if (g.status !== 'ok' || !Array.isArray(g.data)) return;
    box.classList.remove('dash-skeleton'); box.replaceChildren(); const rows = g.data; if (!rows.length) return;
    const W = box.clientWidth || 320, H = 220, ml = 30, mr = 8, mt = 10, mb = 22;
    const x = d3.scaleBand(rows.map((r) => r.week), [ml, W - mr]).padding(0.2);
    const mx = d3.max(rows, (r) => Math.max(r.buy, r.sell)) || 1; const y = d3.scaleLinear([-mx, mx], [H - mb, mt]).nice();
    const svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', '주별 산 보고·판 보고 수');
    y.ticks(4).forEach((v) => { svg.append('line').attr('x1', ml).attr('x2', W - mr).attr('y1', y(v)).attr('y2', y(v)).style('stroke', 'var(--cds-chart-grid)'); svg.append('text').attr('x', ml - 4).attr('y', y(v) + 3).attr('text-anchor', 'end').attr('font-size', 10).style('fill', 'var(--cds-text-secondary)').text(Math.abs(v)); });
    svg.selectAll('rect.b').data(rows).join('rect').attr('x', (r) => x(r.week)).attr('width', x.bandwidth()).attr('y', (r) => y(r.buy)).attr('height', (r) => y(0) - y(r.buy)).style('fill', dash.colors[0]);
    svg.selectAll('rect.s').data(rows).join('rect').attr('x', (r) => x(r.week)).attr('width', x.bandwidth()).attr('y', y(0)).attr('height', (r) => y(-r.sell) - y(0)).style('fill', 'var(--cds-chart-status-critical)');
    const step = Math.max(1, Math.ceil(rows.length / Math.max(2, Math.floor(W / 60))));
    rows.forEach((r, i) => { if (i % step === 0) svg.append('text').attr('x', x(r.week) + x.bandwidth() / 2).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 10).style('fill', 'var(--cds-text-secondary)').text(String(r.week).slice(5).replace('-', '/')); });
    const t = tip(box);
    svg.append('rect').attr('x', ml).attr('y', 0).attr('width', W - ml - mr).attr('height', H - mb).attr('fill', 'transparent')
      .on('mousemove', (ev) => { const [px, py] = d3.pointer(ev, box); const i = Math.max(0, Math.min(rows.length - 1, Math.floor((px - ml) / ((W - ml - mr) / rows.length)))); const r = rows[i];
        t.replaceChildren(el('div', 't', r.week + ' 주'), el('div', null, '산 보고 ' + r.buy + ' · 판 보고 ' + r.sell)); place(box, t, px, py); })
      .on('mouseleave', () => { t.hidden = true; });
  });

  window.isF = window.isF || {per: 'since', typ: '', act: '', sec: ''};
  const bind = (id, k) => document.querySelectorAll('#' + id).forEach((s) => { s.value = window.isF[k]; s.addEventListener('change', () => { window.isF[k] = s.value; dash.draw('is_tb'); }); });
  bind('is-per', 'per'); bind('is-typ', 'typ'); bind('is-act', 'act');
  dash.draw('is_sec_sel', (sel) => { const m = moves() || []; const secs = [...new Set(m.map((r) => r.sector))].sort();
    sel.replaceChildren(new Option('모든 섹터', ''), ...secs.map((s) => new Option(s, s))); sel.value = window.isF.sec; sel.onchange = () => { window.isF.sec = sel.value; dash.draw('is_tb'); }; });
  dash.draw('is_tb', (tb) => { tb.replaceChildren(); const m = moves(); if (!m) return; const n = notes(); const F = window.isF;
    const last = m.reduce((a, r) => (r.date > a ? r.date : a), ''); const two = last ? d3.timeFormat('%Y-%m-%d')(d3.timeDay.offset(new Date(last + 'T00:00:00'), -14)) : '';
    m.filter((r) => (F.per === 'all' || (F.per === '2w' ? r.date >= two : r.date >= since(n))) && (!F.typ || r.ftype === F.typ) && (!F.sec || r.sector === F.sec)
      && (!F.act || (F.act === 'buy' ? BUY.includes(r.action) : SELL.includes(r.action))))
      .slice(0, 400).forEach((r) => { const tr = el('tr'); tr.dataset.key = r.rcept_no;
        const a = td(null); const pill = el('span', 'md-pill' + (BUY.includes(r.action) ? ' up' : SELL.includes(r.action) ? ' dn' : ''), r.action); a.replaceChildren(pill);
        const pcx = td((r.pct_before == null ? '—' : r.pct_before) + ' → ' + (r.pct_after == null ? '—' : r.pct_after) + '%', 'n');
        const amt = r.action === '신규 5%' ? (r.hold_eok == null ? '—' : '보유 ' + f0(r.hold_eok)) : (r.flow_eok == null ? '—' : sg(r.flow_eok));
        const am = td(amt, 'n' + (r.flow_eok > 0 && r.action !== '신규 5%' ? ' up' : r.flow_eok < 0 ? ' dn' : ''));
        const why = el('td', 'pf-why');
        if (r.why) { why.appendChild(el('div', null, r.why)); const sm = el('small', null, '근거: ' + (r.why_basis || '—') + ' · '); sm.appendChild(link(r.why_url, (r.why_src || '출처') + ' ↗')); why.appendChild(sm); }
        else { why.appendChild(el('div', null, r.reason_filed || '—')); const sm = el('small', null, '공시 사유 · '); sm.appendChild(link(r.url, 'DART ↗')); why.appendChild(sm); }
        const corp = td(null); corp.appendChild(link(r.url, r.corp)); if (r.mkt) corp.appendChild(el('small', null, ' ' + r.mkt));
        tr.append(td(r.date), td(r.filer), td(r.ftype), corp, td(r.sector), a, pcx, am, td(pc(r.ret_1m), 'n'), td(pc(r.off_high), 'n'), why); tb.appendChild(tr); }); });
})();
