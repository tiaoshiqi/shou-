// hook.js —— 页面主世界：以页面自身登录态执行 fetch（读列表 / 提交阅读记录）
(function () {
  if (window.__SHOU_HOOK__) return;
  window.__SHOU_HOOK__ = true;

  const abs = (u) => { try { return new URL(u, location.href).href; } catch (e) { return String(u); } };
  const post = (msg) => {
    const m = { source: 'shou-hook', ...msg };
    try { window.postMessage(m, '*'); } catch (e) {}
    try { if (window.top !== window) window.top.postMessage(m, '*'); } catch (e) {}
  };

  async function fetchText(url) {
    const resp = await fetch(abs(url), { credentials: 'include' });
    return await resp.text();
  }

  async function postForm(url, data) {
    const resp = await fetch(abs(url), {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'X-Requested-With': 'XMLHttpRequest'
      },
      body: data,
      credentials: 'include'
    });
    return await resp.text();
  }

  window.addEventListener('message', async function (ev) {
    const d = ev.data;
    if (!d || d.source !== 'shou-cmd') return;

    try {
      if (d.cmd === 'fetchText') {
        const t = await fetchText(d.url);
        post({ type: 'reply', id: d.id, ok: true, data: t });
      } else if (d.cmd === 'postForm') {
        const t = await postForm(d.url, d.data);
        post({ type: 'reply', id: d.id, ok: true, data: t });
      } else if (d.cmd === 'submitExam') {
        // 调用考试页自身的交卷函数（内部会 POST /securityAdmission/checkVolume.do 并弹出得分）
        if (typeof window.checkAndCommit === 'function') {
          window.checkAndCommit();
          post({ type: 'reply', id: d.id, ok: true, data: 'called' });
        } else {
          post({ type: 'reply', id: d.id, ok: false, error: '当前页面没有 checkAndCommit()' });
        }
      } else if (d.cmd === 'ping') {
        post({ type: 'pong', captured: 0 });
      }
    } catch (e) {
      post({ type: 'reply', id: d.id, ok: false, error: String(e) });
    }
  });
})();
