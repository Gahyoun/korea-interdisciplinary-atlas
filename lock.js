(() => {
  'use strict';
  // vault.js는 암호문만 담음. 창을 열 때 불러오고, 복호화는 이 브라우저 안에서만 함.
  const MARK = '\n\n## 기존 노트 원문\n\n';
  let source = null;

  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }

  function loadVault() {
    if (typeof window.NOTE_VAULT === 'string') return Promise.resolve(window.NOTE_VAULT);
    source ??= new Promise((resolve, reject) => {
      const script = node('script');
      const fail = () => { source = null; script.remove(); reject(new Error('missing')); };
      script.src = 'vault.js';
      script.onload = () => typeof window.NOTE_VAULT === 'string' ? resolve(window.NOTE_VAULT) : fail();
      script.onerror = fail;
      document.head.append(script);
    });
    return source;
  }

  async function readVault(password, file) {
    if (file && file.size > 32 * 1024 * 1024) throw new Error('size');
    const encoded = file ? null : await loadVault();
    const keyInput = new TextEncoder().encode(password);
    let plain;
    try {
      const bytes = file ? new Uint8Array(await file.arrayBuffer()) : Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
      if (bytes.length <= 52 || new TextDecoder().decode(bytes.subarray(0, 8)) !== 'RNVAULT1') throw new Error('missing');
      const material = await crypto.subtle.importKey('raw', keyInput, 'PBKDF2', false, ['deriveKey']);
      const key = await crypto.subtle.deriveKey({
        name: 'PBKDF2', salt: bytes.subarray(8, 24), iterations: 600000, hash: 'SHA-256'
      }, material, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
      plain = new Uint8Array(await crypto.subtle.decrypt({
        name: 'AES-GCM', iv: bytes.subarray(24, 36), additionalData: bytes.subarray(0, 36), tagLength: 128
      }, key, bytes.subarray(36)));
      const docs = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(plain));
      if (!Array.isArray(docs) || !docs.length || !docs.every(x => typeof x === 'string')) throw new Error('format');
      return docs;
    } finally {
      keyInput.fill(0);
      if (plain) plain.fill(0);
    }
  }

  // 노트의 마크다운은 글자로만 옮김. HTML 해석, 외부 자원 불러오기는 하지 않음.
  function inline(el, text) {
    for (const part of text.split(/(\*\*[^*]+\*\*|\x60[^\x60]+\x60)/)) {
      if (/^\*\*.+\*\*$/.test(part)) el.append(node('b', part.slice(2, -2)));
      else if (/^\x60.+\x60$/.test(part)) el.append(node('code', part.slice(1, -1)));
      else if (part) el.append(part);
    }
    return el;
  }
  function tableOf(lines) {
    const rows = lines.filter(line => !/^\s*\|[\s:|-]+\|\s*$/.test(line))
      .map(line => line.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(cell => cell.trim().replaceAll('\\|', '|')));
    const wrap = node('div', undefined, 'scroll'), table = node('table'), head = node('thead'), body = node('tbody');
    wrap.tabIndex = 0;
    const wordy = cell => cell && !/^[-+−±<>≤≥~≈]?\s?\d/.test(cell);
    const textual = (rows[0] ?? []).map((_, j) => rows.slice(1).some(cells => wordy(cells[j])));
    rows.forEach((cells, i) => {
      const row = node('tr');
      cells.forEach((cell, j) => {
        const el = inline(node(i && j ? 'td' : 'th'), cell);
        if (j && textual[j]) el.className = 'text';
        row.append(el);
      });
      (i ? body : head).append(row);
    });
    table.append(head, body);
    wrap.append(table);
    return wrap;
  }
  function blocks(content) {
    const out = document.createDocumentFragment();
    let lists = [], held = [], kind = '';
    const flush = () => {
      if (held.length) out.append(kind === 'table' ? tableOf(held) : node('pre', held.join('\n')));
      held = [];
      kind = '';
    };
    for (const line of content.split(/\r?\n/)) {
      const fence = /^\s*(?:\x60{3}|~{3}|\$\$\s*$)/.test(line);
      if (kind === 'code') { if (fence) flush(); else held.push(line); continue; }
      if (/^\s*\|/.test(line)) { lists = []; kind = 'table'; held.push(line); continue; }
      flush();
      if (fence) { lists = []; kind = 'code'; continue; }
      const heading = line.match(/^(#{1,6})\s+(.+)/), item = line.match(/^(\s*)(?:[-*+]|\d+[.)])\s+(.*)/);
      if (heading) {
        lists = [];
        out.append(inline(node('h' + Math.min(5, heading[1].length + 2)), heading[2]));
      } else if (item) {
        const depth = item[1].replaceAll('\t', '  ').length;
        while (lists.length && lists.at(-1).depth > depth) lists.pop();
        if (!lists.length || lists.at(-1).depth < depth) {
          const parent = lists.at(-1)?.el.lastElementChild ?? out;
          const el = node('ul', undefined, lists.length ? '' : 'items');
          parent.append(el);
          lists.push({ depth, el });
        }
        lists.at(-1).el.append(inline(node('li'), item[2]));
      } else if (!line.trim()) continue;
      else if (/^\s*(?:-{3,}|\*{3,})\s*$/.test(line)) lists = [];
      else if (lists.length && /^\s{2,}/.test(line)) inline(lists.at(-1).el.lastElementChild, ' ' + line.trim());
      else { lists = []; out.append(inline(node('p'), line.trim())); }
    }
    flush();
    return out;
  }
  function render(panel, content) {
    const [body, before] = content.split(MARK);
    panel.replaceChildren(blocks(body));
    if (before) {
      const box = node('details');
      box.append(node('summary', '이전 연구 노트 원문'), blocks(before));
      panel.append(box);
    }
    panel.scrollTop = 0;
  }

  function openReader() {
    if (document.querySelector('dialog.note-reader')) return;
    const dialog = node('dialog', undefined, 'note-reader');
    dialog.setAttribute('aria-labelledby', 'nr-title');
    const head = node('div', undefined, 'nr-head');
    const title = node('h2', '비공개 노트');
    title.id = 'nr-title';
    const close = node('button', '닫기');
    close.type = 'button';
    close.addEventListener('click', () => dialog.close());
    head.append(title, close);
    const form = node('form');
    form.autocomplete = 'off';
    const label = node('label', '암호');
    const pass = node('input');
    pass.type = 'password';
    pass.autocomplete = 'off';
    pass.required = true;
    label.append(pass);
    const submit = node('button', '열기');
    submit.type = 'submit';
    const status = node('p');
    status.setAttribute('role', 'status');
    const local = node('details', undefined, 'nr-file');
    const fileLabel = node('label', '암호화 파일 선택');
    const file = node('input');
    file.type = 'file';
    file.accept = '.vault';
    fileLabel.append(file);
    local.append(node('summary', '이 기기의 최신 노트 열기 (.vault)'), fileLabel);
    form.append(node('p', '파일을 선택하지 않으면 사이트 보관본이 열림. 파일과 암호는 이 브라우저에서만 처리함. 창을 닫으면 다시 잠김.'), local, label, submit, status);
    if (!window.crypto?.subtle) {
      status.textContent = '이 브라우저에서는 노트를 열 수 없습니다. HTTPS 주소에서 다시 열어 주세요.';
      submit.disabled = true;
    }
    dialog.append(head, form);
    document.body.append(dialog);
    let docs = null;
    dialog.addEventListener('close', () => {
      docs = null;
      pass.value = '';
      dialog.replaceChildren();
      dialog.remove();
    }, { once: true });

    form.addEventListener('submit', async event => {
      event.preventDefault();
      if (submit.disabled) return;
      submit.disabled = true;
      status.textContent = '여는 중…';
      try {
        const fromFile = Boolean(file.files.length);
        const pending = readVault(pass.value, file.files[0]);
        file.disabled = true;
        pass.value = '';
        const loaded = await pending;
        if (!dialog.open) return;
        docs = loaded;
        const tabs = node('div', undefined, 'nr-tabs');
        tabs.setAttribute('role', 'tablist');
        tabs.setAttribute('aria-label', '문서 선택');
        const panel = node('article');
        panel.id = 'nr-content';
        panel.tabIndex = 0;
        panel.setAttribute('role', 'tabpanel');
        const select = index => {
          if (!docs) return;
          Array.from(tabs.children).forEach((tab, i) => {
            tab.setAttribute('aria-selected', String(i === index));
            tab.tabIndex = i === index ? 0 : -1;
          });
          panel.setAttribute('aria-labelledby', 'nr-tab-' + index);
          render(panel, docs[index]);
          if (!fromFile) panel.prepend(node('p', '기존 보관본 · 단일·인접 분야까지 포함한 연구비 비교가 들어 있음. 비인접 기준의 최신 분석은 기기에 보관한 파일에서 확인함.', 'nr-version'));
          tabs.children[index].focus();
        };
        docs.forEach((doc, i) => {
          const name = doc.match(/^#\s+(.+)/m)?.[1] ?? '문서';
          const tab = node('button', String(i + 1).padStart(2, '0') + ' ' + name);
          tab.id = 'nr-tab-' + i;
          tab.type = 'button';
          tab.setAttribute('role', 'tab');
          tab.setAttribute('aria-controls', panel.id);
          tab.addEventListener('click', () => select(i));
          tab.addEventListener('keydown', e => {
            const n = docs.length;
            const next = { ArrowRight: (i + 1) % n, ArrowLeft: (i + n - 1) % n, Home: 0, End: n - 1 }[e.key];
            if (typeof next === 'number') { e.preventDefault(); select(next); }
          });
          tabs.append(tab);
        });
        dialog.classList.add('reading');
        form.replaceWith(tabs, panel);
        select(0);
      } catch (error) {
        if (!dialog.open) return;
        file.disabled = false;
        status.textContent = error.message === 'size' ? '32MB 이하의 노트 파일을 선택해 주세요.' : error.message === 'missing'
          ? '암호화 노트를 찾을 수 없습니다. 파일을 확인해 주세요.'
          : '암호 또는 노트 파일을 확인해 주세요.';
        submit.disabled = false;
        pass.focus();
      }
    });
    dialog.showModal();
    pass.focus();
  }
  function start() {
    document.querySelectorAll('[data-unlock]').forEach(button => button.addEventListener('click', openReader));
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
