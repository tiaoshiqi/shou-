# SHOU 实验室平台 · Firefox 扩展（Manifest V3）

功能：在已登录的 `lab.shou.edu.cn` 页面里，自动读取「安全视频」各分类的**未读**条目，逐条提交阅读记录（与详情页“关闭”按钮同一个请求 `POST /emergency_plan/addEmergencyPlanUser.do`），完成后列表自动变成“已读”。

## 文件

| 文件 | 作用 |
| --- | --- |
| `manifest.json` | MV3：`background.scripts`、gecko id、仅匹配 `*://lab.shou.edu.cn/*` |
| `hook.js` | 页面主世界：用页面自身登录态执行 `fetch`（读列表 / 提交阅读记录） |
| `content.js` | 解析列表、收集未读、逐条提交（间隔 1.5s、失败重试 3 次）、页面右下角进度条 |
| `popup.html/js/css` | 弹窗：开始（全部/当前分类）、停止、打开安全视频页、状态与日志 |
| `background.js` | 初始化会话状态 + 运行角标 |

## 安装（Firefox 128+）

### 临时加载（最简单，重启 Firefox 后失效）
1. 打开 `about:debugging#/runtime/this-firefox`
2. 点 **临时载入附加组件…**
3. 选择本目录下的 `manifest.json`
4. **刷新**已打开的 `lab.shou.edu.cn` 页面

> 升级代码后，在 `about:debugging` 里点该扩展的 **重新载入**，再刷新站点页面。

### 长期使用
Firefox Developer Edition / Nightly：`about:config` 把 `xpinstall.signatures.required` 设为 `false`，把本目录打成 zip 后在 `about:addons` 安装。正式版需 AMO 签名。

## 使用

1. 在 Firefox 登录 `https://lab.shou.edu.cn/`
2. 打开「安全视频」页（`/web/emergency_plan.do?planType=10`）
3. 点工具栏扩展图标：
   - **开始 · 全部类别**：遍历左侧所有分类，提交每个分类的未读视频
   - **开始 · 仅当前分类**：只处理当前分类
   - **停止**：随时中止
   - **打开安全视频页**：直接打开列表页
4. 运行时页面右下角有 `SHOU 刷课 x/y` 进度条；弹窗可关，进度继续。
5. 完成后刷新列表，状态应全部变为“已读”。

## 安全准入考试（自动答题 / 题库导出）

打开考试页（例如 `https://lab.shou.edu.cn/web/exam.do?examid=...`）后，点扩展图标：

- **自动答题（不交卷）**：读取每道题自带的 `qanswer`（页面隐藏的正确答案），自动勾选单选/多选/判断，不提交。
- **自动答题并交卷**：填答后调用页面原有 `checkAndCommit()` 提交，页面会弹出得分并显示对错。
- **导出题库 JSON**：把当前页题目（题干、选项、正确答案、解析）下载为 JSON。

命令行题库采集：`shou_exam_collect.py` 可从考试页 HTML/URL 导出 JSON、CSV、Markdown 三种格式。

## 为什么之前“脚本无效”

站点列表项不是普通链接，而是 `javascript:detailOption('id','10')`；旧版扩展只收集 `a[href]` 且过滤了 `javascript:`，所以一条都发现不了。现在改为正则解析 `detailOption(...)`，并直接调用详情页“关闭”按钮的保存接口。

## 注意

- 服务器对**连续快速请求**会直接断连（实测前 6 条成功、后续 13 条 `NetworkError`）。现已在每条之间等待 1.5s，并失败重试 3 次。
- 只处理本人已登录会话；不绕过验证码、不改服务器文件。
- 若列表页没有“未读”条目，会显示 0/0 完成。
- 回滚：`about:debugging` 移除临时附加组件 / `about:addons` 移除；扩展详情页清除数据。
