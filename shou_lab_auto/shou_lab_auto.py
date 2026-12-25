#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
上海海洋大学实验室环境安全与设施综合管理信息系统
实验性自动学习 / 刷课工作台（仅操作本人已登录会话）

用法:
  py shou_lab_auto.py login    [--headless]
  py shou_lab_auto.py discover --state .\.state\state.json
  py shou_lab_auto.py capture  --state .\.state\state.json
  py shou_lab_auto.py run      --state .\.state\state.json --dwell 60 --replay-pattern "study|progress|heartbeat"
"""
import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("缺少 playwright，先执行: py -m pip install playwright && py -m playwright install chromium")
    raise

BASE = "http://lab.shou.edu.cn"
LOGIN_URL = BASE + "/login/turnLogin.do"
SEED_URL = BASE + "/web/emergency_plan.do?planType=10"

EXTRACT_JS = r"""
() => {
  const abs = (u) => { try { return new URL(u, location.href).href; } catch (e) { return u; } };
  const anchors = [...document.querySelectorAll('a')].map(a => ({
    href: abs(a.getAttribute('href') || ''),
    text: (a.innerText || a.textContent || '').trim().slice(0, 120)
  })).filter(x => x.href && !x.href.startsWith('javascript') && x.href !== '#' && !/^https?:\/\/(www\.)?lab\.shou\.edu\.cn\/?$/.test(x.href));
  const iframes = [...document.querySelectorAll('iframe')].map(f => abs(f.getAttribute('src') || ''));
  const videos = [...document.querySelectorAll('video, video source')].map(v => v.currentSrc || v.src || v.getAttribute('src') || '');
  const scripts = [...document.querySelectorAll('script[src]')].map(s => abs(s.getAttribute('src')));
  const forms = [...document.querySelectorAll('form')].map(f => ({ action: abs(f.getAttribute('action') || ''), method: (f.method || 'get').toLowerCase() }));
  const bodyText = (document.body ? document.body.innerText : '').slice(0, 3000);
  return {
    url: location.href, title: document.title, anchors, iframes, videos, scripts, forms,
    bodyText
  };
}
"""


def uniq(items):
    out, seen = [], set()
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out


async def make_context(p, args):
    """有 --state 用普通 context 载入存储态；否则用持久化 profile。"""
    if args.state and Path(args.state).exists():
        browser = await p.chromium.launch(headless=args.headless,
                                          args=["--ignore-certificate-errors"])
        ctx = await browser.new_context(storage_state=args.state,
                                        viewport={"width": 1366, "height": 900},
                                        ignore_https_errors=True)
        return browser, ctx
    ctx = await p.chromium.launch_persistent_context(
        user_data_dir=str(Path(args.profile).resolve()),
        headless=args.headless,
        viewport={"width": 1366, "height": 900},
        ignore_https_errors=True,
        args=["--ignore-certificate-errors"],
    )
    return None, ctx


async def cmd_login(p, args):
    browser, ctx = await make_context(p, args)
    page = await ctx.new_page()
    await page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=30000)
    print(f"[login] 已打开 {LOGIN_URL}")
    print("[login] 在浏览器里手动完成 账号/密码/验证码 或统一身份认证。")
    print("[login] 看到系统主界面后，回到本终端按回车保存会话 ...")
    await asyncio.to_thread(input)
    state_path = Path(args.state or ".state/state.json")
    state_path.parent.mkdir(parents=True, exist_ok=True)
    await ctx.storage_state(path=str(state_path))
    print(f"[login] 会话已保存 -> {state_path.resolve()}")
    print(f"[login] 当前 URL: {page.url}")
    await ctx.close()
    if browser:
        await browser.close()


async def open_page(page, url, name):
    """打开页面。未登录时 /web/login.do 会自循环重定向，这里统一兜住。"""
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(1200)
    except Exception as e:
        msg = str(e)
        if "ERR_TOO_MANY_REDIRECTS" in msg:
            print(f"[{name}] 未登录（/web/login.do 重定向自循环）。先运行 login 模式。")
        else:
            print(f"[{name}] 打开失败: {msg.splitlines()[0]}")
        return False
    cur = page.url.lower()
    if "login" in cur or "cas/login" in cur or "turnlogin" in cur:
        print(f"[{name}] 未登录，当前 {page.url}。先运行 login 模式。")
        return False
    return True


async def cmd_discover(p, args, ctx):
    page = await ctx.new_page()
    if not await open_page(page, args.url, "discover"):
        await ctx.close()
        return
    data = await page.evaluate(EXTRACT_JS)
    outdir = Path(args.out).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "discover.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html = await page.content()
    (outdir / "discover.html").write_text(html, encoding="utf-8")
    await page.screenshot(path=str(outdir / "discover.png"), full_page=True)
    print(f"[discover] url={data['url']} title={data['title']}")
    print(f"[discover] anchors={len(data['anchors'])} iframes={len(data['iframes'])} videos={len(data['videos'])} scripts={len(data['scripts'])} forms={len(data['forms'])}")
    for a in data["anchors"][:60]:
        print(f"  {a['text'][:40]:40s} -> {a['href']}")
    if data["videos"]:
        print("  videos:", data["videos"][:20])
    if data["iframes"]:
        print("  iframes:", data["iframes"][:20])
    print(f"[discover] 结果 -> {outdir}")
    await ctx.close()


async def cmd_capture(p, args, ctx):
    page = await ctx.new_page()
    out = Path(args.out).resolve() / "capture.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    fh = out.open("a", encoding="utf-8")

    async def on_response(resp):
        try:
            rt = resp.request.resource_type
            if rt not in ("xhr", "fetch", "document"):
                return
            body = ""
            if rt in ("xhr", "fetch"):
                try:
                    body = (await resp.text())[:2000]
                except Exception:
                    body = ""
            rec = {
                "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                "method": resp.request.method,
                "url": resp.url,
                "resource_type": rt,
                "status": resp.status,
                "post_data": (resp.request.post_data or "")[:4000],
                "body": body,
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
        except Exception as e:
            print("[capture] log err:", e)

    page.on("response", lambda r: asyncio.create_task(on_response(r)))
    if not await open_page(page, args.url, "capture"):
        fh.close()
        await ctx.close()
        return
    print(f"[capture] 已打开 {page.url}")
    print("[capture] 现在在浏览器里手动完成一节课（播放/点下一节/等进度/交卷）。")
    print("[capture] 完成后回到终端按回车结束抓包 ...")
    await asyncio.to_thread(input)
    fh.close()
    print(f"[capture] 已写入 {out}")
    print("[capture] 用 --replay-pattern 匹配到的 URL 做心跳回放。")
    await ctx.close()


def is_interesting(url, text, pattern):
    if not pattern:
        return True
    try:
        return bool(re.search(pattern, url, re.I) or re.search(pattern, text, re.I))
    except re.error:
        return True


async def collect_items(page, args):
    if args.items_file:
        return [ln.strip() for ln in Path(args.items_file).read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not await open_page(page, SEED_URL, "run"):
        return []
    data = await page.evaluate(EXTRACT_JS)
    items = []
    for a in data["anchors"]:
        if not a["href"].startswith("http"):
            continue
        if "lab.shou.edu.cn" not in a["href"]:
            continue
        if re.search(r"(logout|login|/web/$|javascript:)", a["href"], re.I):
            continue
        if a["href"].rstrip("/") == BASE:
            continue
        if is_interesting(a["href"], a["text"], args.link_filter):
            items.append(a["href"])
    items = uniq(items)
    print(f"[run] 从列表页发现 {len(items)} 个候选条目 (link-filter={args.link_filter!r})")
    for u in items[:40]:
        print("  ", u)
    return items


def load_replay(args):
    if not args.replay_pattern:
        return []
    cap = Path(args.out).resolve() / "capture.jsonl"
    if not cap.exists():
        print(f"[run] 没有抓包文件 {cap}，跳过心跳回放")
        return []
    reqs, seen = [], set()
    for line in cap.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("resource_type") not in ("xhr", "fetch"):
            continue
        if not re.search(args.replay_pattern, r["url"], re.I):
            continue
        key = (r["method"], r["url"], r.get("post_data", ""))
        if key in seen:
            continue
        seen.add(key)
        reqs.append(r)
    print(f"[run] 抓到 {len(reqs)} 个匹配心跳/学习请求待回放")
    return reqs


async def replay(ctx, reqs):
    for r in reqs:
        try:
            headers = {}
            if r.get("post_data"):
                headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
            resp = await ctx.request.fetch(
                r["url"], method=r["method"],
                data=r.get("post_data") or None, headers=headers,
                timeout=15000,
            )
            print(f"  [replay] {r['method']} {r['url']} -> {resp.status}")
        except Exception as e:
            print(f"  [replay] {r['method']} {r['url']} ERR {e}")


async def cmd_run(p, args, ctx):
    page = await ctx.new_page()
    items = await collect_items(page, args)
    if not items:
        await ctx.close()
        return
    reqs = load_replay(args)
    next_texts = [t.strip() for t in (args.next_text or "").split(",") if t.strip()]
    done = 0
    for idx, url in enumerate(items[: args.max_items] if args.max_items else items, 1):
        print(f"=== [{idx}/{len(items)}] {url}")
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(1000)
            last_replay = 0.0
            for sec in range(int(args.dwell)):
                if sec and sec % 3 == 0:
                    await page.evaluate("window.scrollBy(0, Math.max(300, innerHeight*0.8))")
                if reqs and (time.time() - last_replay >= args.replay_interval):
                    await replay(ctx, reqs)
                    last_replay = time.time()
                await asyncio.sleep(1)
            for t in next_texts:
                try:
                    loc = page.get_by_text(t, exact=False).first
                    if await loc.count() > 0:
                        await loc.click(timeout=3000)
                        print(f"  [run] 点击按钮: {t}")
                        await page.wait_for_timeout(2000)
                except Exception:
                    pass
            done += 1
        except Exception as e:
            print(f"  [run] 条目失败: {e}")
        print(f"[run] 进度 {done} 条已处理")
    print(f"[run] 完成 {done}/{len(items)}")
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser(description="上海海洋大学实验室平台 自动学习/刷课工作台")
    ap.add_argument("mode", choices=["login", "discover", "capture", "run"])
    ap.add_argument("--url", default=SEED_URL, help="种子页，默认 emergency_plan.do?planType=10")
    ap.add_argument("--profile", default=".profile", help="持久化浏览器目录")
    ap.add_argument("--state", default=".state/state.json", help="会话状态文件")
    ap.add_argument("--out", default=".out", help="输出目录")
    ap.add_argument("--headless", action="store_true", help="无头运行（login/capture 不要用）")
    ap.add_argument("--dwell", type=int, default=60, help="每个条目停留秒数")
    ap.add_argument("--max-items", type=int, default=0)
    ap.add_argument("--items-file", default="")
    ap.add_argument("--link-filter", default=r"(emergency|plan|study|course|exam|learn|detail|video)")
    ap.add_argument("--next-text", default="下一节,下一章,继续学习,开始学习,确认,完成")
    ap.add_argument("--replay-pattern", default="", help="对 capture.jsonl 中 xhr/fetch URL 的正则")
    ap.add_argument("--replay-interval", type=int, default=30, help="心跳回放间隔秒")
    args = ap.parse_args()

    async with async_playwright() as p:
        if args.mode == "login":
            await cmd_login(p, args)
            return
        browser, ctx = await make_context(p, args)
        try:
            if args.mode == "discover":
                await cmd_discover(p, args, ctx)
            elif args.mode == "capture":
                await cmd_capture(p, args, ctx)
            elif args.mode == "run":
                await cmd_run(p, args, ctx)
        finally:
            if browser is not None:
                try:
                    await browser.close()
                except Exception:
                    pass


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[退出] 用户中断")
