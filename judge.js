'use strict';
/* 200편 판정. 서버 없이 브라우저 안에서만 동작함.
   - 논문 목록과 대조키는 암호문(sheet.js)으로만 있음. 열쇠는 비공개 노트의 링크 뒤(#)에 있고 서버로 전송되지 않음.
   - 판정은 이 브라우저에 저장하고, 판정 코드로 옮김. 코드도 같은 열쇠로 암호화함. */
(() => {
const app = document.getElementById('app'), SHEET = window.JUDGE_SHEET;
const CHOICE = ['예', '아니오', '미정'], EMPTY = '-';
const args = new URLSearchParams(location.hash.slice(1));
const fmt = n => Math.round(n).toLocaleString('ko-KR'), pct = x => Number.isFinite(x) ? (100 * x).toFixed(1) + '%' : '계산 불가';
const enc = new TextEncoder(), dec = new TextDecoder('utf-8', { fatal: true });

function el(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
    else if (k in node && k !== 'list') node[k] = v;
    else node.setAttribute(k, v);
  }
  node.append(...kids.flat().filter(k => k !== null && k !== undefined));
  return node;
}
const items = list => el('ul', { className: 'items' }, list.map(t => el('li', {}, t)));
function table(label, heads, rows, text = []) {
  const cls = j => text.includes(j) ? { className: 'text' } : {};
  return el('div', { className: 'scroll', tabIndex: 0, role: 'region', 'aria-label': label }, el('table', {},
    el('thead', {}, el('tr', {}, heads.map((h, j) => el('th', { scope: 'col', ...cls(j) }, h)))),
    el('tbody', {}, rows.map(r => el('tr', {}, r.map((c, j) => el(j ? 'td' : 'th', cls(j), c)))))));
}

/* 암호와 압축 */
const toB64 = u8 => { let s = ''; for (let i = 0; i < u8.length; i += 32768) s += String.fromCharCode(...u8.subarray(i, i + 32768)); return btoa(s).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, ''); };
const fromB64 = s => Uint8Array.from(atob(s.replaceAll('-', '+').replaceAll('_', '/')), c => c.charCodeAt(0));
const importKey = s => crypto.subtle.importKey('raw', fromB64(s), 'AES-GCM', false, ['encrypt', 'decrypt']);
const pipe = async (u8, stream) => new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(stream)).arrayBuffer());
async function open(b64, key, aad) {
  const u8 = fromB64(b64);
  return JSON.parse(dec.decode(await pipe(new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: u8.subarray(0, 12), additionalData: enc.encode(aad) }, key, u8.subarray(12))), new DecompressionStream('deflate-raw'))));
}
async function seal(value, key, aad) {
  const iv = crypto.getRandomValues(new Uint8Array(12)), body = await pipe(enc.encode(JSON.stringify(value)), new CompressionStream('deflate-raw'));
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: enc.encode(aad) }, key, body)), out = new Uint8Array(12 + ct.length);
  out.set(iv); out.set(ct, 12);
  return toB64(out);
}
const MARK = 'PANJEONG1.';
const readCode = async (text, key) => {
  const m = text.replace(/\s+/g, '').match(/PANJEONG1\.([\w-]+)/);
  if (!m) throw new Error('판정 코드가 아님. PANJEONG1.로 시작하는 글자 전체를 붙여 넣어야 함.');
  let r; try { r = await open(m[1], key, 'code:' + SHEET.id); } catch { throw new Error('코드를 읽지 못함. 일부가 잘렸거나 다른 판정표의 코드임.'); }
  if (![1, 2].includes(r.p) || typeof r.v !== 'string' || r.v.length !== SHEET.n || !/^[012-]+$/.test(r.v)) throw new Error('판정 코드의 형식이 맞지 않음.');
  return r;
};
function download(name, type, text) {
  const url = URL.createObjectURL(new Blob([text], { type })), a = el('a', { href: url, download: name });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* ---------- 판정 ---------- */
async function judge(who, key) {
  const papers = await open(SHEET.papers, key, 'papers:' + SHEET.id), n = papers.length;
  const slot = `panjeong:${SHEET.id}:${who}`;
  let state = { v: EMPTY.repeat(n), r: {}, at: '', now: 0 };
  try { const old = JSON.parse(localStorage.getItem(slot)); if (old?.v?.length === n) state = old; } catch { /* 저장된 판정이 없음 */ }
  document.getElementById('who').textContent = '판정자 ' + who;
  const say = el('p', { role: 'status' });
  const tell = (text, bad = false) => { say.textContent = text; say.classList.toggle('bad', bad); };
  const count = () => n - state.v.split(EMPTY).length + 1;
  function save() {
    state.at = new Date().toISOString();
    try { localStorage.setItem(slot, JSON.stringify(state)); tell('이 브라우저에 저장함.'); }
    catch { tell('이 브라우저에 저장하지 못함. 화면을 닫기 전에 판정 코드를 복사해 두어야 함.', true); }
  }
  const bar = el('i'), left = el('p', { className: 'fine' }), card = el('section', { className: 'paper', 'aria-live': 'polite' }), nums = el('div', { className: 'nums' });
  const code = () => seal({ p: who, v: state.v, r: state.r, at: state.at }, key, 'code:' + SHEET.id).then(s => MARK + s);
  const send = el('details', { id: 'send' }, el('summary', {}, '판정 보내기, 다른 기기에서 이어 하기'),
    items(['판정 코드를 복사해 연구 담당자에게 메신저나 메일로 보냄. 200편을 모두 마친 뒤 보내면 됨.', '같은 코드를 다른 기기의 이 화면에 붙여 넣으면 이어서 판정할 수 있음.', '다른 판정자에게는 보내지 않음.']),
    el('div', { className: 'acts' },
      el('button', { type: 'button', className: 'main', id: 'copyCode', onclick: async () => {
        const c = await code();
        try { await navigator.clipboard.writeText(c); tell(`판정 코드를 복사함. ${count()}편이 들어 있음.`); }
        catch { box.value = c; box.select(); tell('자동 복사가 막혀 있음. 아래 칸의 글자를 직접 복사해야 함.', true); } } }, '판정 코드 복사'),
      el('button', { type: 'button', id: 'saveCode', onclick: async () => download(`판정자${who}_판정코드.txt`, 'text/plain', await code()) }, '글자가 너무 길면 파일로 저장')),
    el('label', { className: 'stack' }, '이어서 할 판정 코드', el('textarea', { id: 'resume', spellcheck: false })),
    el('div', { className: 'acts' }, el('button', { type: 'button', id: 'load', onclick: async () => {
      try {
        const r = await readCode(box.value, key);
        if (r.p !== who) throw new Error(`판정자 ${r.p}의 코드임. 판정자 ${who}의 코드만 넣을 수 있음.`);
        if (count() && !confirm(`이 기기에 있는 ${count()}편의 판정을 코드의 판정으로 바꿈. 계속할까요?`)) return;
        state = { ...state, v: r.v, r: r.r, now: Math.max(0, r.v.indexOf(EMPTY)) }; box.value = ''; save(); draw();
      } catch (e) { tell(e.message, true); } } }, '코드에서 불러오기')));
  const box = send.querySelector('#resume');
  const go = i => { state.now = Math.min(n - 1, Math.max(0, i)); save(); draw(); card.querySelector('h2').focus({ preventScroll: true }); scrollTo({ top: card.offsetTop - 16 }); };
  const nextOpen = () => { const i = state.v.indexOf(EMPTY, state.now + 1); return i < 0 ? state.v.indexOf(EMPTY) : i; };
  function pick(c) {
    state.v = state.v.slice(0, state.now) + c + state.v.slice(state.now + 1);
    save(); progress();
  }
  function progress() {
    const d = count();
    bar.style.width = 100 * d / n + '%';
    const why = [...state.v].filter((c, i) => c === '2' && !state.r[i + 1]).length;
    left.textContent = `${n}편 중 ${d}편을 판정함.` + (why ? ` 미정 중 ${why}편은 사유가 비어 있음.` : '') + (d === n ? ' 모두 마침. 판정 코드를 보내면 됨.' : '');
    [...nums.children].forEach((b, i) => { b.className = state.v[i] === EMPTY ? '' : 'done'; if (i === state.now) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
      b.setAttribute('aria-label', `${i + 1}번, ${state.v[i] === EMPTY ? '아직 판정하지 않음' : CHOICE[state.v[i]]}`); });
  }
  function draw() {
    const i = state.now, [title, url] = papers[i];
    card.replaceChildren(
      el('p', { className: 'tag' }, `${i + 1} / ${n}`),
      el('h2', { tabIndex: -1, lang: 'en' }, title),
      el('p', {}, el('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, '논문 열기 ↗')),
      el('fieldset', {}, el('legend', {}, '두 분야 이상이 실제로 결합했는가'),
        CHOICE.map((t, c) => el('label', {}, el('input', { type: 'radio', name: 'choice', value: String(c), checked: state.v[i] === String(c), onchange: () => pick(String(c)) }), t))),
      el('label', { className: 'stack' }, '근거', el('textarea', { id: 'why', placeholder: '판단한 대목이나 미정으로 둔 까닭', value: state.r[i + 1] || '', maxLength: 600,
        oninput: e => { const t = e.target.value.trim(); if (t) state.r[i + 1] = t; else delete state.r[i + 1]; save(); progress(); } })),
      el('div', { className: 'acts' },
        el('button', { type: 'button', id: 'prev', disabled: !i, onclick: () => go(i - 1) }, '이전'),
        el('button', { type: 'button', id: 'next', className: 'main', disabled: i === n - 1, onclick: () => go(i + 1) }, '다음'),
        el('button', { type: 'button', id: 'skip', disabled: state.v.indexOf(EMPTY) < 0, onclick: () => go(nextOpen()) }, '남은 논문으로')));
    progress();
  }
  nums.append(...papers.map((_, i) => el('button', { type: 'button', onclick: () => go(i) }, String(i + 1))));
  addEventListener('keydown', e => {
    if (e.target.matches('textarea,input[type=text]') || e.metaKey || e.ctrlKey || e.altKey) return;
    if ('123'.includes(e.key)) { pick(String(e.key - 1)); draw(); }
    else if (e.key === 'ArrowRight' && !e.target.matches('[type=radio]')) go(state.now + 1);
    else if (e.key === 'ArrowLeft' && !e.target.matches('[type=radio]')) go(state.now - 1);
  });
  app.replaceChildren(el('h1', {}, '융복합 논문 판정'), el('div', { className: 'meter', 'aria-hidden': 'true' }, bar), left,
    el('details', { open: !count() }, el('summary', {}, '판정 기준'), items([
      '초록을 읽고, 필요하면 본문의 방법과 결과를 확인함.',
      '예: 두 분야의 개념·방법·자료가 연구 질문을 풀거나 결과를 해석하는 데 함께 쓰임.',
      '아니오: 한 분야가 배경 설명이나 단순 언급에 그침.',
      '미정: 자료가 부족하거나 경계가 모호함. 사유를 적음.',
      '저자와 소속은 판단 근거로 쓰지 않음. 다른 판정자와 상의하지 않음.',
      '숫자 1, 2, 3으로 고르고 화살표로 논문을 옮길 수 있음.'])),
    card, say, el('details', {}, el('summary', {}, '번호로 찾아가기'), nums), send);
  draw();
}

/* ---------- 합치기 ---------- */
function kappa(a, b) {
  const n = a.length, agree = [...a].filter((c, i) => c === b[i]).length / n;
  const chance = [0, 1, 2].reduce((s, c) => s + [...a].filter(x => x == c).length * [...b].filter(x => x == c).length, 0) / n / n;
  return { agree, kappa: chance === 1 ? NaN : (agree - chance) / (1 - chance) };
}
// 층을 지킨 재표집. 난수의 씨앗을 고정해 다시 열어도 같은 구간이 나옴.
function interval(rows, stat, times = 2000) {
  let s = 20261230; const rnd = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const cells = {}, out = []; for (const r of rows) (cells[r.cell] ??= []).push(r);
  const by = Object.values(cells);
  for (let k = 0; k < times; k++) { const v = stat(by.flatMap(g => g.map(() => g[Math.floor(rnd() * g.length)]))); if (Number.isFinite(v)) out.push(v); }
  out.sort((x, y) => x - y);
  return out.length < times * .9 ? null : [out[Math.floor(.025 * out.length)], out[Math.ceil(.975 * out.length) - 1]];
}
const weight = (rows, f) => rows.reduce((s, r) => s + (f(r) ? r.w : 0), 0);
const shareOf = c => rows => weight(rows, r => r.c === c) / weight(rows, () => true);
const yes = rows => weight(rows, r => r.c === '0') / weight(rows, r => r.c !== '2');

async function merge(key, mergeKey) {
  const papers = await open(SHEET.papers, key, 'papers:' + SHEET.id), n = papers.length, got = {};
  document.getElementById('who').textContent = '두 판정 합치기';
  const slot = `panjeong:${SHEET.id}:final`, out = el('section', { id: 'result' });
  let final = {}; try { final = JSON.parse(localStorage.getItem(slot)) || {}; } catch { /* 저장된 협의 결과가 없음 */ }
  const input = who => {
    const say = el('p', { role: 'status', id: 'say' + who }), box = el('textarea', { id: 'code' + who, spellcheck: false, placeholder: 'PANJEONG1. 로 시작하는 글자' });
    const take = async text => {
      delete got[who]; say.classList.remove('bad');
      if (!text.trim()) { say.textContent = ''; return show(); }
      try {
        const r = await readCode(text, key);
        if (r.p !== who) throw new Error(`판정자 ${r.p}의 코드임.`);
        got[who] = r; const left = r.v.split(EMPTY).length - 1;
        say.textContent = left ? `${n - left}편을 읽음. ${left}편이 아직 비어 있음.` : `${n}편을 모두 읽음.`;
      } catch (e) { say.textContent = e.message; say.classList.add('bad'); }
      show();
    };
    box.addEventListener('input', () => take(box.value));
    return el('div', {}, el('label', { className: 'stack' }, `판정자 ${who}의 코드`, box),
      el('div', { className: 'acts' }, el('label', { className: 'stack' }, '코드 파일로 받았을 때 ', el('input', { type: 'file', accept: '.txt', id: 'file' + who, onchange: async e => { if (e.target.files[0]) { box.value = await e.target.files[0].text(); take(box.value); } } }))), say);
  };
  let turn = 0;
  async function show() {
    const mine = ++turn;
    if (!got[1] || !got[2] || (got[1].v + got[2].v).includes(EMPTY)) {
      return out.replaceChildren(el('p', { className: 'fine' }, '두 사람이 모두 200편을 마쳐야 결과와 층이 열림.'));
    }
    const link = await open(SHEET.key, await importKey(mergeKey), 'key:' + SHEET.id);
    if (mine !== turn) return;
    const [a, b] = [got[1].v, got[2].v], { agree, kappa: k } = kappa(a, b), diff = [...a].map((c, i) => i).filter(i => a[i] !== b[i]);
    const parts = el('div');
    const rowsOf = v => link.map(([, layer, period, N, m], i) => ({ i, layer, cell: layer + period, w: N / m, c: v(i) }));
    const settle = i => a[i] === b[i] ? a[i] : final[i + 1] ?? '2';
    const span = (rows, f) => { const r = interval(rows, f); return pct(f(rows)) + (r ? ` (${pct(r[0])}~${pct(r[1])})` : ''); };
    function estimates() {
      const sets = [['판정자 1', rowsOf(i => a[i])], ['판정자 2', rowsOf(i => b[i])], ['협의 뒤', rowsOf(settle)]], end = sets[2][1], open_ = diff.filter(i => !(i + 1 in final)).length;
      parts.replaceChildren(
        el('h2', {}, '후보 전체로 되돌린 비중'), table('후보 전체로 되돌린 비중', ['판정', '예', '아니오', '미정', '예 / (예 + 아니오)'], sets.map(([t, r]) => [t, span(r, shareOf('0')), pct(shareOf('1')(r)), pct(shareOf('2')(r)), span(r, yes)])),
        el('p', { className: 'fine' }, `층과 시기로 나눈 12개 칸의 가중치를 곱해 1·2순위 분야 기준의 후보 ${fmt(SHEET.total)}편으로 되돌린 값임. 괄호는 칸 안에서 2,000번 다시 뽑은 95% 구간임.` + (open_ ? ` 협의하지 않은 ${open_}편은 미정으로 셈.` : '')),
        el('h2', {}, '드문 조합일수록 판정이 달라지는가'),
        table('조합의 드문 정도별 비교', ['조합', '논문', '예', '아니오', '미정', '예 / (예 + 아니오)'], ['흔한 결합', '중간', '뜻밖의 결합'].map(t => { const r = end.filter(x => x.layer === t), c = v => r.filter(x => x.c === v).length; return [t, r.length + '편', c('0') + '편', c('1') + '편', c('2') + '편', span(r, yes)]; })),
        el('p', { className: 'fine' }, '협의 뒤 판정임. 편수는 표본의 편수, 비율은 가중치를 곱한 값임. 이 표본은 1·2순위 분야 기준에서 뽑았으므로 초록과 참고문헌으로 다시 판정한 후보의 정확도로 읽기 어려움.'));
    }
    out.replaceChildren(
      el('h2', {}, '협의하기 전의 일치도'), table('일치도', ['항목', '값'], [['판정이 같은 논문', `${n - diff.length}/${n}편 (${pct(agree)})`], ['우연을 뺀 일치도(Cohen κ)', Number.isFinite(k) ? k.toFixed(2) : '계산 불가'],
        ['미정', `판정자 1 ${a.split('2').length - 1}편, 판정자 2 ${b.split('2').length - 1}편`]]),
      table('두 사람의 판정', ['판정자 1 ↓ 판정자 2 →', ...CHOICE], CHOICE.map((t, x) => [t, ...CHOICE.map((_, y) => [...a].filter((c, i) => c == x && b[i] == y).length + '편')])),
      parts,
      el('h2', {}, `판정이 다른 논문 ${diff.length}편`), el('p', { className: 'fine' }, '협의한 결과를 고르면 위의 표가 바뀜. 원래 판정은 바뀌지 않음. 협의해도 판단하기 어려우면 미정으로 둠.'),
      diff.length ? table('판정이 다른 논문', ['번호', '논문', '판정자 1', '판정자 2', '협의 결과'], diff.map(i => {
        const note = who => [CHOICE[got[who].v[i]], got[who].r[i + 1] ? el('small', {}, el('br'), got[who].r[i + 1]) : null];
        return [String(i + 1), el('a', { href: papers[i][1], target: '_blank', rel: 'noopener noreferrer' }, papers[i][0]), el('span', {}, note(1)), el('span', {}, note(2)),
          el('select', { 'aria-label': `${i + 1}번 협의 결과`, onchange: e => { if (e.target.value === '') delete final[i + 1]; else final[i + 1] = e.target.value; localStorage.setItem(slot, JSON.stringify(final)); estimates(); } },
            el('option', { value: '' }, '협의 전'), CHOICE.map((t, c) => el('option', { value: String(c), selected: final[i + 1] === String(c) }, t)))];
      }), [1, 2, 3]) : null,
      el('div', { className: 'acts' }, el('button', { type: 'button', id: 'saveAll', onclick: () => {
        const q = x => `"${String(x ?? '').replace(/^[=+\-@]/, "'$&").replaceAll('"', '""')}"`;
        download('판정_합친표.csv', 'text/csv', '\uFEFF' + [['번호', '제목', '링크', 'OpenAlex ID', '층', '시기', '가중치', '판정자 1', '근거 1', '판정자 2', '근거 2', '협의 뒤'],
          ...link.map(([wid, layer, period, N, m], i) => [i + 1, papers[i][0], papers[i][1], wid, layer, period, (N / m).toFixed(2), CHOICE[a[i]], got[1].r[i + 1], CHOICE[b[i]], got[2].r[i + 1], a[i] !== b[i] && !(i + 1 in final) ? '협의 전' : CHOICE[settle(i)]])].map(r => r.map(q).join(',')).join('\r\n'));
      } }, '합친 표 저장(CSV)')));
    estimates();
  }
  app.replaceChildren(el('h1', {}, '두 판정 합치기'), items(['두 판정자가 보낸 판정 코드를 붙여 넣음. 모든 계산은 이 브라우저 안에서 함.', '둘 다 200편을 마치기 전에는 어느 층에서 뽑힌 논문인지 보이지 않음.']),
    el('div', { className: 'halves' }, input(1), input(2)), out);
  show();
}

(async () => {
  try {
    if (!window.crypto?.subtle || typeof DecompressionStream !== 'function') throw new Error('이 브라우저에서는 판정 화면을 열 수 없음. 최신 브라우저에서 HTTPS 주소로 열어야 함.');
    if (!SHEET || !args.get('k')) throw new Error('판정 링크로 열어야 함. 링크는 비공개 노트의 문서 03에 있음.');
    const key = await importKey(args.get('k')), who = Number(args.get('p'));
    if (args.get('m')) await merge(key, args.get('m'));
    else if (who === 1 || who === 2) await judge(who, key);
    else throw new Error('판정자 번호가 없는 링크임.');
  } catch (e) {
    app.replaceChildren(el('h1', {}, '융복합 논문 판정'), el('p', { role: 'status', className: 'bad' }, /[가-힣]/.test(e.message) ? e.message : '링크가 올바르지 않음. 주소 전체를 다시 복사해 열어야 함.'));
  }
  addEventListener('hashchange', () => location.reload());
})();
})();
