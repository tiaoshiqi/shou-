# SHOU 实验室安全视频 · 各版本使用教程

适用站点：上海海洋大学实验室环境安全与设施综合管理信息系统（`lab.shou.edu.cn`）「安全视频」页  
更新日期：2026-12-25

## 一、版本总览

| 版本 | 入口文件 | 安装方式 | 适用环境 | 是否自动完成视频阅读 |
| --- | --- | --- | --- | --- |
| Firefox 扩展版 | `shou_lab_auto_firefox/manifest.json` | `about:debugging` 临时加载 | Firefox 128 及以上 | 能 |
| Chrome/Edge 扩展版 | `shou_lab_auto_ext/` 文件夹 | 加载已解压的扩展程序 | Chrome / Edge | 能 |
| Python 命令行版 | `shou_lab_auto/shou_lab_auto.py` | `py` 命令运行 | Windows + Python + Playwright | 早期通用框架，不能直接完成视频阅读 |

**推荐路线**：Firefox 用户直接用 Firefox 扩展版；Chrome/Edge 用户用 Chrome 版。Python 版是最早的通用抓包与页面遍历框架，实际刷课请以扩展版为准。

## 二、通用准备

1. 用浏览器打开 `https://lab.shou.edu.cn/`，手动完成登录（账号密码、验证码或统一身份认证）。
2. 打开「安全视频」页：`https://lab.shou.edu.cn/web/emergency_plan.do?planType=10`。
3. 安装扩展后必须**刷新一次**站点页面，内容脚本才会注入。
4. 同一时间只用一个扩展/一个标签页执行，避免并发请求。
5. 运行中不要关闭 `lab.shou.edu.cn` 标签页；弹窗可以关闭，进度会继续。

扩展的工作方式：读取各分类列表里的「未读」视频，逐条提交详情页“关闭”按钮对应的保存请求 `POST /emergency_plan/addEmergencyPlanUser.do`，提交成功后列表变为「已读」。每条之间等待 1.5 秒，失败自动重试 3 次；分类列表会自动翻页。

## 三、Firefox 扩展版

### 3.1 文件位置

- 扩展文件夹：`shou_lab_auto_firefox/`
- 压缩包：`shou_lab_auto_firefox.zip`（使用前先解压）
- 清单文件：`shou_lab_auto_firefox/manifest.json`

### 3.2 版本要求

Firefox 128 及以上（内容脚本使用 `world: "MAIN"`）。本次实测环境为 Firefox 153。

### 3.3 安装（临时加载，最简单）

1. 打开 `about:debugging#/runtime/this-firefox`。
2. 点击 **临时载入附加组件…**（Load Temporary Add-on…）。
3. 选择 `shou_lab_auto_firefox/manifest.json`。
4. 回到 `lab.shou.edu.cn` 标签页，按 F5 刷新。
5. 工具栏拼图图标里找到 **SHOU 实验室平台 · 自动刷课**。

> 如果之前装过旧版：在 `about:debugging` 里点该扩展的 **重新载入**，再刷新站点页面。

临时加载的扩展在 Firefox 重启后会失效，重新加载一次即可。

### 3.4 安装（长期使用，可选）

Firefox Developer Edition 或 Nightly：`about:config` 中把 `xpinstall.signatures.required` 设为 `false`，把扩展文件夹打成 zip 后在 `about:addons` 安装。正式版 Firefox 需要 AMO 签名。

### 3.5 使用步骤

1. 登录并打开「安全视频」页。
2. 点击工具栏的扩展图标。
3. 在弹窗中点击：
   - **开始 · 全部类别**：读取左侧全部分类（自动翻页），把所有未读视频加入任务。
   - **开始 · 仅当前分类**：只处理当前分类。
   - **停止**：立即停止，已完成的记录保留。
   - **打开安全视频页**：直接打开列表页。
   - **重置状态**：清空上次进度显示。
4. 运行中页面右下角出现 `SHOU 刷课 x/y 运行中` 进度条；弹窗显示 `运行中`、`完成`、错误数与日志。
5. 全部完成后，刷新列表页核对状态是否变为绿色的「已读」。

### 3.6 常见问题

- **找不到扩展图标**：在工具栏拼图图标里找；确认 `about:debugging` 列表中有该扩展。
- **提示“请先打开 lab.shou.edu.cn 的页面”**：切到站点标签页后再点开始。
- **提示“失败：请在页面刷新后再试”**：安装/重载扩展后刷新站点页面。
- **显示 0/0**：当前分类没有未读，或登录已失效；换「全部类别」或重新登录。
- **日志里出现 NetworkError**：服务器对连续快速请求会断连。脚本已内置 1.5 秒间隔和 3 次重试；如仍失败，点停止，等 1 分钟再点开始。
- **没有右下角进度条**：页面在安装扩展前就打开了，刷新页面即可。
- **临时扩展重启浏览器后消失**：重新执行 3.3 的加载步骤。

### 3.7 卸载与清理

在 `about:debugging` 中移除临时附加组件；或在 `about:addons` 中停用/移除。扩展详情页可清除存储数据（`session` 等）。

## 四、Chrome / Edge 扩展版

### 4.1 文件位置

- 扩展文件夹：`shou_lab_auto_ext/`
- 压缩包：`shou_lab_auto_ext.zip`（使用前先解压）
- 清单文件：`shou_lab_auto_ext/manifest.json`

### 4.2 安装

1. 打开 `chrome://extensions/`（Edge 为 `edge://extensions/`）。
2. 打开右上角 **开发者模式**。
3. 点击 **加载已解压的扩展程序**。
4. **选择整个 `shou_lab_auto_ext` 文件夹**（不要选 `manifest.json` 文件）。
5. 回到 `lab.shou.edu.cn` 标签页，按 F5 刷新。
6. 工具栏中会出现该扩展图标。

> 更新代码后：在扩展卡片上点 **重新加载**，再刷新站点页面。

### 4.3 使用步骤

与 Firefox 版完全一致：登录站点 → 打开「安全视频」页 → 点击扩展图标 → 选择 **开始 · 全部类别** 或 **开始 · 仅当前分类** → 看页面右下角进度 → 完成后刷新列表核对「已读」。

### 4.4 常见问题

- **加载时报 background 错误**：确认选的是 `shou_lab_auto_ext` 文件夹（Chrome 清单使用 `service_worker`），不要加载 Firefox 版。
- **点开始无反应**：扩展安装/重载后需要刷新站点页面；确认当前标签页是 `lab.shou.edu.cn`。
- **NetworkError/重试**：同 Firefox 版，扩展会自动间隔与重试。

### 4.5 卸载

在 `chrome://extensions/` 中移除扩展并清除数据。

## 五、安全准入考试（自动答题 / 题库导出）

### 5.1 使用条件

用浏览器登录并打开考试页，例如 `https://lab.shou.edu.cn/web/exam.do?examid=...`，等待题目加载完成。

### 5.2 扩展按钮

在扩展弹窗的“安全准入考试”区：

- **自动答题（不交卷）**：读取每道题 `<li qid qtype qanswer>` 中的正确答案，自动勾选单选/多选/判断；只填答，不提交，答完可自己检查。
- **自动答题并交卷**：填答后调用页面原生的 `checkAndCommit()` 提交，页面弹出得分并显示对错。
- **导出题库 JSON**：下载当前考试页所有题目（题号、题型、题干、选项、正确答案、解析）为 JSON。

### 5.3 命令行采集题库

根目录脚本 `shou_exam_collect.py` 可从考试页 HTML 或 URL 导出 JSON/CSV/Markdown：

```powershell
py shou_exam_collect.py --html "考试页保存.html" --out shou_exam_bank
py shou_exam_collect.py --url "https://lab.shou.edu.cn/web/exam.do?examid=..." --cookie "JSESSIONID=..." --out shou_exam_bank
```

输出 `shou_exam_bank.json`、`shou_exam_bank.csv`、`shou_exam_bank.md`。本次已采集 examid `2d28020c094b40ee8651a5c5fa5e6ebb`：单选题 50 题、判断题 50 题，共 100 题，答案齐全。

### 5.4 说明

- 自动答题依赖考试页自带的 `qanswer` 隐藏正确答案；单选、多选、判断都已兼容。
- 答题只改页面勾选状态，不提交服务器；要交卷请确认后点“自动答题并交卷”或页面“提交”。
- 考试页有 45 分钟倒计时，超时会自动交卷。

## 六、Python 命令行版（早期探索版）

### 5.1 状态说明

`shou_lab_auto/shou_lab_auto.py` 是最早的通用抓包/页面遍历框架，适合手动登录后做页面发现和请求抓包。它**不会**自动识别 `javascript:detailOption(...)` 视频列表，也不会自动调用 `addEmergencyPlanUser.do`，因此不能直接完成视频阅读记录。实际刷课请使用第三、四章的扩展版。

### 5.2 环境

本机已装 Python 3.14 与 Playwright 1.64。换机器时先执行：

```powershell
py -m pip install playwright
py -m playwright install chromium
```

### 5.3 使用命令

```powershell
cd D:\Backup\Documents\deepseek-harness\default-workspace\shou_lab_auto

py shou_lab_auto.py login
py shou_lab_auto.py discover --state .\.state\state.json
py shou_lab_auto.py capture --state .\.state\state.json
py shou_lab_auto.py run --state .\.state\state.json --dwell 60 --replay-pattern "study|progress|heartbeat" --replay-interval 30
```

- `login`：打开浏览器，手动完成登录后回到终端按回车，保存会话到 `.state\state.json`。
- `discover`：打开种子页并输出页面结构到 `.out\`。
- `capture`：在浏览器里手动操作一遍，抓取 XHR/fetch 到 `.out\capture.jsonl`。
- `run`：按抓到的请求匹配正则进行回放，并在页面上停留、滚动。

常用参数：`--url` 种子页、`--profile` 浏览器目录、`--state` 会话文件、`--out` 输出目录、`--headless` 无头模式、`--dwell` 停留秒数、`--max-items` 条目上限、`--items-file` 条目清单、`--link-filter` 链接筛选、`--next-text` 翻页按钮文字、`--replay-pattern` 回放 URL 正则、`--replay-interval` 回放间隔。

### 5.4 清理

删除 `shou_lab_auto` 目录下的 `.profile`、`.state`、`.out` 即可清除会话与输出。

## 七、机制与排查要点

- 视频列表项不是普通链接，而是 `javascript:detailOption('id','10')`；扩展用正则解析 id 与类型。
- 视频详情页的「关闭」按钮会倒计时 360 秒，然后提交 `id=<视频ID>&type=10` 到 `/emergency_plan/addEmergencyPlanUser.do`，返回 `ok` 后跳回列表。
- 服务器不校验这 360 秒；但连续快速提交会导致连接被断开，所以扩展每条之间等待 1.5 秒并重试。
- 分类可能有第二页；扩展读取 `#pagesize`（总页数）并用 `curpage=2` 继续读取。
- 核对是否成功：刷新「安全视频」页，未读条目应显示为绿色「已读」。

## 八、快速检查清单

1. 已登录，能看到「安全视频」列表。
2. 扩展已安装/重载，站点页面已刷新。
3. 点击扩展 → 开始 → 页面右下角出现进度条。
4. 弹窗显示完成数，错误数为 0。
5. 刷新列表，目标条目全部为「已读」。
6. 考试页：点“自动答题（不交卷）”后，弹窗显示已填答 100/100；确认后再决定是否交卷。

## 九、文件清单

- `shou_lab_auto_firefox/`：Firefox 扩展源码；`shou_lab_auto_firefox.zip`：打包文件。
- `shou_lab_auto_ext/`：Chrome/Edge 扩展源码；`shou_lab_auto_ext.zip`：打包文件。
- `shou_lab_auto/`：Python 早期脚本与说明。
- `shou_exam_collect.py`：题库采集脚本；`shou_exam_bank.json/.csv/.md`：本次采集的 100 题题库。
- `SHOU刷课工具_使用教程.docx`：本教程的 Word 版本。
