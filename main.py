import json
import os
import threading
import urllib.request
import urllib.error
import ssl
import certifi
import os.path
import arabic_reshaper
from bidi.algorithm import get_display
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.utils import get_color_from_hex
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup

API_BASE = "https://botapi.rubika.ir/v3"
BG, PANEL, ACCENT, TEXT, MUTED = "#101820", "#192630", "#35B9A6", "#F2F6F7", "#9FB0B8"

# Android system Arabic fonts; use the first available font for Persian glyph coverage.
FONT_CANDIDATES = (
    "/system/fonts/NotoNaskhArabicUI-Regular.ttf",
    "/system/fonts/NotoNaskhArabic-Regular.ttf",
    "/system/fonts/NotoSansArabic-Regular.ttf",
    "/system/fonts/DroidSans.ttf",
)
PERSIAN_FONT = next((p for p in FONT_CANDIDATES if os.path.isfile(p)), None)


def rtl(value):
    """Shape Persian/Arabic letters and apply bidirectional display ordering."""
    value = str(value)
    try:
        return get_display(arabic_reshaper.reshape(value))
    except Exception:
        return value


def api_call(token, method, payload=None):
    url = f"{API_BASE}/{token}/{method}"
    body = json.dumps(payload or {}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(req, timeout=20, context=ssl_context) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:250]}")
    except Exception as exc:
        raise RuntimeError(str(exc))
    if result.get("status") != "OK":
        raise RuntimeError(result.get("status_det") or result.get("status") or "پاسخ نامعتبر از API")
    return result.get("data") or {}


def pick(obj, *keys, default=None):
    if not isinstance(obj, dict):
        return default
    for key in keys:
        value = obj.get(key)
        if value not in (None, ""):
            return value
    return default


class RubigramApp(App):
    def build(self):
        self.title = "Rubigram"
        self.token, self.bot_name, self.offset = "", "ربات من", None
        self.chats, self.active_chat, self.busy = {}, None, False
        self.poll_event = None
        Window.clearcolor = get_color_from_hex(BG)
        self.root_box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        self.show_login()
        try:
            with open(os.path.join(self.user_data_dir, "session.json"), encoding="utf-8") as f:
                saved = json.load(f).get("token", "")
            if saved:
                self.token_input.text = saved
                self.set_text(self.login_status, "در حال اتصال…")
                threading.Thread(target=self.login_worker, args=(saved,), daemon=True).start()
        except Exception:
            pass
        return self.root_box

    def label(self, value, size=14, color=TEXT, **kw):
        return Label(text=(str(value) if kw.get("markup") else rtl(value)), font_name=PERSIAN_FONT or "Roboto", font_size=dp(size), color=get_color_from_hex(color),
                     halign="right", valign="middle", **kw)

    def set_text(self, widget, value):
        widget.text = rtl(value)

    def button(self, value, callback, color=ACCENT, height=46):
        b = Button(text=rtl(value), font_name=PERSIAN_FONT or "Roboto", size_hint_y=None, height=dp(height), background_normal="",
                   background_color=get_color_from_hex(color), color=get_color_from_hex("#071614"),
                   font_size=dp(15), bold=True)
        b.bind(on_release=lambda *_: callback())
        return b

    def show_login(self, error=""):
        self.root_box.clear_widgets()
        self.root_box.add_widget(self.label("[b]Rubigram[/b]", 30, ACCENT, markup=True, size_hint_y=None, height=dp(65)))
        self.root_box.add_widget(self.label("مدیریت و گفت‌وگوی ربات روبیکا", 15, MUTED, size_hint_y=None, height=dp(35)))
        self.root_box.add_widget(self.label("توکن ربات", 14, TEXT, size_hint_y=None, height=dp(30)))
        self.token_input = TextInput(hint_text=rtl("توکن را وارد کن"), font_name=PERSIAN_FONT or "Roboto", password=True, multiline=False,
            size_hint_y=None, height=dp(52), padding=[dp(12), dp(14)], background_normal="",
            background_active="", background_color=get_color_from_hex(PANEL),
            foreground_color=get_color_from_hex(TEXT), cursor_color=get_color_from_hex(ACCENT))
        self.root_box.add_widget(self.token_input)
        self.login_status = self.label(error, 12, "#FF8D8D", size_hint_y=None, height=dp(48))
        self.root_box.add_widget(self.login_status)
        self.root_box.add_widget(self.button("اتصال به ربات", self.login))
        self.root_box.add_widget(Label())
        self.root_box.add_widget(self.label("توکن را محرمانه نگه دار و در اختیار دیگران قرار نده.", 11, MUTED, size_hint_y=None, height=dp(40)))

    def login(self):
        token = self.token_input.text.strip()
        if not token:
            self.set_text(self.login_status, "ابتدا توکن را وارد کن.")
            return
        self.set_text(self.login_status, "در حال بررسی توکن…")
        threading.Thread(target=self.login_worker, args=(token,), daemon=True).start()

    def login_worker(self, token):
        try:
            info = api_call(token, "getMe", {})
            Clock.schedule_once(lambda dt: self.login_ok(token, info))
        except Exception as exc:
            msg = str(exc)
            Clock.schedule_once(lambda dt: self.login_error(msg))

    def login_error(self, message):
        self.set_text(self.login_status, "اتصال ناموفق: " + message[:180])

    def login_ok(self, token, info):
        self.token = token
        bot_data = pick(info, "bot", default=info)
        self.bot_name = pick(bot_data, "name", "username", "bot_name", default="ربات روبیکا")
        self.offset = None
        try:
            with open(os.path.join(self.user_data_dir, "session.json"), "w", encoding="utf-8") as f:
                json.dump({"token": token}, f)
        except Exception:
            pass
        self.show_home()
        self.refresh()
        self.poll_event = Clock.schedule_interval(lambda dt: self.refresh(), 8)

    def show_home(self):
        self.root_box.clear_widgets()
        header = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        header.add_widget(self.label("[b]Rubigram[/b]", 21, ACCENT, markup=True))
        header.add_widget(self.button("↻", self.refresh, height=42))
        header.add_widget(self.button("خروج", self.logout, color="#D88989", height=42))
        self.root_box.add_widget(header)
        self.root_box.add_widget(self.label("ربات: " + str(self.bot_name), 13, MUTED, size_hint_y=None, height=dp(26)))
        self.status = self.label("در انتظار پیام‌ها…", 11, MUTED, size_hint_y=None, height=dp(26))
        self.root_box.add_widget(self.status)
        self.chat_area = BoxLayout(orientation="vertical", spacing=dp(8))
        self.root_box.add_widget(self.chat_area)
        self.render()

    def render(self):
        self.chat_area.clear_widgets()
        if self.active_chat is not None:
            top = BoxLayout(size_hint_y=None, height=dp(42))
            top.add_widget(self.button("← گفتگوها", self.back, color="#38515D", height=40))
            top.add_widget(self.label("گفتگو", 16))
            self.chat_area.add_widget(top)
            scroll = ScrollView()
            messages = GridLayout(cols=1, spacing=dp(7), size_hint_y=None, padding=[0, dp(5)])
            messages.bind(minimum_height=messages.setter("height"))
            for msg in self.chats.get(self.active_chat, {}).get("messages", [])[-100:]:
                bubble = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(70), padding=dp(8), spacing=dp(2))
                bubble.add_widget(self.label(msg["text"], 14, TEXT, size_hint_y=None, height=dp(45)))
                bubble.add_widget(self.label(msg["time"], 10, MUTED, size_hint_y=None, height=dp(17)))
                from kivy.graphics import Color, RoundedRectangle
                with bubble.canvas.before:
                    Color(*get_color_from_hex("#24483F" if msg.get("out") else PANEL))
                    rect = RoundedRectangle(pos=bubble.pos, size=bubble.size, radius=[dp(12)])
                bubble.bind(pos=lambda inst, val, shape=rect: setattr(shape, "pos", val),
                            size=lambda inst, val, shape=rect: setattr(shape, "size", val))
                messages.add_widget(bubble)
            scroll.add_widget(messages)
            self.chat_area.add_widget(scroll)
            compose = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(6))
            self.message_input = TextInput(hint_text=rtl("پیام…"), font_name=PERSIAN_FONT or "Roboto", multiline=False, background_normal="",
                background_active="", background_color=get_color_from_hex(PANEL),
                foreground_color=get_color_from_hex(TEXT), cursor_color=get_color_from_hex(ACCENT),
                padding=[dp(10), dp(12)])
            compose.add_widget(self.message_input)
            compose.add_widget(self.button("ارسال", self.send, height=48))
            self.chat_area.add_widget(compose)
        else:
            scroll = ScrollView()
            self.chat_list = GridLayout(cols=1, spacing=dp(8), size_hint_y=None, padding=[0, dp(4)])
            self.chat_list.bind(minimum_height=self.chat_list.setter("height"))
            if not self.chats:
                self.chat_list.add_widget(self.label("هنوز گفتگویی دریافت نشده است.\nبه رباتت در روبیکا پیام بده و تازه‌سازی کن.", 14, MUTED, size_hint_y=None, height=dp(100)))
            for cid, chat in sorted(self.chats.items(), key=lambda pair: pair[1].get("stamp", 0), reverse=True):
                preview = chat.get("preview", "گفتگوی جدید")
                b = self.button(f"{chat.get('title', cid)}\n{preview[:55]}", lambda key=cid: self.open_chat(key), color="#20333D", height=68)
                b.color = get_color_from_hex(TEXT)
                self.chat_list.add_widget(b)
            scroll.add_widget(self.chat_list)
            self.chat_area.add_widget(scroll)

    def back(self):
        self.active_chat = None
        self.render()

    def open_chat(self, cid):
        self.active_chat = cid
        self.render()

    def refresh(self):
        if not self.token or self.busy:
            return
        self.busy = True
        threading.Thread(target=self.updates_worker, daemon=True).start()

    def updates_worker(self):
        try:
            payload = {"limit": 100}
            if self.offset is not None:
                payload["offset_id"] = self.offset
            data = api_call(self.token, "getUpdates", payload)
            Clock.schedule_once(lambda dt: self.apply_updates(data.get("updates") or [], data.get("next_offset_id")))
        except Exception as exc:
            msg = str(exc)
            Clock.schedule_once(lambda dt: self.updates_failed(msg))

    def updates_failed(self, message):
        self.busy = False
        if hasattr(self, "status"):
            self.set_text(self.status, "خطا: " + message[:130])

    def apply_updates(self, updates, next_offset):
        self.busy = False
        if next_offset is not None:
            self.offset = next_offset
        fresh = 0
        for update in updates:
            msg = pick(update, "message", "new_message", default=update)
            cid = pick(msg, "chat_id", "object_guid", "chat_guid") or pick(update, "chat_id", "object_guid")
            if not cid:
                chat = pick(msg, "chat", default={})
                cid = pick(chat, "chat_id", "object_guid", "guid")
            if not cid:
                continue
            body = pick(msg, "text", "message_text", default="[پیام غیرمتنی]")
            sender = pick(msg, "sender", "user", default={})
            title = pick(sender, "first_name", "name", "username", default=str(cid))
            stamp_raw = pick(msg, "time", "timestamp", "date", default="")
            try:
                stamp = float(stamp_raw)
                stamp = stamp / 1000 if stamp > 10**12 else stamp
                time_label = datetime.fromtimestamp(stamp).strftime("%H:%M")
            except Exception:
                stamp, time_label = 0, str(stamp_raw)
            chat = self.chats.setdefault(cid, {"title": str(title), "messages": [], "stamp": stamp})
            item = {"text": str(body), "time": time_label, "out": False}
            if not chat["messages"] or chat["messages"][-1] != item:
                chat["messages"].append(item)
                fresh += 1
            chat["preview"], chat["stamp"] = str(body), stamp
        if hasattr(self, "status"):
            self.set_text(self.status, f"به‌روزرسانی خودکار فعال است • {fresh} پیام تازه")
        if self.active_chat is None or self.active_chat in self.chats:
            self.render()

    def send(self):
        body = self.message_input.text.strip()
        if not body or self.active_chat is None:
            return
        self.message_input.disabled = True
        threading.Thread(target=self.send_worker, args=(self.active_chat, body), daemon=True).start()

    def send_worker(self, cid, body):
        try:
            api_call(self.token, "sendMessage", {"chat_id": cid, "text": body})
            Clock.schedule_once(lambda dt: self.send_ok(cid, body))
        except Exception as exc:
            msg = str(exc)
            Clock.schedule_once(lambda dt: self.send_error(msg))

    def send_ok(self, cid, body):
        self.message_input.disabled = False
        self.message_input.text = ""
        self.chats[cid]["messages"].append({"text": body, "time": datetime.now().strftime("%H:%M"), "out": True})
        self.chats[cid]["preview"] = body
        self.render()

    def send_error(self, message):
        self.message_input.disabled = False
        self.popup("ارسال ناموفق", message)

    def popup(self, title, message):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(self.label(message, 13))
        pop = Popup(title=title, content=box, size_hint=(.88, .38))
        box.add_widget(self.button("باشه", pop.dismiss))
        pop.open()

    def logout(self):
        if self.poll_event:
            self.poll_event.cancel()
        self.token, self.offset = "", None
        self.chats.clear()
        self.active_chat = None
        try:
            os.remove(os.path.join(self.user_data_dir, "session.json"))
        except Exception:
            pass
        self.show_login()


class CrashReportApp(App):
    """Fallback screen that keeps Python startup exceptions visible to the user."""
    def __init__(self, report, **kwargs):
        super().__init__(**kwargs)
        self.report = report

    def build(self):
        self.title = "Rubigram - Crash report"
        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        root.add_widget(Label(
            text="Rubigram هنگام اجرا با خطا روبه‌رو شد.\nاز این صفحه اسکرین‌شات بگیر و بفرست.",
            size_hint_y=None, height=dp(80), color=(1, 0.45, 0.45),
            halign="center", valign="middle"
        ))
        details = TextInput(
            text=self.report, readonly=True, multiline=True,
            size_hint_y=1, font_size=dp(11)
        )
        root.add_widget(details)
        root.add_widget(Label(
            text="گزارش در حافظه داخلی برنامه نیز ذخیره شده است.",
            size_hint_y=None, height=dp(32)
        ))
        return root


if __name__ == "__main__":
    try:
        RubigramApp().run()
    except BaseException:
        import traceback
        report = traceback.format_exc()
        try:
            from kivy.app import App as KivyApp
            app = KivyApp.get_running_app()
            if app:
                report_path = os.path.join(app.user_data_dir, "crash-report.txt")
                with open(report_path, "w", encoding="utf-8") as report_file:
                    report_file.write(report)
        except Exception:
            pass
        try:
            CrashReportApp(report).run()
        except BaseException:
            print(report)
            raise
