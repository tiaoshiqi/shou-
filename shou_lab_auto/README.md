# Python 命令行版（早期探索脚本）

> 状态：早期通用抓包/页面发现框架，仅用于探索和抓取 XHR；**不会**自动识别安全视频列表，也不会提交阅读记录。实际刷课请使用 `shou_lab_auto_firefox/` 或 `shou_lab_auto_ext/` 扩展。

## 环境

Python 3.10+ 与 Playwright：

```powershell
py -m pip install playwright
py -m playwright install chromium
```

## 命令

```powershell
cd shou_lab_auto

py shou_lab_auto.py login
py shou_lab_auto.py discover --state .\.state\state.json
py shou_lab_auto.py capture --state .\.state\state.json
py shou_lab_auto.py run --state .\.state\state.json --dwell 60 --replay-pattern "study|progress|heartbeat" --replay-interval 30
```

- `login`：打开浏览器，手动完成登录后回到终端按回车，保存会话到 `.state\state.json`
- `discover`：打开种子页，输出页面结构到 `.out\`
- `capture`：在浏览器里手动操作，把 XHR/fetch 写到 `.out\capture.jsonl`
- `run`：按抓到的请求正则回放，并在页面上停留、滚动

常用参数：`--url` 种子页、`--profile` 浏览器目录、`--state` 会话文件、`--out` 输出目录、`--headless` 无头模式、`--dwell` 停留秒数、`--max-items` 条目上限、`--items-file` 条目清单、`--link-filter` 链接筛选、`--next-text` 翻页按钮文字、`--replay-pattern` 回放 URL 正则、`--replay-interval` 回放间隔。

## 清理

删除本目录下的 `.profile`、`.state`、`.out` 即可清除会话与输出。
