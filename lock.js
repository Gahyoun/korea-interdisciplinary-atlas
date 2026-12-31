(() => {
  'use strict';
  // vault.js는 암호문만 담음. 창을 열 때 불러오고, 복호화는 이 브라우저 안에서만 함.
  const MARK = '\n\n## 기존 노트 원문\n\n';
  const wait = {};

  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }

  function load(src, name) {
    if (window[name]) return Promise.resolve(window[name]);
    return wait[name] ??= new Promise((resolve, reject) => {
      const script = node('script');
      const fail = () => { delete wait[name]; script.remove(); reject(new Error('missing')); };
      script.src = src;
      script.onload = () => window[name] ? resolve(window[name]) : fail();
      script.onerror = fail;
      document.head.append(script);
    });
  }

  async function readVault(password) {
    const [encoded] = await Promise.all([load('vault.js?v=fund1', 'NOTE_VAULT'), load('note-figures.js?v=online1', 'NOTE_FIGURES')]);
    const keyInput = new TextEncoder().encode(password);
    let plain;
    try {
      const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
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
      // 마지막 항목이 JSON이면 그림과 판정 링크에 쓸 자료임.
      const data = docs.at(-1).startsWith('{') ? JSON.parse(docs.pop()) : {};
      return { docs, data };
    } finally {
      keyInput.fill(0);
      if (plain) plain.fill(0);
    }
  }

  // 노트의 마크다운은 글자로만 옮김. HTML 해석, 외부 자원 불러오기는 하지 않음. 링크는 https 주소만 살림.
  function inline(el, text) {
    for (const part of text.split(/(\*\*[^*]+\*\*|\x60[^\x60]+\x60|\[[^\]]+\]\(https:\/\/[^\s)]+\))/)) {
      if (/^\*\*.+\*\*$/.test(part)) el.append(node('b', part.slice(2, -2)));
      else if (/^\x60.+\x60$/.test(part)) el.append(node('code', part.slice(1, -1)));
      else if (/^\[.+\]\(https:/.test(part)) {
        const [, name, url] = part.match(/^\[(.+)\]\((.+)\)$/), link = node('a', name);
        link.href = url;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        el.append(link);
      } else if (part) el.append(part);
    }
    return el;
  }
  function tableOf(lines) {
    const rows = lines.filter(line => !/^\s*\|[\s:|-]+\|\s*$/.test(line))
      .map(line => line.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(cell => cell.trim().replaceAll('\\|', '|')));
    const wrap = node('div', undefined, 'scroll'), table = node('table'), head = node('thead'), body = node('tbody');
    wrap.tabIndex = 0;
    const wordy = cell => cell && cell !== '—' && !/^[-+−±<>≤≥~≈]?\s?\d/.test(cell);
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
  function blocks(content, data) {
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
      const figure = line.match(/^\{\{(.+)\}\}$/);
      if (figure) {
        lists = [];
        const box = node('div', undefined, 'nr-figure');
        out.append(box);
        window.NOTE_FIGURES[figure[1]]?.(box, data);
        continue;
      }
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
  function render(panel, content, data) {
    const [body, before] = content.split(MARK);
    panel.replaceChildren(blocks(body, data));
    if (before) {
      const box = node('details');
      box.append(node('summary', '이전 연구 노트 원문'), blocks(before, data));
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
    form.append(node('p', '최신 노트가 사이트에 암호문으로 들어 있음. 암호만 넣으면 열림. 푸는 일은 이 브라우저 안에서만 하고, 창을 닫으면 다시 잠김.'), label, submit, status);
    if (!window.crypto?.subtle) {
      status.textContent = '이 브라우저에서는 노트를 열 수 없습니다. HTTPS 주소에서 다시 열어 주세요.';
      submit.disabled = true;
    }
    dialog.append(head, form);
    document.body.append(dialog);
    let docs = null, data = null;
    dialog.addEventListener('close', () => {
      docs = data = null;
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
        const pending = readVault(pass.value);
        pass.value = '';
        const loaded = await pending;
        if (!dialog.open) return;
        ({ docs, data } = loaded);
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
          render(panel, docs[index], data);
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
        status.textContent = error.message === 'missing' ? '노트를 불러오지 못했습니다. 연결을 확인하고 다시 눌러 주세요.' : '암호가 맞지 않습니다. 다시 입력해 주세요.';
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
