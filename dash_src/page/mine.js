// 병훈님 보유·관심 종목 표시: 종목이 나오는 표의 행에 노란 음영(보유 진하게, 관심 연하게).
// 병훈님이 정한 고정 명단이라 데이터가 아니라 상수다. 표를 다시 그려도 class만 다시 붙인다.
(() => {
  const HOLD = {KR: ['168360', '170920', '126340', '166090', '140860']};
  const WATCH = {
    KR: ['222800', '007660', '353200', '356860', '007810', '195870', '272110', '101160', '064760', '058470', '095340', '095610', '084370',
      '240810', '036930', '042700', '064290', '183300', '403870', '319660', '322310', '348210', '101490', '033640', '102710'],
    US: ['MU', 'KLAC', 'AMAT', 'LRCX', 'ONTO', 'CAMT', 'NVMI', 'NBIS', 'DY', 'BE', 'VG', 'CEG', 'BTU', 'KNOP'],
    JP: ['6857', '6146', '6920', '6941', '7011', '7741']
  };
  const NAMES = {hold: ['펨트론', '엘티씨', '비나텍', '하나머티리얼즈', '파크시스템스'],
    watch: ['심텍', '이수페타시스', '대덕전자', '티엘비', '코리아써키트', '해성디에스', '케이엔제이', '월덱스', '티씨케이', '리노공업', 'ISC', '테스', '유진테크',
      '원익IPS', '주성엔지니어링', '한미반도체', '인텍플러스', '코미코', 'HPSP', '피에스케이', '오로스테크놀로지', '넥스틴', '에스앤에스텍', '네패스', '이엔에프테크놀로지']};
  const key = (m, c) => m + ',' + c;
  const hold = new Set(), watch = new Set();
  Object.entries(HOLD).forEach(([m, cs]) => cs.forEach((c) => hold.add(key(m, c))));
  Object.entries(WATCH).forEach(([m, cs]) => cs.forEach((c) => watch.add(key(m, c))));
  const hn = new Set(NAMES.hold), wn = new Set(NAMES.watch);
  const mark = (tr) => {
    let k = tr.dataset.key || ''; try { k = decodeURIComponent(k); } catch (e) { /* 그대로 */ }
    let h = hold.has(k), w = !h && watch.has(k);
    if (!h && !w) {
      const cells = tr.querySelectorAll('td');
      for (const td of cells) { const t = (td.textContent || '').trim(); if (hn.has(t)) { h = true; break; } if (wn.has(t)) w = true; }
    }
    tr.classList.toggle('my-hold', h); tr.classList.toggle('my-watch', w);
  };
  const scan = (root) => root.querySelectorAll('.md-table tbody tr').forEach(mark);
  let busy = false;
  const run = () => { if (busy) return; busy = true; requestAnimationFrame(() => { busy = false; scan(document); }); };
  new MutationObserver((ms) => { if (ms.some((m) => m.type === 'childList' && m.addedNodes.length)) run(); })
    .observe(document.getElementById('dash-root') || document.body, {childList: true, subtree: true});
  run();
})();
