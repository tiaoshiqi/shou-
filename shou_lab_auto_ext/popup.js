const api = (typeof browser !== 'undefined') ? browser : chrome;
const $ = (id) => document.getElementById(id);
const SITE_RE = /^https?:\/\/lab\.shou\.edu\.cn\//i;
const LIST_URL = 'https://lab.shou.edu.cn/web/emergency_plan.do?planType=10';

async function targetTab() {
  const [active] = await api.tabs.query({ active: true, currentWindow: true });
  if (active && SITE_RE.test(active.url || '')) return active;
  // 兜底：在普通标签页打开 popup.html 调试时，自动找站内标签页
  const tabs = await api.tabs.query({});
  return tabs.find((t) => SITE_RE.test(t.url || '') && /emergency_plan/.test(t.url || ''))
      || tabs.find((t) => SITE_RE.test(t.url || ''));
}

async function sendToTab(msg) {
  const tab = await targetTab();
  if (!tab || !SITE_RE.test(tab.url || '')) throw new Error('请先打开 lab.shou.edu.cn 的页面');
  return api.tabs.sendMessage(tab.id, msg);
}

function setStatus(text, busy) {
  const el = $('status');
  el.textContent = text;
  el.classList.toggle('busy', !!busy);
}

async function refresh() {
  const st = await api.storage.local.get(['session']);
  const s = st.session;
  if (!s || !s.startedAt) {
    setStatus('空闲');
    $('sub').textContent = '';
    $('log').textContent = '';
    return;
  }
  const stale = s.running && Date.now() - (s.updatedAt || s.startedAt) > 60000;
  if (s.running && !stale) {
    setStatus(`运行中  ${s.done}/${s.total}`, true);
  } else if (s.running && stale) {
    setStatus(`可能已中断  ${s.done}/${s.total}`, true);
  } else {
    setStatus(`完成  ${s.done}/${s.total}${s.errors ? '  (错误 ' + s.errors + ')' : ''}`);
  }
  const parts = [];
  if (s.lastTitle) parts.push('最后: ' + s.lastTitle);
  if (s.lastError) parts.push('错误: ' + s.lastError);
  $('sub').textContent = parts.join('\n');
  const log = (s.log || []).slice(-30).reverse();
  $('log').textContent = log.map((x) => (x.ok ? '✓ ' : '✗ ') + x.title).join('\n');
}

async function start(mode) {
  try {
    const r = await sendToTab({ cmd: 'start', mode });
    if (r && r.ok) setStatus('已启动，正在读取列表…', true);
    else setStatus('启动失败：' + ((r && r.error) || '未知'));
  } catch (e) {
    setStatus('失败：' + e.message + '（页面刷新后再试）');
  }
  refresh();
}

async function stop() {
  try {
    await sendToTab({ cmd: 'stop' });
    setStatus('已停止');
  } catch (e) {
    setStatus('停止失败：' + e.message);
  }
  refresh();
}

function setExamMsg(text) {
  $('examMsg').textContent = text || '';
}

async function doExamAnswer(submit) {
  try {
    setExamMsg('正在自动答题…');
    const r = await sendToTab({ cmd: submit ? 'examSubmit' : 'examAnswer' });
    if (!r || !r.ok) {
      setExamMsg('失败：' + ((r && r.error) || '未知'));
      return;
    }
    let msg = `已填答 ${r.answered}/${r.total}`;
    if (r.missing && r.missing.length) msg += `，缺 ${r.missing.length}`;
    if (submit) msg += r.submitted ? '，已触发交卷（看页面弹窗得分）' : '，交卷失败：' + (r.error || '');
    setExamMsg(msg);
  } catch (e) {
    setExamMsg('失败：' + e.message + '（刷新页面后重试）');
  }
}

async function exportExam() {
  try {
    setExamMsg('正在读取题库…');
    const r = await sendToTab({ cmd: 'examCollect' });
    if (!r || !r.ok || !r.bank || !r.bank.length) {
      setExamMsg('导出失败：未检测到考试题目');
      return;
    }
    const payload = { exam_id: r.exam_id || '', count: r.bank.length, questions: r.bank };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `shou_exam_bank_${r.exam_id || 'unknown'}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    setExamMsg(`已导出 ${r.bank.length} 题`);
  } catch (e) {
    setExamMsg('导出失败：' + e.message);
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  await refresh();
  setInterval(refresh, 1000);

  $('startAll').addEventListener('click', () => start('all'));
  $('startCurrent').addEventListener('click', () => start('current'));
  $('stop').addEventListener('click', stop);

  $('openList').addEventListener('click', () => {
    api.tabs.create({ url: LIST_URL });
  });

  $('resetState').addEventListener('click', async () => {
    await api.storage.local.set({ session: {} });
    setStatus('状态已重置');
  });

  $('examAnswer').addEventListener('click', () => doExamAnswer(false));
  $('examSubmit').addEventListener('click', () => doExamAnswer(true));
  $('examExport').addEventListener('click', exportExam);
});
