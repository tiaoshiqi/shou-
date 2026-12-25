// background.js —— 初始化会话状态 + 运行角标
const api = (typeof browser !== 'undefined') ? browser : chrome;

api.runtime.onInstalled.addListener(async () => {
  const st = await api.storage.local.get(['session']);
  if (!st.session) await api.storage.local.set({ session: {} });
});

api.storage.onChanged.addListener((changes) => {
  if (changes.session) {
    const s = changes.session.newValue;
    try {
      api.action.setBadgeText({ text: s && s.running ? 'RUN' : '' });
      api.action.setBadgeBackgroundColor({ color: '#e67e22' });
    } catch (e) {}
  }
});
