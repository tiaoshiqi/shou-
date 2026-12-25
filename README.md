# SHOU 实验室平台自动化工具

上海海洋大学实验室环境安全与设施综合管理信息系统（`lab.shou.edu.cn`）的个人自动化工具集，包含：

- **Firefox / Chrome·Edge 扩展**：安全视频自动完成阅读记录；安全准入考试自动答题、交卷、题库导出。
- **题库采集脚本**：从考试页提取题目（题干、选项、正确答案、解析），导出 JSON / CSV / Markdown。
- **Python 早期脚本**：登录会话保存、页面发现、请求抓包（探索用）。

仅用于本人已登录会话；请遵守学校考试与实验室安全准入相关规定。

## 快速开始

### Firefox（128+）

1. 打开 `about:debugging#/runtime/this-firefox`
2. 点击 **临时载入附加组件…**，选择 `shou_lab_auto_firefox/manifest.json`
3. 刷新 `lab.shou.edu.cn` 页面，点击工具栏扩展图标

### Chrome / Edge

1. 打开 `chrome://extensions/`（Edge 为 `edge://extensions/`），开启 **开发者模式**
2. 点击 **加载已解压的扩展程序**，选择 `shou_lab_auto_ext` 文件夹
3. 刷新 `lab.shou.edu.cn` 页面，点击工具栏扩展图标

## 扩展功能

### 安全视频

- **开始 · 全部类别**：遍历全部分类（自动翻页），处理未读视频
- **开始 · 仅当前分类**：只处理当前分类
- 每条间隔 1.5 秒，失败自动重试 3 次；页面右下角显示进度
- 完成后刷新列表，状态变为「已读」

### 安全准入考试

- **自动答题（不交卷）**：按题目 `qanswer` 属性自动勾选答案
- **自动答题并交卷**：填答后调用页面 `checkAndCommit()` 提交
- **导出题库 JSON**：下载当前考试页题目

## 题库采集

```powershell
py shou_exam_collect.py --url "https://lab.shou.edu.cn/web/exam.do?examid=..." --cookie "JSESSIONID=..." --out shou_exam_bank
```

输出 `shou_exam_bank.json` / `.csv` / `.md`。仓库内附带一份采集示例：100 题（单选 50、判断 50）。

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `shou_lab_auto_firefox/` | Firefox MV3 扩展源码 |
| `shou_lab_auto_ext/` | Chrome/Edge MV3 扩展源码 |
| `shou_lab_auto/` | Python 早期探索脚本 |
| `shou_exam_collect.py` | 考试题库采集脚本 |
| `shou_exam_bank.*` | 采集示例题库 |
| `SHOU刷课工具_使用教程.md` / `.docx` | 详细使用教程 |
| `build_tutorial_docx.py` | 从教程 Markdown 生成 DOCX |
| `shou_lab_auto_*.zip` | 扩展打包文件 |

## 说明

- 扩展只操作本人已登录的浏览器会话，不绕过验证码。
- 服务器对连续快速请求会断连，扩展已内置间隔与重试。
- 交卷前请确认答案；考试页 45 分钟倒计时到点自动交卷。
- 题库采集示例含考试页原题与答案，仅作学习/研究记录，请勿用于违规用途。
