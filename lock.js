(() => {
  'use strict';
  const limit = 32 * 1024 * 1024;
  const css = `
    dialog.note-reader {width:min(57rem,94vw); max-width:94vw; max-height:91dvh; padding:0;
      border:1px solid #c7d3e7; border-radius:0; margin:auto; background:white; color:#0a1a4a;
      box-sizing:border-box; box-shadow:0 1rem 5rem #0a1a4a2b; font:1.6rem/1.75 "Nanum Gothic",sans-serif}
    dialog.note-reader[open] {display:flex; flex-direction:column}
    dialog.note-reader::backdrop {background:#0a1a4a73}
    dialog.note-reader.reading {width:min(104rem,94vw); height:88dvh}
    .note-reader * {box-sizing:border-box}
    .note-reader .nr-head,.note-reader .nr-tabs {display:flex;align-items:center;gap:.8rem;padding:1.4rem 2.4rem;
      border-bottom:1px solid #dce3ee;flex:none}
    .note-reader .nr-head h2 {margin:0 auto 0 0;color:#0a1a4a;font-size:2.1rem}
    .note-reader button,.note-reader input {font:inherit;letter-spacing:normal;min-height:4.4rem;
      color:#0a1a4a;background:white;border:1px solid #96accb;border-radius:0;padding:.7rem 1.4rem}
    .note-reader button {cursor:pointer;font-weight:700}
    .note-reader button:hover {border-color:#1446a0;background:#eef4ff}
    .note-reader button:focus-visible,.note-reader input:focus-visible,.note-reader article:focus-visible {
      outline:3px solid #3975d4;outline-offset:2px}
    .note-reader button[type=submit],.note-reader [role=tab][aria-selected=true] {
      color:white;background:#1446a0;border:1px solid #1446a0}
    .note-reader button:disabled {cursor:wait;opacity:.65}
    .note-reader form {display:grid;gap:1.6rem;padding:2.4rem;overflow:auto}
    .note-reader label {display:grid;gap:.6rem;font-weight:700;min-width:0}
    .note-reader input {width:100%;min-width:0;font-weight:400}
    .note-reader input::file-selector-button {margin-right:1rem;background:#eef4ff;color:#1446a0;
      font:inherit;border:none;padding:.4rem 1rem;border-radius:0;cursor:pointer}
    .note-reader p {margin:0;color:#344568;font-size:1.55rem}
    .note-reader [role=status] {min-height:2.5rem;color:#9a3131}
    .note-reader .nr-tabs {overflow-x:auto;padding:.9rem 2.4rem}
    .note-reader .nr-tabs button {white-space:nowrap}
    .note-reader article {padding:2.4rem 3.2rem;overflow:auto;overscroll-behavior:contain;
      min-height:0;word-break:keep-all;overflow-wrap:anywhere;line-height:1.85;flex:1;background:white}
    .note-reader article p {white-space:pre-wrap;margin:.5rem 0;color:#202e4c;font-size:1.65rem}
    .note-reader article h3,.note-reader article h4 {font-size:2rem;color:#0a1a4a;margin:2.4rem 0 1rem}
    .note-reader article h3:first-child {margin-top:0}
    .note-reader article h4 {font-size:1.8rem;color:#1446a0}
    .note-reader pre {white-space:pre;overflow:auto;background:#f5f8fc;padding:1.2rem;
      font:1.45rem/1.7 ui-monospace,monospace; color:#233c69;border-radius:0}
    @media(max-width:600px){.note-reader article,.note-reader form,.note-reader .nr-head,.note-reader .nr-tabs{padding:1.4rem}}
  `;

  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }

  async function readVault(file, password) {
    if (!file || file.size <= 52 || file.size > limit) throw new Error();
    const bytes = new Uint8Array(await file.arrayBuffer());
    if (String.fromCharCode(...bytes.subarray(0, 8)) !== 'RNVAULT1') throw new Error();
    const keyInput = new TextEncoder().encode(password);
    let plain;
    try {
      const material = await crypto.subtle.importKey('raw', keyInput, 'PBKDF2', false, ['deriveKey']);
      const key = await crypto.subtle.deriveKey({
        name: 'PBKDF2', salt: bytes.subarray(8, 24), iterations: 600000, hash: 'SHA-256'
      }, material, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
      plain = new Uint8Array(await crypto.subtle.decrypt({
        name: 'AES-GCM', iv: bytes.subarray(24, 36), additionalData: bytes.subarray(0, 36), tagLength: 128
      }, key, bytes.subarray(36)));
      const docs = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(plain));
      if (!Array.isArray(docs) || docs.length !== 3 || !docs.every(x => typeof x === 'string')) throw new Error();
      return docs;
    } finally {
      keyInput.fill(0);
      if (plain) plain.fill(0);
    }
  }

  // Untrusted Markdown stays text. No HTML parser, link expansion, embeds or external renderers.
  function render(panel, content) {
    const fragment = document.createDocumentFragment();
    let block = [], code = false;
    function flush() {
      if (block.length) fragment.append(node('pre', block.join('\n')));
      block = [];
    }
    for (const line of content.split(/\r?\n/)) {
      if (/^\s*(?:\x60{3}|~{3})/.test(line)) { flush(); code = !code; continue; }
      if (code || /^\s*\|/.test(line)) { block.push(line); continue; }
      flush();
      const heading = line.match(/^(#{1,6})\s+(.+)/);
      if (heading) fragment.append(node(heading[1].length === 1 ? 'h3' : 'h4', heading[2]));
      else if (line.trim()) fragment.append(node('p', line.replace(/^(\s*)[-*+]\s+/, '$1• ')));
    }
    flush();
    panel.replaceChildren(fragment);
    panel.scrollTop = 0;
  }

  function openReader() {
    if (document.querySelector('dialog.note-reader')) return;
    const dialog = node('dialog', undefined, 'note-reader');
    dialog.setAttribute('aria-labelledby', 'nr-title');
    const head = node('div', undefined, 'nr-head');
    const title = node('h2', '연구 노트 열람');
    title.id = 'nr-title';
    const close = node('button', '닫기');
    close.type = 'button';
    close.addEventListener('click', () => dialog.close());
    head.append(title, close);
    const form = node('form');
    form.autocomplete = 'off';
    const fileLabel = node('label', '암호화 파일');
    const file = node('input');
    file.type = 'file';
    file.accept = '.vault';
    file.required = true;
    fileLabel.append(file);
    const passLabel = node('label', '암호');
    const pass = node('input');
    pass.type = 'password';
    pass.autocomplete = 'off';
    pass.required = true;
    passLabel.append(pass);
    const submit = node('button', '열기');
    submit.type = 'submit';
    const status = node('p');
    status.setAttribute('role', 'status');
    form.append(node('p', '암호화 파일과 비밀번호는 현재 브라우저에서만 사용함. 창을 닫으면 다시 잠김.'),
      fileLabel, passLabel, submit, status);
    if (!window.crypto?.subtle) {
      status.textContent = '이 브라우저에서는 복호화를 사용할 수 없습니다. HTTPS 환경에서 다시 열어 주세요.';
      submit.disabled = true;
    }
    dialog.append(node('style', css), head, form);
    document.body.append(dialog);
    let docs = null;
    dialog.addEventListener('close', () => {
      docs = null;
      pass.value = '';
      file.value = '';
      dialog.replaceChildren();
      dialog.remove();
    }, { once: true });

    form.addEventListener('submit', async e => {
      e.preventDefault();
      if (submit.disabled) return;
      submit.disabled = true;
      status.textContent = '파일 확인 중…';
      try {
        const pending = readVault(file.files[0], pass.value);
        pass.value = '';
        const loaded = await pending;
        if (!dialog.open) return;
        docs = loaded;
        file.value = '';
        const tabs = node('div', undefined, 'nr-tabs');
        tabs.setAttribute('role', 'tablist');
        tabs.setAttribute('aria-label', '문서 선택');
        const panel = node('article');
        panel.id = 'nr-content';
        panel.tabIndex = 0;
        panel.setAttribute('role', 'tabpanel');
        function select(index) {
          if (!docs) return;
          Array.from(tabs.children).forEach((tab, i) => {
            tab.setAttribute('aria-selected', String(i === index));
            tab.tabIndex = i === index ? 0 : -1;
          });
          const active = tabs.children[index];
          panel.setAttribute('aria-labelledby', active.id);
          render(panel, docs[index]);
          active.focus();
        }
        for (let i = 0; i < 3; i++) {
          const tab = node('button', '문서 0' + (i + 1));
          tab.id = 'nr-tab-' + i;
          tab.type = 'button';
          tab.setAttribute('role', 'tab');
          tab.setAttribute('aria-controls', panel.id);
          tab.addEventListener('click', () => select(i));
          tab.addEventListener('keydown', event => {
            const next = { ArrowRight: (i + 1) % 3, ArrowLeft: (i + 2) % 3, Home: 0, End: 2 }[event.key];
            if (typeof next === 'number') { event.preventDefault(); select(next); }
          });
          tabs.append(tab);
        }
        dialog.classList.add('reading');
        form.replaceWith(tabs, panel);
        select(0);
      } catch {
        if (!dialog.open) return;
        status.textContent = '열 수 없는 파일이거나 암호가 일치하지 않습니다.';
        submit.disabled = false;
        pass.focus();
      }
    });
    dialog.showModal();
    file.focus();
  }
  function start() {
    document.getElementById('unlock')?.addEventListener('click', event => {
      event.preventDefault();
      openReader();
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
