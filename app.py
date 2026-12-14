#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import time
import subprocess
import requests
from seleniumbase import SB

# 从环境变量获取账号密码和 TG 配置
EMAIL        = os.environ.get("KATABUMP_EMAIL") or ""    # 登录邮箱
PASSWORD     = os.environ.get("KATABUMP_PASSWORD") or "" # 账号密码
TG_CHAT_ID   = os.environ.get("TG_CHAT_ID") or ""        # tg通知 chat id(可选)
TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN") or ""      # tg通知bot token(可选)
BARK_KEY     = os.environ.get("BARK_KEY") or ""          # Bark 推送 key(可选)

BASE_URL = "https://dashboard.katabump.com"  # 网站链接

#  Telegram 推送模块
def send_tg_message(status_icon, status_text, time_left=""):
    if not TG_BOT_TOKEN or not TG_CHAT_ID:
        print("ℹ️ 未配置 TG_BOT_TOKEN 或 TG_CHAT_ID，跳过 Telegram 推送。")
        return

    # 获取北京时间 (UTC+8)
    local_time = time.gmtime(time.time() + 8 * 3600)
    current_time_str = time.strftime("%Y-%m-%d %H:%M:%S", local_time)

    # 邮箱脱敏：保留用户名前2位和后2位，中间用****代替
    if '@' in EMAIL:
        name, domain = EMAIL.split('@', 1)
        if len(name) > 4:
            masked_email = f"{name[:2]}****{name[-2:]}@{domain}"
        else:
            masked_email = f"{name}@{domain}"
    else:
        masked_email = EMAIL[:2] + '****'

    text = (
        f"🇫🇷 katabump 续期通知\n\n"
        f"{status_icon} {status_text}\n"
        f"👤 续期账户: {masked_email}\n"
        f"⏱️ 续期时间: {current_time_str}"
    )

    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TG_CHAT_ID,
        "text": text
    }
    
    try:
        r = requests.post(url, json=payload, timeout=10)
        if r.status_code == 200:
            print("📩 Telegram 通知发送成功！")
        else:
            print(f"⚠️ Telegram 通知发送失败: {r.text}")
    except Exception as e:
        print(f"⚠️ Telegram 通知发送异常: {e}")

#  Bark 推送模块
def send_bark_message(status_icon, status_text, time_left=""):
    if not BARK_KEY:
        print("ℹ️ 未配置 BARK_KEY，跳过 Bark 推送。")
        return

    # 获取北京时间 (UTC+8)
    local_time = time.gmtime(time.time() + 8 * 3600)
    current_time_str = time.strftime("%Y-%m-%d %H:%M:%S", local_time)

    # 邮箱脱敏：保留用户名前2位和后2位，中间用****代替
    if '@' in EMAIL:
        name, domain = EMAIL.split('@', 1)
        if len(name) > 4:
            masked_email = f"{name[:2]}****{name[-2:]}@{domain}"
        else:
            masked_email = f"{name}@{domain}"
    else:
        masked_email = EMAIL[:2] + '****'

    title = f"🇫🇷 katabump 续期 {status_icon} {status_text}"
    body = f"账户: {masked_email}\n时间: {current_time_str}"
    if time_left:
        body += f"\n{time_left}"

    url = f"https://api.day.app/{BARK_KEY}"
    payload = {
        "title": title,
        "body": body,
        "group": "katabump",
        "level": "timeSensitive",
    }

    try:
        r = requests.post(url, data=payload, timeout=10)
        if r.status_code == 200:
            print("📩 Bark 通知发送成功！")
        else:
            print(f"⚠️ Bark 通知发送失败: {r.text[:200]}")
    except Exception as e:
        print(f"⚠️ Bark 通知发送异常: {e}")

def send_notify(status_icon, status_text, time_left=""):
    """同时发 Telegram 和 Bark（各配了才发）"""
    send_tg_message(status_icon, status_text, time_left)
    send_bark_message(status_icon, status_text, time_left)

#  页面注入脚本
_EXPAND_JS = """
(function() {
    var ts = document.querySelector('input[name="cf-turnstile-response"]');
    if (!ts) return 'no-turnstile';
    var el = ts;
    for (var i = 0; i < 20; i++) {
        el = el.parentElement;
        if (!el) break;
        var s = window.getComputedStyle(el);
        if (s.overflow === 'hidden' || s.overflowX === 'hidden' || s.overflowY === 'hidden')
            el.style.overflow = 'visible';
        el.style.minWidth = 'max-content';
    }
    document.querySelectorAll('iframe').forEach(function(f){
        if (f.src && f.src.includes('challenges.cloudflare.com')) {
            f.style.width = '300px'; f.style.height = '65px';
            f.style.minWidth = '300px';
            f.style.visibility = 'visible'; f.style.opacity = '1';
        }
    });
    return 'done';
})()
"""

_EXISTS_JS = """
(function(){
    return document.querySelector('input[name="cf-turnstile-response"]') !== null;
})()
"""

_SOLVED_JS = """
(function(){
    var i = document.querySelector('input[name="cf-turnstile-response"]');
    return !!(i && i.value && i.value.length > 20);
})()
"""

_WININFO_JS = """
(function(){
    return {
        sx: window.screenX || 0,
        sy: window.screenY || 0,
        oh: window.outerHeight,
        ih: window.innerHeight
    };
})()
"""

# ===== 自动续期相关 =====

# 在模态框内查找 iframe 并展开，返回点击坐标
_ALTCHA_EXPAND_JS = """
(function() {
    var modal = document.querySelector('div.modal.show') || document;
    var iframes = modal.querySelectorAll('iframe');
    for (var i = 0; i < iframes.length; i++) {
        var r = iframes[i].getBoundingClientRect();
        if (r.width > 0 && r.height > 0) {
            iframes[i].style.width  = '300px';
            iframes[i].style.height = '150px';
            iframes[i].style.minWidth  = '300px';
            iframes[i].style.minHeight = '150px';
            iframes[i].style.visibility = 'visible';
            iframes[i].style.opacity = '1';
            var el = iframes[i];
            for (var j = 0; j < 10; j++) {
                el = el.parentElement;
                if (!el) break;
                el.style.overflow = 'visible';
            }
            var r2 = iframes[i].getBoundingClientRect();
            return { cx: Math.round(r2.x + 30), cy: Math.round(r2.y + r2.height / 2) };
        }
    }
    return null;
})()
"""

# 检测 ALTCHA 是否已验证通过
_ALTCHA_SOLVED_JS = """
(function(){
    var modal = document.querySelector('div.modal.show') || document;
    // hidden input 有值
    var inputs = modal.querySelectorAll('input[type="hidden"]');
    for (var i = 0; i < inputs.length; i++) {
        var n = (inputs[i].name || '').toLowerCase();
        if ((n.includes('altcha') || n.includes('captcha')) &&
            inputs[i].value && inputs[i].value.length > 20) return true;
    }
    // checkbox 变为 disabled
    var cbs = modal.querySelectorAll('input[type="checkbox"]');
    for (var j = 0; j < cbs.length; j++) {
        if (cbs[j].disabled) return true;
    }
    // widget data-state 属性
    var w = modal.querySelector('[data-state="verified"],.altcha--verified,.altcha-verified');
    if (w) return true;
    return false;
})()
"""

#  底层输入工具
def js_fill_input(sb, selector: str, text: str):
    safe_text = text.replace('\\', '\\\\').replace('"', '\\"')
    sb.execute_script(f"""
    (function(){{
        var el = document.querySelector('{selector}');
        if (!el) return;
        var nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
        if (nativeInputValueSetter) {{
            nativeInputValueSetter.call(el, "{safe_text}");
        }} else {{
            el.value = "{safe_text}";
        }}
        el.dispatchEvent(new Event('input', {{ bubbles: true }}));
        el.dispatchEvent(new Event('change', {{ bubbles: true }}));
    }})()
    """)

def _activate_window():
    for cls in ["chrome", "chromium", "Chromium", "Chrome", "google-chrome"]:
        try:
            r = subprocess.run(["xdotool", "search", "--onlyvisible", "--class", cls], capture_output=True, text=True, timeout=3)
            wids = [w for w in r.stdout.strip().split("\n") if w.strip()]
            if wids:
                subprocess.run(["xdotool", "windowactivate", "--sync", wids[0]], timeout=3, stderr=subprocess.DEVNULL)
                time.sleep(0.2)
                return
        except Exception:
            pass
    try:
        subprocess.run(["xdotool", "getactivewindow", "windowactivate"], timeout=3, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def _xdotool_click(x: int, y: int):
    _activate_window()
    try:
        subprocess.run(["xdotool", "mousemove", "--sync", str(x), str(y)], timeout=3, stderr=subprocess.DEVNULL)
        time.sleep(0.15)
        subprocess.run(["xdotool", "click", "1"], timeout=2, stderr=subprocess.DEVNULL)
    except Exception:
        os.system(f"xdotool mousemove {x} {y} click 1 2>/dev/null")

#  人机验证处理（使用 SeleniumBase 内置 uc_gui_click_captcha）
def handle_turnstile(sb) -> bool:
    print("🔍 处理 Cloudflare Turnstile 验证...")
    time.sleep(2)

    # 检查是否已静默通过
    if sb.execute_script(_SOLVED_JS):
        print("✅ 已静默通过")
        return True

    # 尝试展开 Turnstile（防止被父容器 overflow:hidden 裁剪）
    for _ in range(3):
        try: sb.execute_script(_EXPAND_JS)
        except Exception: pass
        time.sleep(0.5)

    # 使用 SeleniumBase 内置 uc_gui_click_captcha 处理 Turnstile
    # 该方法自动完成：检测验证码类型 → 定位 iframe → 计算坐标 → PyAutoGUI 平滑点击
    for attempt in range(6):
        if sb.execute_script(_SOLVED_JS):
            print(f"✅ Turnstile 通过（第 {attempt} 次尝试）")
            return True

        print(f"🖱️ 第 {attempt + 1} 次调用 uc_gui_click_captcha...")
        try:
            sb.uc_gui_click_captcha()
        except Exception as e:
            print(f"⚠️ uc_gui_click_captcha 调用异常: {e}")

        # 等待验证结果（最多 8 秒）
        for _ in range(16):
            time.sleep(0.5)
            if sb.execute_script(_SOLVED_JS):
                print(f"✅ Turnstile 通过（第 {attempt + 1} 次尝试）")
                return True

        print(f"⚠️ 第 {attempt + 1} 次未通过，重试...")

    print("  ❌ Turnstile 6 次均失败")
    return False

#  账户登录
def login(sb) -> bool:
    print(f"🌐 打开登录页面: {BASE_URL}/auth/login")
    sb.uc_open_with_reconnect(BASE_URL + "/auth/login", reconnect_time=8)
    time.sleep(8)

    # 先等待 Cloudflare 验证通过（最多等 30 秒）
    print("⏳ 等待 Cloudflare 验证通过...")
    cf_passed = False
    for i in range(30):
        page_src = sb.get_page_source() or ""
        if 'input[name="email"]' in page_src.lower() or 'name="email"' in page_src.lower():
            cf_passed = True
            print(f"✅ Cloudflare 验证已通过（{i+1}s）")
            break
        time.sleep(1)
    if not cf_passed:
        print("⚠️ Cloudflare 验证可能未通过，继续尝试...")

    try:
        sb.wait_for_element('input[type="email"]', timeout=15)
    except Exception:
        # 尝试大写选择器作为后备
        try:
            sb.wait_for_element('input[type="Email"]', timeout=5)
        except Exception:
            print("❌ 页面未加载出登录表单")
            cur_url = sb.get_current_url()
            page_title = sb.get_title() or ""
            print(f"  当前 URL: {cur_url}")
            print(f"  当前标题: {page_title}")
            sb.save_screenshot("login_load_fail.png")
            return False

    print("🍪 关闭可能的 Cookie 弹窗...")
    try:
        for btn in sb.find_elements("button"):
            if "Accept" in (btn.text or ""):
                btn.click()
                time.sleep(0.5)
                break
    except Exception:
        pass

    print(f"📧 填写邮箱...")
    js_fill_input(sb, 'input[type="email"]', EMAIL)
    time.sleep(1)
    
    print("🔑 填写密码...")
    js_fill_input(sb, 'input[type="password"]', PASSWORD)
    time.sleep(3)

    # 等待 Turnstile 验证框出现（最多 10 秒）
    print("⏳ 等待 Turnstile 验证框出现...")
    ts_found = False
    for i in range(10):
        if sb.execute_script(_EXISTS_JS):
            ts_found = True
            print(f"✅ 检测到 Turnstile（{i+1}s）")
            break
        time.sleep(1)

    if ts_found:
        if not handle_turnstile(sb):
            print("❌ 登录界面的 Turnstile 验证失败")
            sb.save_screenshot("login_turnstile_fail.png")
            return False
    else:
        print("ℹ️ 未检测到 Turnstile")

    # 登录页也可能有 ALTCHA（2026-12-04 起服务器报 error=captcha），先解掉再提交
    if not _solve_altcha(sb):
        print("❌ 登录界面的 ALTCHA 验证失败")
        sb.save_screenshot("login_altcha_fail.png")
        return False

    print("🖱️ 敲击回车提交表单...")
    sb.press_keys('input[name="password"]', '\n')

    print("⏳ 等待登录跳转...")
    for _ in range(12):
        time.sleep(1)
        cur_url = sb.get_current_url().split('?')[0].lower()
        page_title = sb.get_title() or ""
        if cur_url.startswith(f"{BASE_URL}/dashboard") or "Dashboard | KataBump" in page_title.lower():
            break

    cur_url = sb.get_current_url().split('?')[0].lower()
    page_title = sb.get_title() or ""
    if cur_url.startswith(f"{BASE_URL}/dashboard") or "Dashboard | KataBump" in page_title.lower():
        print(f"✅ 登录成功！(URL: {sb.get_current_url()}, Title: {page_title})")
        return True
        
    print(f"❌ 登录失败，页面未跳转到账户页。(URL: {sb.get_current_url()}, Title: {page_title})")
    sb.save_screenshot("login_failed.png")
    return False

# ===== 自动续期流程 =====

def _read_alert(sb):
    """读取页面所有 Bootstrap alert 的文本并拼接，找不到返回空串

    2026-12-06：KataBump 服务器详情页常驻一条 server-type 静态警告
    （changing the server type will reset...），只读第一个 alert 会
    永远读到它、掩盖真正的续期结果。改为读全部 alert 拼起来，
    调用方按关键字判断时不再被静态警告挡住。
    """
    try:
        els = sb.find_elements("div.alert", timeout=4)
        texts = [(el.text or "").strip() for el in els]
        return "\n".join(t for t in texts if t)
    except Exception:
        pass
    # find_elements 不可用时回退到读第一个
    try:
        el = sb.find_element("div.alert", timeout=4)
        return (el.text or "").strip()
    except Exception:
        return ""


def _goto_server_detail(sb) -> bool:
    """在 Dashboard 首页查找并点击 See 进入服务器详情页"""
    print("\n🖥️  正在进入服务器续期页...")
    time.sleep(5)

    # 检查页面顶部是否已有"还无法续期"全局提示
    # 非窗口日：静默退出，不发任何通知（用户 2026-11-20 定：只在窗口日跑、只在窗口日报结果）
    alert_text = _read_alert(sb)
    if alert_text and "can't renew" in alert_text.lower():
        print(f"ℹ️  非窗口日，未到续期时间，静默退出不通知: {alert_text}")
        return False

    # 多种选择器尝试查找 See 链接
    selectors = [
        'a[href*="/servers/edit?id="]',
        'td a[href*="/servers/edit"]',
        'table a[href*="/servers/edit"]',
        'table td a',
    ]

    see_link = None
    for sel in selectors:
        try:
            see_link = sb.find_element(sel, timeout=8)
            print(f"✅ 通过选择器找到链接: {sel}")
            break
        except Exception:
            continue

    # 选择器全部失败，尝试通过文本内容查找
    if see_link is None:
        print("⚠️ 选择器未命中，尝试文本匹配...")
        try:
            for a in sb.find_elements("a"):
                if (a.text or "").strip().lower() == "see":
                    see_link = a
                    print("✅ 通过文本 'See' 找到链接")
                    break
        except Exception:
            pass

    if see_link is None:
        # 打印调试信息帮助排查
        cur_url = sb.get_current_url()
        title = sb.get_title() or ""
        print(f"❌ 未找到 'See' 链接")
        print(f"当前 URL: {cur_url}")
        print(f"页面标题: {title}")
        try:
            links = sb.find_elements("a")
            print(f"     页面共 {len(links)} 个链接:")
            for a in links[:20]:
                href = a.get_attribute("href") or ""
                txt  = (a.text or "").strip()[:30]
                if href:
                    print(f"       - [{txt}] -> {href}")
        except Exception:
            pass
        sb.save_screenshot("servers_page_fail.png")
        return False

    print("🖱️  点击 'See' 进入服务器详情页...")
    see_link.click()
    time.sleep(5)
    print(f"📄 当前页面: {sb.get_current_url()}")
    return True


def _open_renew_modal(sb) -> bool:
    """滚动到 Renew 按钮并点击，打开模态框"""
    print("\n🔄 查找 Renew 按钮...")
    try:
        renew_btn = sb.find_element('button[data-bs-target="#renew-modal"]', timeout=10)
    except Exception:
        try:
            renew_btn = sb.find_element('button.btn.btn-outline-primary', timeout=5)
        except Exception:
            print("  ❌ 未找到 Renew 按钮")
            return False

    sb.execute_script("""
        (function(){
            var btn = document.querySelector('button[data-bs-target="#renew-modal"]')
                     || document.querySelector('button.btn.btn-outline-primary');
            if (btn) btn.scrollIntoView({behavior:'smooth',block:'center'});
        })()
    """)
    time.sleep(0.8)
    renew_btn.click()
    print("🖱️ 已点击 Renew 按钮，等待确认框...")
    time.sleep(3)

    try:
        sb.find_element('div.modal.show', timeout=5)
        print("✅ Renew 模态框已弹出")
        return True
    except Exception:
        print("⚠️ 模态框未弹出")
        return False


def _solve_altcha(sb) -> bool:
    """处理 ALTCHA 人机验证（登录页与续期模态框通用）。

    先检测页面上有无 ALTCHA；没有则直接返回 True（无操作），
    这样在登录页调用是安全的。存在时尝试点击触发 PoW，等待通过。
    """
    print("\n🔐 处理 ALTCHA 人机验证...")
    time.sleep(2)

    # 先检查是否已自动通过
    try:
        if sb.execute_script(_ALTCHA_SOLVED_JS):
            print("✅ ALTCHA 已自动通过")
            return True
    except Exception:
        pass

    # 检测页面上是否存在 ALTCHA 部件；不存在则无需处理
    try:
        has_altcha = sb.execute_script("""
            (function(){
                if (document.querySelector('altcha-widget, .altcha, [data-altcha]')) return true;
                var inputs = document.querySelectorAll('input[type="hidden"]');
                for (var i = 0; i < inputs.length; i++) {
                    var n = (inputs[i].name || '').toLowerCase();
                    if (n.includes('altcha') || n.includes('captcha')) return true;
                }
                return false;
            })()
        """)
    except Exception:
        has_altcha = False
    if not has_altcha:
        print("ℹ️ 未检测到 ALTCHA，无需处理")
        return True

    # 展开并获取坐标（iframe 场景）
    coords = None
    try:
        coords = sb.execute_script(_ALTCHA_EXPAND_JS)
    except Exception:
        pass
    if coords:
        print(f"  📍 找到验证码 iframe 坐标: ({coords['cx']}, {coords['cy']})")

    # 最多尝试 3 轮
    for attempt in range(3):
        try:
            if sb.execute_script(_ALTCHA_SOLVED_JS):
                print(f"✅ ALTCHA 验证通过（第 {attempt + 1} 轮）")
                return True
        except Exception:
            pass

        # 策略 A: 直接点击 altcha-widget 元素本身
        try:
            widgets = sb.find_elements('altcha-widget')
            for w in widgets:
                try:
                    w.click()
                    print("🖱️ SeleniumBase 点击 altcha-widget")
                except Exception:
                    pass
        except Exception:
            pass

        # 策略 B: xdotool 物理点击 iframe 坐标
        if coords:
            try:
                wi = sb.execute_script(_WININFO_JS)
            except Exception:
                wi = {"sx": 0, "sy": 0, "oh": 800, "ih": 768}
            bar = wi["oh"] - wi["ih"]
            ax = coords["cx"] + wi["sx"]
            ay = coords["cy"] + wi["sy"] + bar
            print(f"🖱️  ALTCHA点击复选框  ({ax}, {ay})")
            _xdotool_click(ax, ay)

        # 策略 C: SeleniumBase 点击页面内 iframe 元素
        try:
            iframes = sb.find_elements('iframe')
            for iframe in iframes:
                try:
                    iframe.click()
                    print("🖱️  SeleniumBase 点击 iframe")
                except Exception:
                    pass
        except Exception:
            pass

        # 策略 D: JS 遍历全文档可点击元素（模态框优先，无模态框则整页）
        sb.execute_script("""
            (function(){
                var root = document.querySelector('div.modal.show') || document;
                var iframes = root.querySelectorAll('iframe');
                for (var i = 0; i < iframes.length; i++) {
                    iframes[i].click();
                    iframes[i].dispatchEvent(new MouseEvent('click', {bubbles:true}));
                }
                var labels = root.querySelectorAll('label');
                for (var j = 0; j < labels.length; j++) {
                    var txt = (labels[j].textContent || '').toLowerCase();
                    if (txt.includes('robot') || txt.includes('captcha') || txt.includes('verify'))
                        labels[j].click();
                }
                var cbs = root.querySelectorAll('input[type="checkbox"]');
                for (var k = 0; k < cbs.length; k++) {
                    if (!cbs[k].disabled) {
                        cbs[k].click();
                        cbs[k].dispatchEvent(new MouseEvent('click', {bubbles:true}));
                    }
                }
            })()
        """)

        # 等待验证结果
        for _ in range(6):
            time.sleep(1)
            try:
                if sb.execute_script(_ALTCHA_SOLVED_JS):
                    print(f"✅ ALTCHA 验证通过（第 {attempt + 1} 轮）")
                    return True
            except Exception:
                pass

        print(f"  ⚠️ 第 {attempt + 1} 轮未通过，重试...")
        try:
            new_coords = sb.execute_script(_ALTCHA_EXPAND_JS)
            if new_coords:
                coords = new_coords
        except Exception:
            pass

    print("  ❌ ALTCHA 3 轮均失败")
    return False


def _read_expiry(sb):
    """从服务器详情页文本里提取到期日（YYYY-MM-DD），找不到返回空串。

    2026-12-06 教训：只靠 alert 关键字判断续期成败不可靠——
    页面常驻一条 server-type 静态警告，成功/失败提示可能根本不出
    现在 alert 里。到期日才是硬证据：续前续后各读一次，对比才算数。
    """
    try:
        txt = sb.get_text("body") or ""
    except Exception:
        return ""
    import re
    # 优先找“到期”附近的日期；找不到则取页面里最晚的未来日期
    m = re.search(r"到期[^0-9]{0,20}(\d{4}-\d{2}-\d{2})", txt)
    if m:
        return m.group(1)
    dates = re.findall(r"20\d{2}-\d{2}-\d{2}", txt)
    return dates[-1] if dates else ""


def _submit_renew(sb):
    """点击模态框内的 Renew 提交按钮。

    2026-12-13 根因（04:08 班 dump 实证）：ALTCHA 通过瞬间，模态框
    主按钮文本还是 "Verifying... 100%" 且 disabled，稍后才翻回
    Renew 并可用。旧版只在那一刻按文本查一次，查不到就放弃，
    之后 15 秒只等模态框关闭、从不复查按钮——12-06/12-10 多班
    全是这么失败的。改为轮询最多 60 秒：等主按钮 enabled 且文本
    不再含 verifying 时再点（优先文本含 renew 的，其次
    .btn-primary 且不是 Close）。
    """
    print("🖱️  点击模态框中的 Renew 按钮（轮询等按钮可用，最多 60 秒）...")
    clicked = False
    start = time.time()
    deadline = start + 60
    last_state = ""
    stuck_dumped = False
    while time.time() < deadline and not clicked:
        try:
            state = sb.execute_script("""
                (function(){
                    var modal = document.querySelector('div.modal.show');
                    if (!modal) return {modal:false};
                    var bs = modal.querySelectorAll('button');
                    var out = {modal:true, buttons:[]};
                    for (var i = 0; i < bs.length; i++) {
                        out.buttons.push({
                            idx: i,
                            text: (bs[i].textContent || '').trim(),
                            cls: (bs[i].className || '').toString(),
                            disabled: !!bs[i].disabled,
                            visible: !!(bs[i].offsetWidth || bs[i].offsetHeight)
                        });
                    }
                    return out;
                })()
            """)
        except Exception as e:
            print(f"  ⚠️ 轮询按钮异常: {e}")
            time.sleep(2)
            continue
        if not state or not state.get("modal"):
            print("  ✅ 模态框已关闭（可能已提交）")
            return True
        btns = state.get("buttons", [])
        desc = "; ".join(
            f"{b['text']!r} disabled={b['disabled']}" for b in btns if b["visible"]
        )
        if desc != last_state:
            print(f"  🔍 模态框按钮: {desc}")
            last_state = desc
        # 候选：enabled、可见、文本不含 verifying；renew 文本优先，其次 btn-primary
        cands = [b for b in btns
                 if b["visible"] and not b["disabled"]
                 and "verifying" not in b["text"].lower()
                 and b["text"].strip().lower() not in ("", "close")]
        target = None
        for b in cands:
            if "renew" in b["text"].lower():
                target = b
                break
        if target is None:
            for b in cands:
                if "btn-primary" in b["cls"]:
                    target = b
                    break
        if target is not None:
            try:
                ok = sb.execute_script(f"""
                    (function(){{
                        var modal = document.querySelector('div.modal.show');
                        if (!modal) return false;
                        var bs = modal.querySelectorAll('button');
                        var b = bs[{target['idx']}];
                        if (!b || b.disabled) return false;
                        b.click();
                        return true;
                    }})()
                """)
                if ok:
                    print(f"  ✅ 已点击提交按钮: {target['text']!r}")
                    clicked = True
                    break
            except Exception as e:
                print(f"  ⚠️ 点击提交按钮异常: {e}")

        # 2026-12-14 实证：按钮可整整 60 秒卡在 "Verifying... 100%"
        # disabled 不翻回。卡住 25 秒后 dump 模态框状态；若 ALTCHA
        # token 已写入 hidden input（服务端仍会校验），只是 UI 没翻回，
        # 则启用主按钮提交；token 没生成则不硬交，继续轮询。
        if not clicked and not stuck_dumped and time.time() - start > 25:
            stuck_dumped = True
            try:
                diag = sb.execute_script("""
                    (function(){
                        var modal = document.querySelector('div.modal.show');
                        if (!modal) return {modal:false};
                        var out = {modal:true, hidden:[], widgets:[], forms:[], buttons:[]};
                        var hs = modal.querySelectorAll('input[type="hidden"]');
                        for (var i = 0; i < hs.length; i++)
                            out.hidden.push({name: hs[i].name || '', len: (hs[i].value || '').length});
                        var ws = modal.querySelectorAll('altcha-widget, .altcha, [data-altcha]');
                        for (var j = 0; j < ws.length; j++)
                            out.widgets.push({tag: ws[j].tagName, cls: (ws[j].className || '').toString(),
                                              state: ws[j].getAttribute('data-state') || ''});
                        var fs = modal.querySelectorAll('form');
                        for (var k = 0; k < fs.length; k++)
                            out.forms.push({action: fs[k].getAttribute('action') || '',
                                            method: fs[k].getAttribute('method') || ''});
                        var bs = modal.querySelectorAll('button');
                        for (var m = 0; m < bs.length; m++)
                            out.buttons.push({text: (bs[m].textContent || '').trim(),
                                              type: bs[m].getAttribute('type') || '',
                                              cls: (bs[m].className || '').toString(),
                                              disabled: !!bs[m].disabled});
                        return out;
                    })()
                """)
                print(f"  🔍 卡住诊断: {diag}")
                has_token = any(
                    ("altcha" in h["name"].lower() or "captcha" in h["name"].lower())
                    and h["len"] > 20
                    for h in diag.get("hidden", [])
                )
                if has_token:
                    ok = sb.execute_script("""
                        (function(){
                            var modal = document.querySelector('div.modal.show');
                            if (!modal) return false;
                            var b = modal.querySelector('button.btn-primary');
                            if (!b) return false;
                            b.disabled = false;
                            b.click();
                            return true;
                        })()
                    """)
                    print(f"  🖱️ ALTCHA token 已生成、UI 卡住，启用主按钮提交: {ok}")
                    if ok:
                        clicked = True
                        break
                else:
                    print("  ⚠️ ALTCHA token 未生成，不硬交，继续轮询")
            except Exception as e:
                print(f"  ⚠️ 卡住诊断异常: {e}")
        time.sleep(2)

    if not clicked:
        print("  ❌ 60 秒内没等到可点的 Renew 按钮，放弃提交")

    # 等模态框消失（提交成功的标志之一），最多等 15 秒
    closed = False
    for _ in range(15):
        time.sleep(1)
        try:
            modal = sb.find_elements("div.modal.show")
            if not modal:
                print("  ✅ 模态框已关闭")
                closed = True
                break
        except Exception:
            break
    if not closed:
        print("  ⚠️ 15 秒后模态框仍未关闭，提交可能未生效")
    time.sleep(5)
    return clicked


def _check_renew_result(sb, expiry_before=""):
    """判断续期结果并推送通知。

    2026-12-06 改：到期日前后对比是唯一硬证据，优先于 alert 文本。
    - 到期日往后推了 → 续期成功。
    - 到期日没变 + 提示含 can't renew → 已续过/未到窗口，静默。
    - 到期日没变 + 无成功关键字 → 续期未生效，必须明确报出来，
      不能再发含糊的“续期操作已执行”。
    """
    print("\n📋 检查续期结果...")
    expiry_after = _read_expiry(sb)
    print(f"📅 到期日：续前 {expiry_before or '未知'} → 续后 {expiry_after or '未知'}")
    if expiry_before and expiry_after and expiry_after > expiry_before:
        send_notify("✅", "续期成功", f"到期日 {expiry_before} → {expiry_after}")
        return

    alert_text = _read_alert(sb)
    if not alert_text:
        time.sleep(3)
        alert_text = _read_alert(sb)

    if alert_text:
        print(f"📩 页面提示: {alert_text}")
        low = alert_text.lower()
        if "can't renew" in low or "unable" in low:
            # 非窗口日：静默退出，不发任何通知（用户 2026-11-20 定）
            print("ℹ️  非窗口日，未到续期时间，静默退出不通知")
        elif any(kw in low for kw in ("renewed", "success", "extended")):
            send_notify("✅", "续期成功", alert_text)
        else:
            # 到期日没变、又无成功关键字：明确报未生效，不要含糊
            send_notify("❌", "续期未确认",
                        f"到期日未变（{expiry_before or '未知'}），页面提示：{alert_text}")
    else:
        print("ℹ️ 未检测到明确的提示框，可能续期操作未生效")
        send_notify("❌", "续期未确认",
                    f"到期日未变（{expiry_before or '未知'}），未检测到明确提示")


def renew_server(sb):
    """登录成功后调用：自动进入详情页 -> Renew -> ALTCHA -> 提交"""
    print("\n" + "#" * 25)
    print("  开始自动续期流程")
    print("#" * 25)

    if not _goto_server_detail(sb):
        return

    # 先读当前到期日，作为续期是否生效的硬证据
    expiry_before = _read_expiry(sb)
    print(f"📅 当前到期日：{expiry_before or '未知'}")

    if not _open_renew_modal(sb):
        return

    altcha_ok = _solve_altcha(sb)
    if not altcha_ok:
        print("⚠️ ALTCHA 验证未通过，仍尝试提交 Renew...")

    _submit_renew(sb)
    _check_renew_result(sb, expiry_before)


#  脚本执行入口 (可选代理)
def main():
    print("#" * 25)
    print("   katabump 自动登录续期")
    print("#" * 25)

    IS_PROXY = os.environ.get("IS_PROXY", "false").lower() == "true"
    proxy_str = os.environ.get("PROXY_SERVER", "").strip() or "http://127.0.0.1:1081"
    sb_kwargs = {"uc": True, "headless": False}

    if IS_PROXY:
        print(f"🔗 挂载代理: {proxy_str}")
        sb_kwargs["proxy"] = proxy_str
    else:
        print("🌐 未使用代理，直连访问")
    
    print("🚀 启动浏览器...")
    with SB(**sb_kwargs) as sb:
        # print("✅ 浏览器已启动")
        try:
            sb.open("https://api.ip.sb/ip")
            print(f"📍  当前出口IP: {sb.get_text('body')}")
        except Exception:
            pass

        if login(sb):
            renew_server(sb)   # 登录成功后自动续期
        else:
            print("\n❌ 登录失败，终止后续续期操作。")
            send_notify("❌", "登录失败", "未知")

if __name__ == "__main__":
    main()

