# 소부장 수출·수급 탭 (대시보드 반영 대기분)
시장 심리 대시보드 files/index.html 에 넣을 조각.
- css.txt → `</style>` 바로 앞
- 탭 버튼 → `펀드 포트 감지</button>` 뒤에 `<button class="md-tab" role="tab" id="tab-kx" aria-controls="kx" aria-selected="false">소부장 수출·수급</button>`
- sec.txt → `<section id="industry"` 앞
- js.txt → `  const show = (id) => {` 앞
- 해시 목록에 'kx' 추가
- 데이터셋: datasets/kr_exports ← dash/kr_exports.json, datasets/kr_flows ← dash/kr_flows.json (자산 업로드 후 source.url 지정)
