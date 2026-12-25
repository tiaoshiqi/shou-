// content.js —— 适配 lab.shou.edu.cn「安全视频」：批量提交阅读记录
(function () {
  const api = (typeof browser !== 'undefined') ? browser : chrome;
  const SITE_RE = /^https?:\/\/lab\.shou\.edu\.cn\//;
  const LIST_PATH = '/web/emergency_plan.do?planType=10';
  const SAVE_PATH = '/emergency_plan/addEmergencyPlanUser.do';

  let pending = new Map();
  let seq = 0;
  let running = false;
  let stopFlag = false;

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const DELAY_MS = 1500;   // 服务器连续快速请求会断连，逐条之间留间隔
  const MAX_RETRY = 3;

  // 页面右下角进度条，关掉弹窗也能看到
  function overlay(text) {
    try {
      let el = document.getElementById('__shou_status__');
      if (!el) {
        el = document.createElement('div');
        el.id = '__shou_status__';
        el.style.cssText = 'position:fixed;right:12px;bottom:12px;z-index:2147483647;background:#1e232b;color:#ffd479;padding:6px 10px;border-radius:6px;font:12px/1.4 "Microsoft YaHei",sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.4);';
        document.documentElement.appendChild(el);
      }
      el.textContent = text;
    } catch (e) {}
  }

  // ---------- 与页面主世界 hook.js 通信 ----------
  window.addEventListener('message', function (ev) {
    const d = ev.data;
    if (!d || d.source !== 'shou-hook' || d.type !== 'reply') return;
    const p = pending.get(d.id);
    if (!p) return;
    pending.delete(d.id);
    if (d.ok) p.resolve(d.data);
    else p.reject(new Error(d.error || 'hook failed'));
  });

  function callHook(cmd, payload) {
    return new Promise((resolve, reject) => {
      const id = ++seq;
      pending.set(id, { resolve, reject });
      window.postMessage({ source: 'shou-cmd', id, cmd, ...payload }, '*');
      setTimeout(() => {
        if (pending.has(id)) {
          pending.delete(id);
          reject(new Error('hook timeout: ' + cmd));
        }
      }, 30000);
    });
  }

  async function fetchDoc(url) {
    const html = await callHook('fetchText', { url });
    return new DOMParser().parseFromString(html, 'text/html');
  }

  // ---------- 解析列表页 ----------
  function parseCategories(doc) {
    const out = [];
    doc.querySelectorAll('[onclick]').forEach((el) => {
      const m = /toEmergencyPlan\(\s*['"](\d+)['"]\s*\)/.exec(el.getAttribute('onclick') || '');
      if (m) out.push({ id: m[1], name: (el.textContent || '').trim() });
    });
    const seen = new Set();
    return out.filter((c) => {
      if (seen.has(c.id)) return false;
      seen.add(c.id);
      return true;
    });
  }

  function parseItems(doc) {
    const out = [];
    doc.querySelectorAll('a[href*="detailOption"]').forEach((a) => {
      const href = a.getAttribute('href') || '';
      const m = /detailOption\(\s*['"]([^'"]+)['"]\s*,\s*['"]([^'"]+)['"]\s*\)/.exec(href);
      if (!m) return;
      const li = a.closest('li');
      const txt = li ? (li.innerText || li.textContent || '') : '';
      const read = /已读/.test(txt) && !/未读/.test(txt);
      out.push({ id: m[1], type: m[2], title: (a.textContent || '').trim(), read });
    });
    return out;
  }

  // 分类列表可能分页：#pagesize 是总页数，也可从“页次 1/2”文本兜底
  function pageCountOf(doc) {
    let n = 1;
    const inp = doc.querySelector('input#pagesize');
    if (inp && inp.value) {
      const v = parseInt(inp.value, 10);
      if (v > 0) n = v;
    }
    if (n === 1) {
      const m = /页次\s*\d+\s*\/\s*(\d+)/.exec(doc.body ? (doc.body.innerText || doc.body.textContent || '') : '');
      if (m) n = parseInt(m[1], 10) || 1;
    }
    return n;
  }

  function withParam(url, key, val) {
    try {
      const u = new URL(url, location.href);
      u.searchParams.set(key, val);
      return u.href;
    } catch (e) {
      return url + (url.includes('?') ? '&' : '?') + key + '=' + val;
    }
  }

  // ---------- 会话存储 ----------
  async function getSession() {
    const st = await api.storage.local.get(['session']);
    return st.session || null;
  }
  async function saveSession(s) {
    s.updatedAt = Date.now();
    await api.storage.local.set({ session: s });
    overlay('SHOU 刷课 ' + (s.done || 0) + '/' + (s.total || 0) +
            (s.errors ? ' 错误' + s.errors : '') + (s.running ? ' 运行中' : ' 已结束'));
  }

  // ---------- 核心：收集未读 → 逐条提交阅读记录 ----------
  async function run(mode) {
    if (running) return;
    if (!SITE_RE.test(location.href)) return;
    running = true;
    stopFlag = false;

    const session = {
      running: true,
      mode,
      done: 0,
      total: 0,
      errors: 0,
      lastTitle: '',
      lastError: '',
      log: [],
      startedAt: Date.now(),
      updatedAt: Date.now()
    };
    await saveSession(session);

    try {
      // 1) 决定要抓的分类页
      let listUrls = [];
      if (mode === 'current') {
        listUrls = [location.href.includes('/web/emergency_plan.do') ? location.href : LIST_PATH];
      } else {
        const baseDoc = await fetchDoc(LIST_PATH);
        const cats = parseCategories(baseDoc);
        if (cats.length) {
          listUrls = cats.map((c) => LIST_PATH + '&equcategory=' + encodeURIComponent(c.id));
        } else {
          listUrls = [LIST_PATH];
        }
      }

      // 2) 收集未读条目（每个分类按 #pagesize 翻页）
      const collected = [];
      for (const baseUrl of listUrls) {
        if (stopFlag) break;
        let url = baseUrl;
        let page = 1;
        let totalPages = 1;
        do {
          if (stopFlag) break;
          try {
            const doc = await fetchDoc(url);
            parseItems(doc).forEach((it) => { if (!it.read) collected.push(it); });
            if (page === 1) totalPages = pageCountOf(doc);
          } catch (e) {
            session.errors++;
            session.lastError = '列表读取失败: ' + (e.message || e);
            break;
          }
          page++;
          if (page <= totalPages) {
            url = withParam(baseUrl, 'curpage', page);
            await sleep(300);
          }
        } while (page <= totalPages);
      }
      const seen = new Set();
      const items = collected.filter((it) => {
        if (seen.has(it.id)) return false;
        seen.add(it.id);
        return true;
      });
      session.total = items.length;
      await saveSession(session);

      // 3) 逐条提交 addEmergencyPlanUser.do（与页面“关闭”按钮同一请求）
      //    每条间隔 DELAY_MS；失败重试 MAX_RETRY 次
      for (const it of items) {
        if (stopFlag) break;
        let ok = false;
        let lastErr = '';
        for (let attempt = 1; attempt <= MAX_RETRY && !stopFlag; attempt++) {
          try {
            const data = 'id=' + encodeURIComponent(it.id) + '&type=' + encodeURIComponent(it.type);
            const res = await callHook('postForm', { url: SAVE_PATH, data });
            if (String(res || '').trim() === 'ok') {
              ok = true;
              break;
            }
            lastErr = '返回: ' + String(res || '').slice(0, 80);
          } catch (e) {
            lastErr = String(e.message || e);
          }
          if (attempt < MAX_RETRY) await sleep(2000 * attempt);
        }

        if (ok) {
          session.done++;
          session.lastTitle = it.title;
        } else {
          session.errors++;
          session.lastError = lastErr;
        }
        session.log = (session.log || []).concat([{ t: Date.now(), title: it.title, ok }]).slice(-50);
        await saveSession(session);
        if (!stopFlag) await sleep(DELAY_MS);
      }

      session.running = false;
      session.finishedAt = Date.now();
      await saveSession(session);
    } catch (e) {
      session.running = false;
      session.finishedAt = Date.now();
      session.lastError = String(e.message || e);
      await saveSession(session);
    } finally {
      running = false;
    }
  }

  // ---------- 考试页：题库采集 / 自动答题 ----------
  function answerTokens(li) {
    const qtype = li.getAttribute('qtype') || '';
    let ans = (li.getAttribute('qanswer') || '').trim();
    if (!ans) {
      const i = [...li.querySelectorAll('i')].find((x) => (x.textContent || '').includes('正确答案'));
      if (i) {
        const m = /正确答案[：:]\s*([^。]+)/.exec(i.textContent || '');
        if (m) ans = m[1].trim();
      }
    }
    if (!ans) return [];
    if (/^[对错]$/.test(ans)) return [ans === '对' ? 'T' : 'F'];
    if (qtype === '2' && /^[A-Z]+$/.test(ans)) return ans.split('');
    return ans.split(/[^A-Za-z0-9]+/).filter(Boolean);
  }

  function examBank() {
    const out = [];
    document.querySelectorAll('#exam_content .cu li[qid]').forEach((li) => {
      const qtype = li.getAttribute('qtype') || '';
      const p = li.querySelector('p');
      const raw = p ? (p.innerText || p.textContent || '') : '';
      const m = /^\s*(\d+)\s*[:：]\s*([\s\S]*)$/.exec(raw);
      const options = [];
      li.querySelectorAll('.itemoption').forEach((div) => {
        const inp = div.querySelector('input');
        const span = div.querySelector('span');
        if (!inp) return;
        options.push({ value: inp.value || '', text: (span ? span.textContent : '').trim() });
      });
      let explanation = '';
      [...li.querySelectorAll('i')].forEach((i) => {
        const t = (i.textContent || '').trim();
        if (t.includes('正确答案') && !explanation) {
          const em = /解析[：:]?\s*([\s\S]*)$/.exec(t);
          if (em) explanation = em[1].trim();
        }
      });
      out.push({
        no: m ? parseInt(m[1], 10) : out.length + 1,
        id: li.getAttribute('qid') || '',
        type: qtype,
        type_name: qtype === '1' ? '单选题' : (qtype === '2' ? '多选题' : (qtype === '3' ? '判断题' : qtype)),
        question: (m ? m[2] : raw).trim(),
        options,
        answer: answerTokens(li).join(','),
        explanation: (explanation === '.' || explanation === 'null') ? '' : explanation
      });
    });
    return out;
  }

  function autoAnswerExam() {
    const lis = [...document.querySelectorAll('#exam_content .cu li[qid]')];
    let answered = 0;
    const missing = [];
    for (const li of lis) {
      const tokens = answerTokens(li);
      if (!tokens.length) { missing.push(li.getAttribute('qid')); continue; }
      const inputs = [...li.querySelectorAll('input[type=radio], input[type=checkbox]')];
      let allOk = true;
      for (const tok of tokens) {
        const target = inputs.find((inp) => String(inp.value || '').toUpperCase() === tok.toUpperCase());
        if (!target) { allOk = false; continue; }
        if (!target.checked) {
          try { target.click(); } catch (e) {}
          if (!target.checked) {
            target.checked = true;
            target.dispatchEvent(new Event('change', { bubbles: true }));
          }
        }
      }
      if (allOk) answered++; else missing.push(li.getAttribute('qid'));
    }
    return { total: lis.length, answered, missing };
  }

  async function examAnswerAndSubmit() {
    const r = autoAnswerExam();
    await sleep(300);
    try {
      await callHook('submitExam', {});
    } catch (e) {
      return { ...r, submitted: false, error: String(e.message || e) };
    }
    return { ...r, submitted: true };
  }

  // ---------- 弹窗消息 ----------
  api.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    if (!msg) return;
    if (msg.cmd === 'start') {
      if (running) {
        sendResponse({ ok: false, error: '正在运行中' });
        return;
      }
      sendResponse({ ok: true });
      run(msg.mode || 'all');
    } else if (msg.cmd === 'stop') {
      stopFlag = true;
      sendResponse({ ok: true });
    } else if (msg.cmd === 'examAnswer') {
      const r = autoAnswerExam();
      sendResponse({ ok: r.total > 0, ...r, error: r.total > 0 ? undefined : '未检测到考试题目，请确认在考试页' });
    } else if (msg.cmd === 'examSubmit') {
      (async () => {
        try {
          const r = await examAnswerAndSubmit();
          sendResponse({ ok: true, ...r });
        } catch (e) {
          sendResponse({ ok: false, error: String(e.message || e) });
        }
      })();
      return true;
    } else if (msg.cmd === 'examCollect') {
      const bank = examBank();
      const eidEl = document.querySelector('#examId');
      sendResponse({ ok: bank.length > 0, bank, exam_id: eidEl ? eidEl.value : '' });
    } else if (msg.cmd === 'ping') {
      sendResponse({ ok: true, running, session: null });
    }
  });
})();
