
import telebot
from telebot import types
import sqlite3
import requests
from bs4 import BeautifulSoup
import json
import time
import threading
import re
import random
import logging
from datetime import datetime

# ── patch يضمن إرسال style و icon_custom_emoji_id لـ Telegram API ──
try:
    import telebot as _tb_compat
    _ikb_orig_init = _tb_compat.types.InlineKeyboardButton.__init__
    def _ikb_patched_init(self, *_a, **_kw):
        _extra = {k: _kw.pop(k) for k in ('style', 'icon_custom_emoji_id') if k in _kw}
        _ikb_orig_init(self, *_a, **_kw)
        for _k, _v in _extra.items(): self.__dict__[_k] = _v
    _tb_compat.types.InlineKeyboardButton.__init__ = _ikb_patched_init
    _ikb_orig_dict = _tb_compat.types.InlineKeyboardButton.to_dict
    def _ikb_patched_dict(self):
        d = _ikb_orig_dict(self)
        for _k in ('style', 'icon_custom_emoji_id'):
            if _k in self.__dict__ and self.__dict__[_k]:
                d[_k] = self.__dict__[_k]
        return d
    _tb_compat.types.InlineKeyboardButton.to_dict = _ikb_patched_dict
except Exception: pass

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════
#            إعدادات البوت
# ═══════════════════════════════════════════
BOT_TOKEN      = "8754895179:AAEiB-XZrrY7c1rWIwOvVAr4ugrv0xXkW9Y"
ADMIN_IDS      = [7747270285]
LOG_CHANNEL_ID = -1003971972615

SQUAD_BASE    = "http://51.77.221.209/ints"
SQUAD_USER    = "ahmadsy1091"
SQUAD_PASS    = "ahmadsy1091"
SQUAD_LOGIN   = SQUAD_BASE + "/login"
SQUAD_SIGNIN  = SQUAD_BASE + "/signin"
SQUAD_NUMBERS = SQUAD_BASE + "/agent/res/data_smsnumbers.php"
SQUAD_CDR     = SQUAD_BASE + "/agent/SMSCDRReports"

DB_NAME = "ultra_squad.db"

COUNTRY_MAP = {
    "966":"🇸🇦 السعودية","971":"🇦🇪 الإمارات","964":"🇮🇶 العراق","965":"🇰🇼 الكويت",
    "962":"🇯🇴 الأردن","963":"🇸🇾 سوريا","967":"🇾🇪 اليمن","970":"🇵🇸 فلسطين",
    "961":"🇱🇧 لبنان","968":"🇴🇲 عُمان","973":"🇧🇭 البحرين","974":"🇶🇦 قطر",
    "20":"🇪🇬 مصر","212":"🇲🇦 المغرب","213":"🇩🇿 الجزائر","216":"🇹🇳 تونس",
    "218":"🇱🇾 ليبيا","249":"🇸🇩 السودان","252":"🇸🇴 الصومال","253":"🇩🇯 جيبوتي",
    "222":"🇲🇷 موريتانيا","269":"🇰🇲 جزر القمر",
    "93":"🇦🇫 أفغانستان",
    "91":"🇮🇳 الهند","86":"🇨🇳 الصين","81":"🇯🇵 اليابان","82":"🇰🇷 كوريا الجنوبية",
    "62":"🇮🇩 إندونيسيا","60":"🇲🇾 ماليزيا","63":"🇵🇭 الفلبين","66":"🇹🇭 تايلاند",
    "84":"🇻🇳 فيتنام","65":"🇸🇬 سنغافورة","92":"🇵🇰 باكستان","880":"🇧🇩 بنغلاديش",
    "98":"🇮🇷 إيران","90":"🇹🇷 تركيا","7":"🇷🇺 روسيا","77":"🇰🇿 كازاخستان",
    "994":"🇦🇿 أذربيجان","995":"🇬🇪 جورجيا","374":"🇦🇲 أرمينيا","993":"🇹🇲 تركمانستان",
    "996":"🇰🇬 قيرغيزستان","992":"🇹🇯 طاجيكستان","998":"🇺🇿 أوزبكستان",
    "95":"🇲🇲 ميانمار","855":"🇰🇭 كمبوديا","856":"🇱🇦 لاوس","977":"🇳🇵 نيبال",
    "94":"🇱🇰 سريلانكا","960":"🇲🇻 المالديف","975":"🇧🇹 بوتان","976":"🇲🇳 منغوليا",
    "850":"🇰🇵 كوريا الشمالية","886":"🇹🇼 تايوان","852":"🇭🇰 هونغ كونغ",
    "853":"🇲🇴 ماكاو","670":"🇹🇱 تيمور الشرقية","673":"🇧🇳 بروناي",
    "44":"🇬🇧 بريطانيا","33":"🇫🇷 فرنسا","49":"🇩🇪 ألمانيا","34":"🇪🇸 إسبانيا",
    "39":"🇮🇹 إيطاليا","31":"🇳🇱 هولندا","32":"🇧🇪 بلجيكا","41":"🇨🇭 سويسرا",
    "43":"🇦🇹 النمسا","46":"🇸🇪 السويد","47":"🇳🇴 النرويج","45":"🇩🇰 الدنمارك",
    "358":"🇫🇮 فنلندا","48":"🇵🇱 بولندا","380":"🇺🇦 أوكرانيا","375":"🇧🇾 بيلاروسيا",
    "40":"🇷🇴 رومانيا","36":"🇭🇺 المجر","420":"🇨🇿 التشيك","421":"🇸🇰 سلوفاكيا",
    "385":"🇭🇷 كرواتيا","381":"🇷🇸 صربيا","387":"🇧🇦 البوسنة","389":"🇲🇰 مقدونيا",
    "359":"🇧🇬 بلغاريا","30":"🇬🇷 اليونان","351":"🇵🇹 البرتغال",
    "353":"🇮🇪 أيرلندا","354":"🇮🇸 آيسلندا","370":"🇱🇹 ليتوانيا","371":"🇱🇻 لاتفيا",
    "372":"🇪🇪 إستونيا","373":"🇲🇩 مولدوفا","352":"🇱🇺 لكسمبورغ","356":"🇲🇹 مالطا",
    "357":"🇨🇾 قبرص","355":"🇦🇱 ألبانيا","382":"🇲🇪 الجبل الأسود","386":"🇸🇮 سلوفينيا",
    "1":"🇺🇸 أمريكا","55":"🇧🇷 البرازيل","52":"🇲🇽 المكسيك","54":"🇦🇷 الأرجنتين",
    "57":"🇨🇴 كولومبيا","56":"🇨🇱 تشيلي","51":"🇵🇪 بيرو","58":"🇻🇪 فنزويلا",
    "27":"🇿🇦 جنوب أفريقيا","234":"🇳🇬 نيجيريا","254":"🇰🇪 كينيا","233":"🇬🇭 غانا",
    "255":"🇹🇿 تنزانيا","256":"🇺🇬 أوغندا","251":"🇪🇹 إثيوبيا","237":"🇨🇲 الكاميرون",
    "61":"🇦🇺 أستراليا","64":"🇳🇿 نيوزيلندا",
}

# ═══════════════════════════════════════════
# دالة استخراج الدولة من الرقم (FIX الأساسي)
# ═══════════════════════════════════════════
def get_country_from_number(phone):
    """يستخرج اسم الدولة من بادئة الرقم"""
    clean = re.sub(r'\D', '', str(phone))
    # البحث من الأطول للأقصر لتجنب التعارض
    for code in sorted(COUNTRY_MAP.keys(), key=len, reverse=True):
        if clean.startswith(code):
            return COUNTRY_MAP[code]
    return "🌍 غير معروف"

# ═══════════════════════════════════════════
#           سكواد
# ═══════════════════════════════════════════
squad_session   = requests.Session()
squad_logged_in = False

def squad_solve_captcha(text):
    m = re.search(r'(\d+)\s*\+\s*(\d+)', text)
    if m: return str(int(m.group(1)) + int(m.group(2)))
    m = re.search(r'(\d+)\s*-\s*(\d+)', text)
    if m: return str(int(m.group(1)) - int(m.group(2)))
    return "0"

def squad_login():
    global squad_logged_in, squad_session
    try:
        h = {"User-Agent": "Mozilla/5.0", "Referer": SQUAD_LOGIN}
        r = squad_session.get(SQUAD_LOGIN, headers=h, timeout=10)
        soup_login = BeautifulSoup(r.text, 'html.parser')
        all_text = soup_login.get_text(separator=' ')
        capt_match = re.search(r'(\d+\s*[\+\-]\s*\d+)', all_text)
        capt_val = squad_solve_captcha(capt_match.group(1)) if capt_match else "0"
        d = {"username": SQUAD_USER, "password": SQUAD_PASS, "capt": capt_val}
        resp = squad_session.post(SQUAD_SIGNIN, data=d, headers=h, timeout=10, allow_redirects=True)
        if "Dashboard" in resp.text or "logout" in resp.text.lower():
            squad_logged_in = True
            return True
        squad_logged_in = False
        return False
    except Exception as e:
        logger.error(f"squad_login: {e}")
        squad_logged_in = False
        return False

def squad_check_login():
    try:
        r = squad_session.get(SQUAD_BASE + "/agent/MySMSNumbers",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=10, allow_redirects=True)
        return "Dashboard" in r.text or "logout" in r.text.lower()
    except:
        return False

def squad_h(ref):
    return {"User-Agent": "Mozilla/5.0", "Referer": ref,
            "X-Requested-With": "XMLHttpRequest", "Connection": "close"}

def fetch_squad_numbers():
    """يجلب قائمة الأرقام مع الدولة المحسوبة من بادئة الرقم"""
    global squad_logged_in, squad_session
    for attempt in range(3):
        if not squad_logged_in:
            squad_session = requests.Session()
            squad_login()
        try:
            squad_session.get(SQUAD_BASE + "/agent/MySMSNumbers",
                              headers={"User-Agent": "Mozilla/5.0"})
            res = squad_session.get(SQUAD_NUMBERS,
                headers=squad_h(SQUAD_BASE + "/agent/MySMSNumbers"),
                params={"frange": "", "fclient": "", "iDisplayStart": 0,
                        "iDisplayLength": 5000, "sEcho": 1},
                timeout=20)
            if not res.text.strip():
                raise ValueError("empty response")
            data = res.json()
            numbers = []
            for row in data.get("aaData", []):
                if len(row) > 3:
                    num = re.sub(r'<[^>]+>', '', str(row[3])).strip()
                    if num:
                        # ✅ الدولة من بادئة الرقم وليس من اسم الـ Range
                        country = get_country_from_number(num)
                        numbers.append({"number": num, "country": country})
            return numbers
        except Exception as e:
            logger.warning(f"fetch_squad_numbers attempt {attempt+1}/3: {e}")
            squad_logged_in = False
            squad_session = requests.Session()
            if attempt < 2:
                time.sleep(2)
    logger.error("fetch_squad_numbers: all retries failed")
    return []

def fetch_squad_msgs(date_from=None, date_to=None, fnum=""):
    global squad_logged_in, squad_session
    for attempt in range(3):
        if not squad_logged_in:
            squad_session = requests.Session()
            squad_login()
        try:
            now = datetime.now()
            p = {
                "fdate1": date_from or now.strftime("%Y-%m-%d 00:00:00"),
                "fdate2": date_to   or now.strftime("%Y-%m-%d 23:59:59"),
                "frange": "", "fclient": "", "fnum": fnum, "fcli": "",
            }
            res = squad_session.post(SQUAD_CDR,
                headers={"User-Agent": "Mozilla/5.0",
                         "Referer": SQUAD_BASE + "/agent/SMSCDRReports"},
                data=p, timeout=20)
            if not res.text.strip():
                raise ValueError("empty response")
            soup_cdr = BeautifulSoup(res.text, 'html.parser')
            table = soup_cdr.find('table')
            if not table:
                return [], 0
            rows = []
            for tr in table.find_all('tr')[1:]:
                cells = [td.get_text(strip=True) for td in tr.find_all('td')]
                if cells and any(cells):
                    rows.append(cells)
            return rows, len(rows)
        except Exception as e:
            logger.warning(f"fetch_squad_msgs attempt {attempt+1}/3: {e}")
            squad_logged_in = False
            squad_session = requests.Session()
            if attempt < 2:
                time.sleep(2)
    logger.error("fetch_squad_msgs: all retries failed")
    return [], 0

# ═══════════════════════════════════════════
#           قاعدة البيانات
# ═══════════════════════════════════════════
import requests as _req_mod
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry as _Retry

def _make_session_with_retry():
    s = _req_mod.Session()
    retry = _Retry(total=5, backoff_factor=1,
                   status_forcelist=[429, 500, 502, 503, 504],
                   allowed_methods=["GET", "POST"])
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s

import telebot.apihelper as _tapi
_tapi.SESSION_TIME_TO_LIVE = 0
_tapi.RETRY_ON_ERROR = True

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
bot.timeout = 60

def get_db():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_db():
    with get_db() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, username TEXT,
            join_date TEXT, last_msg_id INTEGER, has_image INTEGER DEFAULT 0,
            total_codes INTEGER DEFAULT 0, balance REAL DEFAULT 0.0)''')
        c.execute('''CREATE TABLE IF NOT EXISTS apps (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)''')
        c.execute('''CREATE TABLE IF NOT EXISTS combos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service TEXT, country_code TEXT, numbers TEXT,
            UNIQUE(service,country_code))''')
        c.execute('''CREATE TABLE IF NOT EXISTS sessions (
            user_id INTEGER PRIMARY KEY, phone TEXT, service TEXT,
            chat_id INTEGER, message_id INTEGER, start_time INTEGER)''')
        c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS history (msg_hash TEXT PRIMARY KEY, created_at TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS pending_inputs (
            user_id INTEGER PRIMARY KEY, action TEXT, data TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS blocked_numbers (
            number TEXT PRIMARY KEY, blocked_at TEXT)''')
        try: c.execute("ALTER TABLE users ADD COLUMN total_codes INTEGER DEFAULT 0")
        except: pass
        try: c.execute("ALTER TABLE history ADD COLUMN created_at TEXT")
        except: pass
        try: c.execute("ALTER TABLE blocked_numbers ADD COLUMN blocked_at TEXT")
        except: pass
        try: c.execute("ALTER TABLE users ADD COLUMN balance REAL DEFAULT 0.0")
        except: pass
        if not c.execute("SELECT * FROM apps").fetchone():
            c.executemany("INSERT OR IGNORE INTO apps(name) VALUES(?)",
                [("WhatsApp",),("Telegram",),("TikTok",),("Instagram",),
                 ("Facebook",),("Google",),("Snapchat",),("Twitter",),
                 ("Discord",),("Binance",),("PayPal",),("Netflix",)])

def gs(key, default=""):
    with get_db() as c:
        r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else default

def ss(key, val):
    with get_db() as c:
        c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, val))

def get_img():
    v = gs("bot_image")
    return v if v else None

def set_pending(uid, action, data=""):
    with get_db() as c:
        c.execute("INSERT OR REPLACE INTO pending_inputs(user_id,action,data) VALUES(?,?,?)",
                  (uid, action, data))

def extract_code(text):
    m = re.search(r'\b(\d{4,8})\b', text)
    if m: return m.group(1)
    m = re.search(r'(\d[\d\s\-]{3,10}\d)', text)
    if m: return re.sub(r'[\s\-]', '', m.group(1))
    return None

def get_flag(phone):
    clean = re.sub(r'\D', '', str(phone))
    for k in sorted(COUNTRY_MAP.keys(), key=len, reverse=True):
        if clean.startswith(k):
            return COUNTRY_MAP[k].split()[0]
    return "🌍"

def send_chunks(cid, header, lines, max_len=4000):
    chunk = header
    for line in lines:
        entry = line + "\n"
        if len(chunk) + len(entry) > max_len:
            bot.send_message(cid, chunk)
            chunk = entry
        else:
            chunk += entry
    if chunk.strip():
        bot.send_message(cid, chunk)

def btn(text, cb, style=None):
    if style:
        return types.InlineKeyboardButton(text, callback_data=cb, style=style)
    return types.InlineKeyboardButton(text, callback_data=cb)

def back(cb="home"):
    return types.InlineKeyboardButton("🔙 رجوع", callback_data=cb)

CHANNEL_USERNAME = "@ZEROOTP1OTP"

def is_subscribed(uid):
    try:
        m = bot.get_chat_member(CHANNEL_USERNAME, uid)
        return m.status in ["member", "administrator", "creator"]
    except:
        return False

def check_sub(cid, uid):
    if uid in ADMIN_IDS:
        return True
    if not is_subscribed(uid):
        mk = types.InlineKeyboardMarkup()
        channel_url = "https://t.me/" + CHANNEL_USERNAME.lstrip("@")
        mk.add(types.InlineKeyboardButton("📢 اشترك في القناة", url=channel_url))
        mk.add(btn("✅ تحققت من الاشتراك", "check_sub"))
        try:
            bot.send_message(cid,
                "🔒 <b>يجب الاشتراك أولاً!</b>\n"
                "━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"📢 <b>{CHANNEL_USERNAME}</b>\n\n"
                "بعد الاشتراك اضغط ✅ <b>تحققت</b>",
                reply_markup=mk)
        except: pass
        return False
    return True

def _safe_send(fn, *args, retries=3, **kwargs):
    for attempt in range(retries):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            err = str(e)
            if "timed out" in err.lower() or "timeout" in err.lower():
                if attempt < retries - 1:
                    wait = (attempt + 1) * 3
                    logger.warning(f"⏳ Timeout محاولة {attempt+1}/{retries} — انتظر {wait}ث")
                    time.sleep(wait)
                    continue
            raise
    raise Exception("فشل بعد كل المحاولات")

def smart_edit(cid, uid, text, mk=None):
    bot_img = get_img()
    with get_db() as c:
        u = c.execute("SELECT last_msg_id FROM users WHERE user_id=?", (uid,)).fetchone()
    if u and u[0]:
        try: bot.delete_message(cid, u[0])
        except: pass
    try:
        if bot_img and len(text) <= 1024:
            sent = _safe_send(bot.send_photo, cid, bot_img, caption=text, reply_markup=mk)
            has_img = 1
        else:
            sent = _safe_send(bot.send_message, cid, text, reply_markup=mk)
            has_img = 0
        with get_db() as c:
            c.execute("UPDATE users SET last_msg_id=?,has_image=? WHERE user_id=?",
                      (sent.message_id, has_img, uid))
    except Exception as e:
        logger.error(f"smart_edit failed: {e}")

# ═══════════════════════════════════════════
#         مراقبة الرسائل تلقائياً
# ═══════════════════════════════════════════
def monitor_loop():
    squad_login()
    loop_count = 0
    while True:
        try:
            loop_count += 1
            if loop_count % 80 == 0:
                logger.info("🔄 إعادة تسجيل الدخول على سكواد...")
                squad_session.cookies.clear()
                squad_login()
            rows, _ = fetch_squad_msgs()
            with get_db() as c:
                sessions = c.execute("SELECT user_id,phone,chat_id,message_id,service FROM sessions").fetchall()
                sess_map = {re.sub(r'\D', '', r[1]): r for r in sessions}
                blocked  = {r[0] for r in c.execute("SELECT number FROM blocked_numbers").fetchall()}
                for row in rows:
                    if len(row) < 2: continue
                    # ✅ استخراج الحقول بشكل صحيح من جدول HTML سكواد
                    # الأعمدة المتوقعة: [date, src_number, dst_number, message, ...]
                    if len(row) >= 4:
                        phone = re.sub(r'\D', '', str(row[2]))  # رقم الوجهة
                        text  = str(row[3])
                        dt    = str(row[0])
                    else:
                        phone = re.sub(r'\D', '', str(row[1]))
                        text  = str(row[-1])
                        dt    = str(row[0])
                    if not phone or not text or phone in blocked: continue
                    h = f"{phone}_{hash(text)}_{dt}"
                    if c.execute("SELECT 1 FROM history WHERE msg_hash=?", (h,)).fetchone(): continue
                    c.execute("INSERT INTO history(msg_hash,created_at) VALUES(?,?)", (h, dt))
                    if phone not in sess_map: continue
                    uid, raw_phone, cid, mid, svc = sess_map[phone]
                    code = extract_code(text)
                    # ✅ الدولة من الرقم
                    country = get_country_from_number(raw_phone)
                    flag = country.split()[0] if country else "🌍"
                    if code:
                        code_block = (
                            f"🔐  <b>الكود:</b>\n"
                            f"┌─────────────────────\n"
                            f"│  <code>{code}</code>\n"
                            f"└─────────────────────\n"
                        )
                    else:
                        code_block = "⚠️  <b>لم يُعثر على كود رقمي</b>\n"
                    msg_text = (
                        f"╔═══════════════════════╗\n"
                        f"║   🎉  <b>وصل الكود!</b>   ║\n"
                        f"╚═══════════════════════╝\n\n"
                        f"{code_block}\n"
                        f"📱  <code>+{raw_phone}</code>\n"
                        f"🌍  {country}  |  ⚙️  <b>{svc}</b>\n\n"
                        f"━━━━━━━━━━━━━━━━━━━━━\n"
                        f"💬  <i>{text}</i>"
                    )
                    mk2 = types.InlineKeyboardMarkup()
                    if code: mk2.add(btn(f"📋 نسخ الكود: {code}", "none"))
                    mk2.add(btn("🏠 الرئيسية", "home"))
                    try:
                        if get_img():
                            bot.edit_message_caption(caption=msg_text, chat_id=cid,
                                                      message_id=mid, reply_markup=mk2)
                        else:
                            bot.edit_message_text(msg_text, cid, mid, reply_markup=mk2)
                    except:
                        bot.send_message(uid, msg_text, reply_markup=mk2)
                    try:
                        masked = raw_phone[:5] + "*" * (len(raw_phone) - 5)
                        mk_log = types.InlineKeyboardMarkup()
                        mk_log.add(types.InlineKeyboardButton("🤖 احصل على كودك الآن",
                                   url="https://t.me/ZERO_OTP1_BOT"))
                        bot.send_message(LOG_CHANNEL_ID,
                            f"━━━━━━━━━━━━━━━━━━━━━\n"
                            f"🔥  <b>كود OTP جديد!</b>\n"
                            f"━━━━━━━━━━━━━━━━━━━━━\n\n"
                            f"🔐  <b>الكود:</b>\n<code>{code}</code>\n\n"
                            f"⚙️  <b>{svc}</b>  |  {country}\n"
                            f"📱  <code>+{masked}</code>\n\n"
                            f"💬  <i>{text}</i>\n"
                            f"━━━━━━━━━━━━━━━━━━━━━\n"
                            f"#OTP #كود_جديد #{svc}",
                            reply_markup=mk_log)
                    except: pass
                    c.execute("UPDATE users SET total_codes=total_codes+1, balance=balance+0.001 WHERE user_id=?", (uid,))
                    c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
        except Exception as e:
            logger.error(f"monitor_loop: {e}")
            time.sleep(30)
        time.sleep(15)

# ═══════════════════════════════════════════
#           أوامر الأدمن السريعة
# ═══════════════════════════════════════════
@bot.message_handler(commands=['mynum'])
def cmd_mynum(msg):
    if msg.from_user.id not in ADMIN_IDS: return
    bot.reply_to(msg, "⏳ جاري جلب أرقامك من سكواد...")
    numbers = fetch_squad_numbers()
    if not numbers:
        bot.reply_to(msg, "⚠️ لا توجد أرقام.")
        return
    # ✅ numbers الآن قاموس {number, country}
    lines = [f"<code>{n['number']}</code>  —  {n['country']}" for n in numbers]
    send_chunks(msg.chat.id, f"📱 <b>أرقامك على سكواد ({len(numbers)}):</b>\n\n", lines)

@bot.message_handler(commands=['mymsgs'])
def cmd_mymsgs(msg):
    if msg.from_user.id not in ADMIN_IDS: return
    bot.reply_to(msg, "⏳ جاري جلب رسائل اليوم...")
    rows, total = fetch_squad_msgs()
    if not rows:
        bot.reply_to(msg, "📭 لا توجد رسائل اليوم.")
        return
    lines = []
    for i, row in enumerate(rows, 1):
        if len(row) < 2: continue
        to   = re.sub(r'<[^>]+>', '', str(row[2] if len(row) > 2 else row[1])).strip()
        txt  = re.sub(r'<[^>]+>', '', str(row[3] if len(row) > 3 else row[-1])).strip()
        country = get_country_from_number(to)
        flag = country.split()[0] if country else "🌍"
        code = extract_code(txt)
        line = f"📩 <b>#{i}</b> {flag} <code>{to}</code>\n💬 <i>{txt}</i>"
        if code: line += f"\n🔐 <b>{code}</b>"
        lines.append(line)
    send_chunks(msg.chat.id, f"📨 <b>رسائل اليوم ({total}):</b>\n\n", lines)

@bot.message_handler(commands=['stats'])
def cmd_stats(msg):
    if msg.from_user.id not in ADMIN_IDS: return
    with get_db() as c:
        u  = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        a  = c.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
        s  = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        h  = c.execute("SELECT COUNT(*) FROM history").fetchone()[0]
        bl = c.execute("SELECT COUNT(*) FROM blocked_numbers").fetchone()[0]
    bot.reply_to(msg,
        f"📊 <b>إحصائيات البوت</b>\n\n"
        f"👥 المستخدمون: <b>{u}</b>\n"
        f"📱 التطبيقات: <b>{a}</b>\n"
        f"⏳ جلسات نشطة: <b>{s}</b>\n"
        f"📨 رسائل معالجة: <b>{h}</b>\n"
        f"🚫 أرقام محظورة: <b>{bl}</b>\n"
        f"🕐 {datetime.now().strftime('%H:%M — %d/%m/%Y')}")

# ═══════════════════════════════════════════
#           /start
# ═══════════════════════════════════════════
@bot.message_handler(commands=['start'])
def start(msg):
    uid = msg.from_user.id
    logger.info(f"▶️ /start uid={uid}")
    with get_db() as c:
        c.execute("INSERT OR IGNORE INTO users(user_id,username,join_date) VALUES(?,?,?)",
                  (uid, msg.from_user.username, datetime.now().strftime('%Y-%m-%d')))
    mk = types.InlineKeyboardMarkup(row_width=2)
    mk.add(
        types.InlineKeyboardButton("🇸🇦 العربية", callback_data="pick_lang_ar", style="primary"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="pick_lang_en", style="success")
    )
    bot.send_message(msg.chat.id, "🌐 <b>اختر لغتك / Choose your language</b>", reply_markup=mk)

# ═══════════════════════════════════════════
#           نظام اللغة
# ═══════════════════════════════════════════
TRANSLATIONS = {
    "ar": {
        "welcome":        "✨ <b>أهلاً وسهلاً، {name}!</b>",
        "bot_desc":       "🌐 <b>ZERO OTP</b> — بوت الأرقام الافتراضية",
        "feat1":          "⚡️ تفعيل فوري لجميع التطبيقات",
        "feat2":          "🌍 أرقام من أكثر من 50 دولة",
        "feat3":          "🤖 استلام الأكواد بشكل تلقائي",
        "feat4":          "🔒 خدمة آمنة وموثوقة",
        "users":          "👥 المستخدمون",
        "active":         "🟢 نشطون",
        "my_codes":       "🎯 أكوادك",
        "balance":        "💰 رصيدك",
        "btn_buy":        "📱 شراء رقم",
        "btn_profile":    "👤 حسابي",
        "btn_stats":      "📊 إحصائيات",
        "btn_help":       "ℹ️ مساعدة",
        "btn_admin":      "🛠 لوحة الأدمن",
        "btn_lang":       "🌐 English",
        "btn_back":       "🔙 رجوع",
        "choose_app":     "📲 <b>اختر التطبيق المطلوب:</b>\n━━━━━━━━━━━━━━━━━━━━━",
        "choose_country": "🌍 <b>اختر الدولة</b>\n━━━━━━━━━━━━━━━━━━━━━\n⚙️ الخدمة: <b>{app}</b>",
        "no_numbers":     "🚫 لا توجد أرقام",
        "booked_title":   "║   📱  <b>تم حجز رقمك!</b>   ║",
        "booked_country": "الدولة",
        "booked_wait":    "⏳  <b>في انتظار وصول الكود...</b>\n<i>الكود سيصلك تلقائياً، لا تغلق البوت 🔄</i>",
        "code_arrived":   "║   🎉  <b>وصل الكود!</b>   ║",
        "no_code":        "⚠️  <b>لم يُعثر على كود رقمي</b>",
        "profile_title":  "👤 <b>ملفك الشخصي</b>",
        "id":             "🆔 المعرف",
        "join_date":      "📅 تاريخ الانضمام",
        "codes_recv":     "🎯 أكواد مستلمة",
        "cur_balance":    "💰 رصيدك الحالي",
        "per_code":       "📈 كل كود =",
        "withdraw_min":   "💵 حد السحب",
        "ready_withdraw": "✅ <b>رصيدك جاهز للسحب!</b>",
        "need_more":      "⏳ تحتاج <b>${amt}</b> إضافية للسحب",
        "help_title":     "📖 <b>دليل الاستخدام</b>",
        "help_body":      (
            "1️⃣  اضغط <b>📱 شراء رقم</b>\n"
            "2️⃣  اختر التطبيق المطلوب\n"
            "3️⃣  اختر الدولة المناسبة\n"
            "4️⃣  استخدم الرقم في التطبيق\n"
            "5️⃣  يصلك الكود <b>تلقائياً</b> 🎉\n\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            "⚠️ <b>تنبيهات مهمة:</b>\n\n"
            "▪️ إذا تأخر الكود اضغط 📩 <b>طلب يدوي</b>\n"
            "▪️ كل رقم صالح لاستخدام واحد فقط\n"
            "▪️ تواصل مع الدعم عند أي مشكلة\n"
            "━━━━━━━━━━━━━━━━━━━━━"
        ),
        "sub_btn":        "📢 اشترك في القناة",
        "sub_check":      "✅ تحققت من الاشتراك",
        "btn_withdraw":   "💸 طلب سحب الرصيد",
        "btn_cancel_sess": "❌ إلغاء الجلسة",
        "btn_cancel":     "❌ إلغاء",
        "btn_manual":     "📩 طلب الكود يدوياً",
        "btn_change_num": "🔄 تغيير الرقم",
        "btn_home":       "🏠 الرئيسية",
        "sess_cancelled": "✅ تم إلغاء الجلسة",
        "withdraw_title": "💸 <b>طلب سحب الرصيد</b>",
        "withdraw_low":   "❌ رصيدك ${bal} أقل من الحد الأدنى $5.00",
        "withdraw_info":  "أرسل معلومات الدفع الخاصة بك:",
        "local_bank":     "بنك محلي",
        "out_of_stock":   "🚫 نفذت الكمية",
        "no_code_yet":    "⏳ لم يصل الكود بعد.",
        "sess_expired":   "❌ الجلسة منتهية",
        "sess_active":    "🔄 <b>جلسة نشطة:</b>",
        "since":          "منذ",
        "minutes":        "دقيقة",
        "stats_title":    "📊 <b>إحصائيات البوت</b>",
        "stats_apps":     "📱 التطبيقات",
        "stats_sessions": "⏳ جلسات نشطة",
        "stats_msgs":     "📨 رسائل معالجة",
    },
    "en": {
        "welcome":        "✨ <b>Welcome, {name}!</b>",
        "bot_desc":       "🌐 <b>ZERO OTP</b> — Virtual Numbers Bot",
        "feat1":          "⚡️ Instant activation for all apps",
        "feat2":          "🌍 Numbers from 50+ countries",
        "feat3":          "🤖 Automatic code reception",
        "feat4":          "🔒 Safe and reliable service",
        "users":          "👥 Users",
        "active":         "🟢 Active",
        "my_codes":       "🎯 Your Codes",
        "balance":        "💰 Balance",
        "btn_buy":        "📱 Buy Number",
        "btn_profile":    "👤 My Account",
        "btn_stats":      "📊 Statistics",
        "btn_help":       "ℹ️ Help",
        "btn_admin":      "🛠 Admin Panel",
        "btn_lang":       "🌐 عربي",
        "btn_back":       "🔙 Back",
        "choose_app":     "📲 <b>Choose the app:</b>\n━━━━━━━━━━━━━━━━━━━━━",
        "choose_country": "🌍 <b>Choose Country</b>\n━━━━━━━━━━━━━━━━━━━━━\n⚙️ App: <b>{app}</b>",
        "no_numbers":     "🚫 No numbers available",
        "booked_title":   "║   📱  <b>Number Booked!</b>   ║",
        "booked_country": "Country",
        "booked_wait":    "⏳  <b>Waiting for your code...</b>\n<i>Code will arrive automatically 🔄</i>",
        "code_arrived":   "║   🎉  <b>Code Arrived!</b>   ║",
        "no_code":        "⚠️  <b>No numeric code found</b>",
        "profile_title":  "👤 <b>Your Profile</b>",
        "id":             "🆔 ID",
        "join_date":      "📅 Join Date",
        "codes_recv":     "🎯 Codes Received",
        "cur_balance":    "💰 Current Balance",
        "per_code":       "📈 Per code =",
        "withdraw_min":   "💵 Min. withdrawal",
        "ready_withdraw": "✅ <b>Balance ready to withdraw!</b>",
        "need_more":      "⏳ Need <b>${amt}</b> more to withdraw",
        "help_title":     "📖 <b>How to Use</b>",
        "help_body":      (
            "1️⃣  Tap <b>📱 Buy Number</b>\n"
            "2️⃣  Choose the app\n"
            "3️⃣  Choose the country\n"
            "4️⃣  Use the number in the app\n"
            "5️⃣  Code arrives <b>automatically</b> 🎉\n\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            "⚠️ <b>Important notes:</b>\n\n"
            "▪️ If code is late, tap 📩 <b>Manual Request</b>\n"
            "▪️ Each number is valid for one use only\n"
            "▪️ Contact support for any issues\n"
            "━━━━━━━━━━━━━━━━━━━━━"
        ),
        "sub_btn":        "📢 Join Channel",
        "sub_check":      "✅ I've Joined",
        "btn_withdraw":   "💸 Request Withdrawal",
        "btn_cancel_sess": "❌ Cancel Session",
        "btn_cancel":     "❌ Cancel",
        "btn_manual":     "📩 Request Code Manually",
        "btn_change_num": "🔄 Change Number",
        "btn_home":       "🏠 Home",
        "sess_cancelled": "✅ Session cancelled",
        "withdraw_title": "💸 <b>Withdrawal Request</b>",
        "withdraw_low":   "❌ Your balance ${bal} is below the minimum $5.00",
        "withdraw_info":  "Send your payment details:",
        "local_bank":     "Local Bank",
        "out_of_stock":   "🚫 Out of stock",
        "no_code_yet":    "⏳ Code hasn't arrived yet.",
        "sess_expired":   "❌ Session expired",
        "sess_active":    "🔄 <b>Active session:</b>",
        "since":          "since",
        "minutes":        "min",
        "stats_title":    "📊 <b>Bot Statistics</b>",
        "stats_apps":     "📱 Apps",
        "stats_sessions": "⏳ Active Sessions",
        "stats_msgs":     "📨 Processed Messages",
    }
}

def get_lang(uid):
    return gs(f"lang_{uid}") or "ar"

def T(uid, key, **kwargs):
    lang = get_lang(uid)
    text = TRANSLATIONS.get(lang, TRANSLATIONS["ar"]).get(key, key)
    return text.format(**kwargs) if kwargs else text

def get_main_reply_keyboard(uid):
    lang = get_lang(uid)
    if lang == "en":
        b1, b2 = "📱 Get Number",   "🌍 Available Country"
        b3, b4 = "📊 Status",       "💰 Balance"
        b5, b6 = "💸 Withdraw",     "📡 Live Traffic"
        b_admin = "🛠 Admin Panel"
    else:
        b1, b2 = "📱 شراء رقم",    "🌍 الدول المتاحة"
        b3, b4 = "📊 الحالة",       "💰 الرصيد"
        b5, b6 = "💸 سحب",          "📡 البث المباشر"
        b_admin = "🛠 لوحة الأدمن"
    mk = types.InlineKeyboardMarkup(row_width=2)
    mk.row(
        types.InlineKeyboardButton(b1, callback_data="get_number",          style="primary"),
        types.InlineKeyboardButton(b2, callback_data="available_countries", style="success"),
    )
    mk.row(
        types.InlineKeyboardButton(b3, callback_data="user_stats",          style="success"),
        types.InlineKeyboardButton(b4, callback_data="profile",             style="primary"),
    )
    mk.row(
        types.InlineKeyboardButton(b5, callback_data="withdraw_request",    style="danger"),
        types.InlineKeyboardButton(b6, callback_data="live_traffic",        style="success"),
    )
    if uid in ADMIN_IDS:
        mk.add(types.InlineKeyboardButton(b_admin, callback_data="admin_panel", style="danger"))
    return mk

def show_home(cid, uid):
    try: name = bot.get_chat(uid).first_name or ""
    except: name = ""
    with get_db() as c:
        u_row = c.execute("SELECT total_codes, balance FROM users WHERE user_id=?", (uid,)).fetchone()
        total_users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active_sess = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    my_codes   = u_row[0] if u_row else 0
    my_balance = round(u_row[1], 3) if u_row else 0.0
    text = (
        f"✨ <b>Welcome It's ZeRo!</b> 🤖\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🟢 <b>Main Menu</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{T(uid,'feat1')}\n{T(uid,'feat2')}\n{T(uid,'feat3')}\n{T(uid,'feat4')}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"{T(uid,'users')}: <b>{total_users}</b>  •  {T(uid,'active')}: <b>{active_sess}</b>\n"
        f"{T(uid,'my_codes')}: <b>{my_codes}</b>  •  {T(uid,'balance')}: <b>${my_balance}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"⬇️ Please select an option below:"
    )
    mk = get_main_reply_keyboard(uid)
    smart_edit(cid, uid, text, mk)

def show_admin(cid, uid):
    with get_db() as c:
        u = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        s = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        h = c.execute("SELECT COUNT(*) FROM history").fetchone()[0]
    text = (
        f"🛡️ <b>لوحة تحكم الأدمن</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 المستخدمون:     <b>{u}</b>\n"
        f"⏳ جلسات نشطة:   <b>{s}</b>\n"
        f"📨 رسائل معالجة:  <b>{h}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🕐 <i>{datetime.now().strftime('%H:%M  —  %d/%m/%Y')}</i>"
    )
    mk = types.InlineKeyboardMarkup(row_width=2)
    mk.add(btn("➕ إضافة تطبيق",    "add_app"),         btn("🗑 حذف تطبيق",        "adm_apps"))
    mk.add(btn("📦 رفع أرقام",      "adm_combos"),      btn("🗑 حذف الأرقام",       "del_all_combos"))
    mk.add(btn("📲 أرقام سكواد",    "adm_squad_numbers"),btn("📨 رسائل سكواد",      "adm_squad_msgs"))
    mk.add(btn("🖼️ تعيين صورة",    "adm_setimg"),      btn("❌ حذف صورة",          "adm_delimg"))
    mk.add(btn("📣 إرسال جماعي",   "adm_broadcast"),   btn("📊 إحصائيات",          "adm_stats"))
    mk.add(btn("🚫 حظر مستخدم",    "adm_ban"),          btn("✅ رفع الحظر",         "adm_unban"))
    mk.add(btn("🔢 حظر رقم",        "adm_block_num"),   btn("📋 الأرقام المحظورة",  "adm_blocked_list"))
    mk.add(btn("🧪 تجربة إرسال كود","adm_test_code"))
    mk.add(btn("👥 قائمة المستخدمين","adm_users"),      btn("🗑 مسح السجل",         "adm_clear_history"))
    mk.add(btn("💰 إدارة الأرصدة",  "adm_balances"))
    mk.add(btn("🔑 تغيير معلومات سكواد","adm_squad_creds"),
           btn("🔍 فحص تسجيل سكواد","adm_squad_check"))
    mk.add(btn("🌐 تغيير لغة البوت","adm_lang"))
    mk.add(back())
    smart_edit(cid, uid, text, mk)

# ═══════════════════════════════════════════
#           معالج الأزرار
# ═══════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: True)
def cb(call):
    uid  = call.from_user.id
    cid  = call.message.chat.id
    data = call.data
    logger.info(f"📲 cb uid={uid} data={data}")
    try: _safe_send(bot.answer_callback_query, call.id)
    except: pass
    try:
        _handle(call, uid, cid, data)
    except Exception as e:
        if "timed out" in str(e).lower() or "timeout" in str(e).lower():
            logger.warning(f"⏳ Timeout في callback data={data} — يعيد المحاولة")
            time.sleep(3)
            try: _handle(call, uid, cid, data)
            except Exception as e2:
                logger.error(f"callback retry failed: {e2}")
        else:
            logger.error(f"callback error: {e}", exc_info=True)

def _handle(call, uid, cid, data):
    global squad_logged_in
    if gs(f"ban_{uid}") == "1" and data != "home":
        bot.answer_callback_query(call.id, "🚫 أنت محظور.", show_alert=True)
        return

    if data == "check_sub":
        if is_subscribed(uid):
            bot.answer_callback_query(call.id, "✅ شكراً! أنت مشترك الآن", show_alert=False)
            show_home(cid, uid)
        else:
            bot.answer_callback_query(call.id, "❌ لم تشترك بعد! اشترك أولاً ثم اضغط التحقق", show_alert=True)
        return

    if data == "home":
        if not check_sub(cid, uid): return
        show_home(cid, uid)

    elif data == "available_countries":
        with get_db() as c:
            rows = c.execute("SELECT DISTINCT country_code FROM combos").fetchall()
        if not rows:
            bot.send_message(cid, "🚫 لا توجد دول متاحة حالياً")
            return
        lines = []
        for (code,) in rows:
            label = COUNTRY_MAP.get(code, f"🌍 {code}")
            with get_db() as c2:
                cnt = c2.execute("SELECT numbers FROM combos WHERE country_code=?", (code,)).fetchall()
            total = sum(len(json.loads(r[0])) for r in cnt)
            lines.append(f"{label}: <b>{total}</b> رقم")
        text = "🌍 <b>الدول المتاحة</b>\n━━━━━━━━━━━━━━━━━━━━━\n" + "\n".join(lines)
        bot.send_message(cid, text)

    elif data == "live_traffic":
        rows, total = fetch_squad_msgs()
        if not rows:
            bot.send_message(cid, "📭 لا توجد رسائل مؤخراً")
            return
        lines = []
        for row in rows[-10:]:
            if len(row) < 2: continue
            to  = re.sub(r'<[^>]+>', '', str(row[2] if len(row) > 2 else row[1])).strip()
            txt = re.sub(r'<[^>]+>', '', str(row[3] if len(row) > 3 else row[-1])).strip()[:60]
            country = get_country_from_number(to)
            flag = country.split()[0] if country else "🌍"
            code = extract_code(txt)
            line = f"{flag} <code>+{to}</code>"
            if code: line += f"  🔐 <b>{code}</b>"
            lines.append(line)
        text = f"📡 <b>البث المباشر (آخر {len(lines)} رسالة)</b>\n━━━━━━━━━━━━━━━━━━━━━\n" + "\n".join(lines)
        bot.send_message(cid, text)

    elif data == "help":
        text = (
            f"{T(uid,'help_title')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"{T(uid,'help_body')}"
        )
        mk = types.InlineKeyboardMarkup()
        mk.add(back())
        smart_edit(cid, uid, text, mk)

    elif data == "user_stats":
        with get_db() as c:
            u = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            a = c.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
            s = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            h = c.execute("SELECT COUNT(*) FROM history").fetchone()[0]
        text = (
            f"{T(uid,'stats_title')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"{T(uid,'users')}:     <b>{u}</b>\n"
            f"{T(uid,'stats_apps')}:      <b>{a}</b>\n"
            f"{T(uid,'stats_sessions')}:   <b>{s}</b>\n"
            f"{T(uid,'stats_msgs')}:  <b>{h}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🕐 <i>{datetime.now().strftime('%H:%M  —  %d/%m/%Y')}</i>"
        )
        mk = types.InlineKeyboardMarkup()
        mk.add(back())
        smart_edit(cid, uid, text, mk)

    elif data == "profile":
        with get_db() as c:
            u    = c.execute("SELECT join_date,total_codes,balance FROM users WHERE user_id=?", (uid,)).fetchone()
            sess = c.execute("SELECT phone,service,start_time FROM sessions WHERE user_id=?", (uid,)).fetchone()
        join       = u[0] if u else "—"
        my_codes   = u[1] if u else 0
        my_balance = round(u[2], 3) if u else 0.0
        sl = ""
        if sess:
            elapsed = int(time.time()) - sess[2]
            sl = f"\n\n{T(uid,'sess_active')}\n⚙️ {sess[1]} — <code>+{sess[0]}</code>\n⏱ {T(uid,'since')} {elapsed//60} {T(uid,'minutes')}"
        can_withdraw = my_balance >= 5.0
        text = (
            f"{T(uid,'profile_title')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"{T(uid,'id')}:          <code>{uid}</code>\n"
            f"{T(uid,'join_date')}:  <b>{join}</b>\n"
            f"{T(uid,'codes_recv')}:   <b>{my_codes}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"{T(uid,'cur_balance')}:   <b>${my_balance}</b>\n"
            f"{T(uid,'per_code')}        <b>$0.001</b>\n"
            f"{T(uid,'withdraw_min')}:       <b>$5.00</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            + (T(uid, 'ready_withdraw') if can_withdraw else T(uid, 'need_more', amt=round(5.0 - my_balance, 3)))
            + f"{sl}"
        )
        mk = types.InlineKeyboardMarkup()
        if can_withdraw:
            mk.add(btn(T(uid, "btn_withdraw"), "withdraw_request"))
        if sess:
            mk.add(btn(T(uid, "btn_cancel_sess"), "cancel_session"))
        mk.add(back())
        smart_edit(cid, uid, text, mk)

    elif data == "cancel_session":
        with get_db() as c:
            c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
        bot.answer_callback_query(call.id, T(uid, "sess_cancelled"))
        show_home(cid, uid)

    elif data == "withdraw_request":
        with get_db() as c:
            u = c.execute("SELECT balance FROM users WHERE user_id=?", (uid,)).fetchone()
        balance = round(u[0], 3) if u else 0
        if balance < 5.0:
            try: bot.answer_callback_query(call.id, T(uid, "withdraw_low", bal=balance), show_alert=True)
            except: pass
            smart_edit(cid, uid,
                f"💸 <b>{'Withdrawal' if get_lang(uid)=='en' else 'السحب'}</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"❌ {T(uid,'withdraw_low', bal=balance)}\n\n"
                f"💰 {'Current Balance' if get_lang(uid)=='en' else 'رصيدك الحالي'}: <b>${balance}</b>\n"
                f"📌 {'Minimum' if get_lang(uid)=='en' else 'الحد الأدنى'}: <b>$5.00</b>",
                types.InlineKeyboardMarkup().add(btn("🔙 Back" if get_lang(uid) == 'en' else "🔙 رجوع", "home")))
            return
        mk = types.InlineKeyboardMarkup()
        mk.add(btn(T(uid, "btn_cancel"), "cancel_input"))
        smart_edit(cid, uid,
            f"{T(uid,'withdraw_title')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"{T(uid,'cur_balance')}: <b>${balance}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"{T(uid,'withdraw_info')}\n\n"
            f"▪️ USDT TRC20\n▪️ PayPal\n▪️ {T(uid,'local_bank')}",
            mk)
        set_pending(uid, "withdraw_info")

    elif data == "get_number":
        if not check_sub(cid, uid): return
        with get_db() as c:
            apps = c.execute("SELECT id,name FROM apps").fetchall()
        mk = types.InlineKeyboardMarkup(row_width=3)
        for a in apps:
            mk.add(btn(a[1], f"app_{a[1]}"))
        mk.add(back())
        smart_edit(cid, uid, T(uid, "choose_app"), mk)

    elif data.startswith("app_"):
        app_name = data[4:]
        with get_db() as c:
            rows = c.execute("SELECT country_code,numbers FROM combos WHERE LOWER(service)=LOWER(?)", (app_name,)).fetchall()
        if not rows:
            try: bot.answer_callback_query(call.id, T(uid, "no_numbers"), show_alert=True)
            except: pass
            smart_edit(cid, uid,
                f"⚠️ <b>{'No numbers available for' if get_lang(uid)=='en' else 'لا توجد أرقام لـ'} {app_name}</b>\n\n"
                f"{'Please contact admin to add numbers.' if get_lang(uid)=='en' else 'تواصل مع الأدمن لإضافة أرقام.'}",
                types.InlineKeyboardMarkup().add(back("get_number")))
            return
        mk = types.InlineKeyboardMarkup(row_width=3)
        has_any = False
        for code, nj in rows:
            count = len(json.loads(nj))
            if count > 0:
                mk.add(btn(f"{COUNTRY_MAP.get(code, code)} ({count})", f"buy_{app_name}_{code}"))
                has_any = True
        if not has_any:
            try: bot.answer_callback_query(call.id, T(uid, "no_numbers"), show_alert=True)
            except: pass
            smart_edit(cid, uid,
                f"⚠️ <b>{'All numbers are out of stock' if get_lang(uid)=='en' else 'نفذت جميع الأرقام'}</b>",
                types.InlineKeyboardMarkup().add(back("get_number")))
            return
        mk.add(back("get_number"))
        smart_edit(cid, uid, T(uid, "choose_country", app=app_name), mk)

    elif data.startswith("buy_"):
        parts = data.split("_", 2)
        app_name = parts[1]
        code = parts[2]
        with get_db() as c:
            row = c.execute("SELECT numbers FROM combos WHERE LOWER(service)=LOWER(?) AND country_code=?",
                            (app_name, code)).fetchone()
            if not row:
                bot.answer_callback_query(call.id, T(uid, "out_of_stock"), show_alert=True)
                return
            numbers = json.loads(row[0])
            if not numbers:
                bot.answer_callback_query(call.id, T(uid, "out_of_stock"), show_alert=True)
                return
            phone = random.choice(numbers)
            # ✅ الدولة من الرقم
            country_full = get_country_from_number(phone)
            flag = country_full.split()[0] if country_full else "🌍"
            text = (
                f"╔═══════════════════════╗\n"
                f"║  {T(uid,'booked_title')}  ║\n"
                f"╚═══════════════════════╝\n\n"
                f"<b>{'Number' if get_lang(uid)=='en' else 'الرقم'}</b>\n"
                f"┌─────────────────────\n"
                f"│  <code>+{phone}</code>\n"
                f"└─────────────────────\n\n"
                f"🌍  {country_full}\n"
                f"⚙️  <b>{app_name}</b>\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"{T(uid,'booked_wait')}"
            )
            mk = types.InlineKeyboardMarkup()
            mk.add(btn(T(uid, "btn_manual"), "check_code"))
            mk.add(btn(T(uid, "btn_change_num"), data))
            mk.add(back("get_number"))
            smart_edit(cid, uid, text, mk)
            usr = c.execute("SELECT last_msg_id FROM users WHERE user_id=?", (uid,)).fetchone()
            remaining = [n for n in numbers if n != phone]
            c.execute("UPDATE combos SET numbers=? WHERE LOWER(service)=LOWER(?) AND country_code=?",
                      (json.dumps(remaining), app_name, code))
            c.execute("INSERT OR REPLACE INTO sessions(user_id,phone,service,chat_id,message_id,start_time) VALUES(?,?,?,?,?,?)",
                      (uid, phone, app_name, cid, usr[0] if usr else None, int(time.time())))

    elif data == "check_code":
        with get_db() as c:
            sess = c.execute("SELECT phone,service,chat_id,message_id FROM sessions WHERE user_id=?", (uid,)).fetchone()
        if not sess:
            bot.answer_callback_query(call.id, T(uid, "sess_expired"), show_alert=True)
            return
        phone, service, chat_id, msg_id = sess
        clean = re.sub(r'\D', '', phone)
        rows, _ = fetch_squad_msgs(fnum=clean)
        found = False
        for row in rows:
            if len(row) < 2: continue
            txt = re.sub(r'<[^>]+>', '', str(row[3] if len(row) > 3 else row[-1])).strip()
            code = extract_code(txt)
            # ✅ الدولة من الرقم
            country_full = get_country_from_number(clean)
            flag = country_full.split()[0] if country_full else "🌍"
            if code:
                code_block = (
                    f"🔐  <b>{'Code' if get_lang(uid)=='en' else 'الكود'}:</b>\n"
                    f"┌─────────────────────\n"
                    f"│  <code>{code}</code>\n"
                    f"└─────────────────────\n"
                )
            else:
                code_block = f"{T(uid,'no_code')}\n"
            final = (
                f"╔═══════════════════════╗\n"
                f"║  {T(uid,'code_arrived')}  ║\n"
                f"╚═══════════════════════╝\n\n"
                f"{code_block}\n"
                f"📱  <code>+{phone}</code>\n"
                f"🌍  {country_full}  |  ⚙️  <b>{service}</b>\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"💬  <i>{txt}</i>"
            )
            mk2 = types.InlineKeyboardMarkup()
            if code: mk2.add(btn(f"📋 {'Copy' if get_lang(uid)=='en' else 'نسخ'}: {code}", "none"))
            mk2.add(btn(T(uid, "btn_home"), "home"))
            try:
                if get_img():
                    bot.edit_message_caption(caption=final, chat_id=chat_id, message_id=msg_id, reply_markup=mk2)
                else:
                    bot.edit_message_text(final, chat_id, msg_id, reply_markup=mk2)
            except:
                bot.send_message(uid, final, reply_markup=mk2)
            try:
                masked2 = phone[:5] + "*" * (len(phone) - 5)
                mk_log2 = types.InlineKeyboardMarkup()
                mk_log2.add(types.InlineKeyboardButton("🤖 احصل على كودك الآن",
                            url="https://t.me/ZERO_OTP1_BOT"))
                bot.send_message(LOG_CHANNEL_ID,
                    f"━━━━━━━━━━━━━━━━━━━━━\n"
                    f"🔥  <b>كود OTP جديد!</b>\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"🔐  <b>الكود:</b>\n<code>{code}</code>\n\n"
                    f"⚙️  <b>{service}</b>  |  {country_full}\n"
                    f"📱  <code>+{masked2}</code>\n\n"
                    f"💬  <i>{txt}</i>\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n"
                    f"#OTP #كود_جديد #{service}",
                    reply_markup=mk_log2)
            except: pass
            with get_db() as c:
                c.execute("UPDATE users SET total_codes=total_codes+1, balance=balance+0.001 WHERE user_id=?", (uid,))
                c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
            found = True
            break
        if not found:
            try:
                bot.answer_callback_query(call.id, T(uid, "no_code_yet"), show_alert=True)
            except:
                bot.send_message(cid, T(uid, "no_code_yet"))

    # ══ أدمن ══
    elif data == "admin_panel":
        if uid not in ADMIN_IDS:
            bot.answer_callback_query(call.id, "🚫 ليس لديك صلاحية", show_alert=True)
            return
        show_admin(cid, uid)

    elif data == "adm_test_code" and uid in ADMIN_IDS:
        fake_services = ["WhatsApp", "Telegram", "Google", "Instagram", "TikTok"]
        fake_codes    = ["123456", "234567", "345678", "456789", "567890", "678901"]
        fake_phones   = ["201552340002", "966512345678", "971501234567", "962791234567", "963912345678"]
        svc   = random.choice(fake_services)
        code  = random.choice(fake_codes)
        phone = random.choice(fake_phones)
        # ✅ الدولة من الرقم
        country_full = get_country_from_number(phone)
        masked3 = phone[:5] + "*" * (len(phone) - 5)
        mk_test = types.InlineKeyboardMarkup()
        mk_test.add(types.InlineKeyboardButton("🤖 احصل على كودك", url="https://t.me/ZERO_OTP1_BOT"))
        msg_text = (
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔥  <b>كود OTP جديد!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🔐  <b>الكود:</b>\n<code>{code}</code>\n\n"
            f"⚙️  <b>{svc}</b>  |  {country_full}\n"
            f"📱  <code>+{masked3}</code>\n\n"
            f"💬  <i>Your {svc} code is {code}</i>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"#OTP #كود_جديد #{svc}  ⚠️ <i>تجريبي</i>"
        )
        channel_ok = False
        chan_err = ""
        if LOG_CHANNEL_ID and LOG_CHANNEL_ID != -11:
            try:
                bot.send_message(LOG_CHANNEL_ID, msg_text, reply_markup=mk_test)
                channel_ok = True
            except Exception as e:
                chan_err = str(e)
        else:
            chan_err = "LOG_CHANNEL_ID غير مضبوط"
        result_text = (
            f"🧪 <b>نتيجة إرسال الكود التجريبي</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔐 الكود: <code>{code}</code>\n"
            f"⚙️ الخدمة: <b>{svc}</b>\n"
            f"📱 الرقم: <code>+{masked3}</code>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            + (f"✅ تم الإرسال للقناة بنجاح" if channel_ok else f"⚠️ القناة: {chan_err}")
        )
        smart_edit(cid, uid, result_text,
                   types.InlineKeyboardMarkup().add(back("admin_panel")))

    elif data == "adm_squad_numbers" and uid in ADMIN_IDS:
        numbers = fetch_squad_numbers()
        if not numbers:
            smart_edit(cid, uid, "⚠️ <b>لا توجد أرقام في سكواد</b>\n\nتأكد من اتصال سكواد.",
                       types.InlineKeyboardMarkup().add(back("admin_panel")))
            return
        # ✅ numbers قاموس {number, country} — تجميع حسب بادئة الدولة
        by_country = {}
        for item in numbers:
            num = item["number"]
            clean = re.sub(r'\D', '', num)
            matched = "other"
            for code in sorted(COUNTRY_MAP.keys(), key=len, reverse=True):
                if clean.startswith(code):
                    matched = code
                    break
            by_country.setdefault(matched, []).append(num)
        ss(f"squad_countries_{uid}", json.dumps(by_country))
        mk = types.InlineKeyboardMarkup(row_width=2)
        for code, nums in sorted(by_country.items(), key=lambda x: -len(x[1])):
            label = COUNTRY_MAP.get(code, f"🌍 {code}")
            mk.add(btn(f"{label}  ({len(nums)})", f"rxc_{uid}_{code}"))
        mk.add(back("admin_panel"))
        smart_edit(cid, uid,
            f"📱 <b>أرقام سكواد</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔢 إجمالي الأرقام: <b>{len(numbers)}</b>\n"
            f"🌍 عدد الدول: <b>{len(by_country)}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"<i>اختر دولة لإضافة أرقامها:</i>", mk)

    elif data.startswith("rxc_") and uid in ADMIN_IDS:
        parts = data.split("_", 2)
        code = parts[2]
        raw = gs(f"squad_countries_{uid}")
        if not raw:
            bot.answer_callback_query(call.id, "❌ انتهت الجلسة، أعد فتح أرقام سكواد", show_alert=True)
            return
        by_country = json.loads(raw)
        nums = by_country.get(code, [])
        label = COUNTRY_MAP.get(code, f"🌍 {code}")
        flag = label.split()[0]
        preview = "\n".join([f"<code>+{n}</code>" for n in nums[:8]])
        if len(nums) > 8:
            preview += f"\n<i>... و {len(nums)-8} رقم آخر</i>"
        mk = types.InlineKeyboardMarkup(row_width=1)
        mk.add(btn(f"➕ إضافة أرقام هذه الدولة", f"rxadd_{uid}_{code}"))
        mk.add(btn("🔙 رجوع للدول", "adm_squad_numbers"))
        smart_edit(cid, uid,
            f"{flag} <b>{label}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"📦 متاح في سكواد: <b>{len(nums)}</b> رقم\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"{preview}", mk)

    elif data.startswith("rxadd_") and uid in ADMIN_IDS:
        parts = data.split("_", 2)
        code = parts[2]
        raw = gs(f"squad_countries_{uid}")
        if not raw:
            bot.answer_callback_query(call.id, "❌ انتهت الجلسة", show_alert=True)
            return
        label = COUNTRY_MAP.get(code, f"🌍 {code}")
        by_country = json.loads(raw)
        total = len(by_country.get(code, []))
        with get_db() as c:
            apps = c.execute("SELECT id,name FROM apps").fetchall()
        mk = types.InlineKeyboardMarkup(row_width=2)
        for a in apps:
            mk.add(btn(f"📱 {a[1]}", f"rxapp_{uid}_{code}_{a[1]}"))
        mk.add(btn("🔙 رجوع", f"rxc_{uid}_{code}"))
        smart_edit(cid, uid,
            f"📱 <b>اختر التطبيق</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🌍 الدولة: <b>{label}</b>\n"
            f"📦 متاح:  <b>{total}</b> رقم\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"<i>اختر التطبيق لإضافة الأرقام إليه:</i>", mk)

    elif data.startswith("rxapp_") and uid in ADMIN_IDS:
        parts = data.split("_", 3)
        code = parts[2]
        app_name = parts[3]
        raw = gs(f"squad_countries_{uid}")
        if not raw:
            bot.answer_callback_query(call.id, "❌ انتهت الجلسة", show_alert=True)
            return
        by_country = json.loads(raw)
        total = len(by_country.get(code, []))
        label = COUNTRY_MAP.get(code, f"🌍 {code}")
        flag = label.split()[0]
        with get_db() as c:
            ex = c.execute("SELECT numbers FROM combos WHERE service=? AND country_code=?",
                           (app_name.upper(), code)).fetchone()
        existing_count = len(json.loads(ex[0])) if ex else 0
        ss(f"rxctx_{uid}", json.dumps({"code": code, "app": app_name}))
        set_pending(uid, "squad_count_input", f"{code}|{app_name}|{existing_count}")
        mk = types.InlineKeyboardMarkup()
        mk.add(btn("❌ إلغاء", "cancel_input"))
        old_info = (f"\n⚠️ يوجد <b>{existing_count}</b> رقم قديم لهذه الدولة في {app_name}\n"
                    f"عند الإضافة ستُسأل عن الدمج أو الاستبدال.") if existing_count > 0 else ""
        smart_edit(cid, uid,
            f"🔢 <b>كم رقماً تريد إضافتها؟</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"📱 التطبيق: <b>{app_name}</b>\n"
            f"🌍 الدولة:  {flag} <b>{label}</b>\n"
            f"📦 متاح:   <b>{total}</b> رقم\n"
            f"{old_info}\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"<i>أرسل العدد المطلوب (أو أرسل</i> <code>all</code> <i>للكل):</i>", mk)

    elif data.startswith("rxmerge_") and uid in ADMIN_IDS:
        parts = data.split("_", 5)
        merge_mode = parts[1]
        code       = parts[3]
        app_name   = parts[4]
        count      = int(parts[5])
        raw = gs(f"squad_countries_{uid}")
        if not raw:
            bot.answer_callback_query(call.id, "❌ انتهت الجلسة", show_alert=True)
            return
        by_country = json.loads(raw)
        nums = by_country.get(code, [])[:count]
        label = COUNTRY_MAP.get(code, f"🌍 {code}")
        flag = label.split()[0]
        with get_db() as c:
            ex = c.execute("SELECT numbers FROM combos WHERE service=? AND country_code=?",
                           (app_name.upper(), code)).fetchone()
            existing = json.loads(ex[0]) if ex else []
            if merge_mode == "merge":
                final_nums = list(set(existing + nums))
                mode_text = "دمج مع القديمة"
            else:
                final_nums = nums
                mode_text = "استبدال القديمة"
            c.execute("INSERT OR REPLACE INTO combos(service,country_code,numbers) VALUES(?,?,?)",
                      (app_name.upper(), code, json.dumps(final_nums)))
        mk = types.InlineKeyboardMarkup(row_width=1)
        mk.add(btn("🔙 رجوع للدول", "adm_squad_numbers"))
        mk.add(back("admin_panel"))
        smart_edit(cid, uid,
            f"✅ <b>تمت الإضافة بنجاح!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"📱 التطبيق:  <b>{app_name}</b>\n"
            f"🌍 الدولة:   {flag} <b>{label}</b>\n"
            f"⚙️ الوضع:    <b>{mode_text}</b>\n"
            f"📦 المجموع:  <b>{len(final_nums)}</b> رقم\n"
            f"━━━━━━━━━━━━━━━━━━━━━", mk)

    elif data == "adm_squad_msgs" and uid in ADMIN_IDS:
        rows, total = fetch_squad_msgs()
        if not rows:
            smart_edit(cid, uid, "📭 <b>لا توجد رسائل اليوم</b>",
                       types.InlineKeyboardMarkup().add(back("admin_panel")))
            return
        lines = []
        for i, row in enumerate(rows, 1):
            if len(row) < 2: continue
            dt   = str(row[0])
            to   = re.sub(r'<[^>]+>', '', str(row[2] if len(row) > 2 else row[1])).strip()
            txt  = re.sub(r'<[^>]+>', '', str(row[3] if len(row) > 3 else row[-1])).strip()
            country = get_country_from_number(to)
            flag = country.split()[0] if country else "🌍"
            code = extract_code(txt)
            line = (f"{'═'*20}\n📩 <b>#{i}</b> | 🕐 {dt}\n"
                    f"📱 {flag} <code>{to}</code>\n💬 <i>{txt}</i>")
            if code: line += f"\n🔐 <b>الكود: <code>{code}</code></b>"
            lines.append(line)
        send_chunks(cid, f"📨 <b>رسائل اليوم ({total}):</b>\n\n", lines)

    elif data == "adm_users" and uid in ADMIN_IDS:
        with get_db() as c:
            users = c.execute("SELECT user_id,username,join_date,total_codes FROM users ORDER BY total_codes DESC LIMIT 20").fetchall()
        if not users:
            smart_edit(cid, uid, "👥 <b>لا يوجد مستخدمون بعد</b>",
                       types.InlineKeyboardMarkup().add(back("admin_panel")))
            return
        lines = []
        for i, u in enumerate(users, 1):
            un = f"@{u[1]}" if u[1] else "—"
            lines.append(f"{i}. <code>{u[0]}</code> | {un} | 🎯{u[3]} | 📅{u[2]}")
        send_chunks(cid, f"👥 <b>أحدث المستخدمين (Top 20):</b>\n\n", lines)

    elif data == "adm_balances" and uid in ADMIN_IDS:
        with get_db() as c:
            users = c.execute("SELECT user_id,username,balance,total_codes FROM users WHERE balance>0 ORDER BY balance DESC LIMIT 20").fetchall()
            total_paid = c.execute("SELECT SUM(balance) FROM users").fetchone()[0] or 0
        if not users:
            smart_edit(cid, uid, "💰 <b>لا يوجد مستخدمون لديهم رصيد حالياً</b>",
                       types.InlineKeyboardMarkup().add(back("admin_panel")))
            return
        lines = []
        for i, u in enumerate(users, 1):
            un = f"@{u[1]}" if u[1] else "—"
            lines.append(f"{i}. <code>{u[0]}</code> {un}\n💰 ${round(u[2],3)} | 🎯 {u[3]} كود")
        lines.append(f"\n📊 <b>إجمالي الأرصدة: ${round(total_paid,3)}</b>")
        send_chunks(cid, "💰 <b>أرصدة المستخدمين:</b>\n\n", lines)

    elif data == "adm_clear_history" and uid in ADMIN_IDS:
        with get_db() as c:
            count = c.execute("SELECT COUNT(*) FROM history").fetchone()[0]
            c.execute("DELETE FROM history")
        smart_edit(cid, uid,
            f"✅ <b>تم مسح السجل</b>\n\n"
            f"🗑 عدد السجلات المحذوفة: <b>{count}</b>",
            types.InlineKeyboardMarkup().add(back("admin_panel")))

    elif data == "adm_block_num" and uid in ADMIN_IDS:
        smart_edit(cid, uid, "🔢 <b>أرسل الرقم المراد حظره:</b>",
                   types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))
        set_pending(uid, "block_num")

    elif data == "adm_blocked_list" and uid in ADMIN_IDS:
        with get_db() as c:
            nums = c.execute("SELECT number,blocked_at FROM blocked_numbers").fetchall()
        if not nums:
            smart_edit(cid, uid, "📋 <b>لا توجد أرقام محظورة</b>",
                       types.InlineKeyboardMarkup().add(back("admin_panel")))
            return
        lines = [f"🚫 <code>{n[0]}</code> — {n[1]}" for n in nums]
        send_chunks(cid, f"🔢 <b>الأرقام المحظورة ({len(nums)}):</b>\n\n", lines)

    elif data == "adm_broadcast" and uid in ADMIN_IDS:
        smart_edit(cid, uid, "📣 <b>أرسل نص الرسالة الجماعية:</b>",
                   types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))
        set_pending(uid, "broadcast")

    elif data == "adm_ban" and uid in ADMIN_IDS:
        smart_edit(cid, uid, "🚫 <b>أرسل ID المستخدم للحظر:</b>",
                   types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))
        set_pending(uid, "ban_user")

    elif data == "adm_unban" and uid in ADMIN_IDS:
        smart_edit(cid, uid, "✅ <b>أرسل ID المستخدم لرفع الحظر:</b>",
                   types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))
        set_pending(uid, "unban_user")

    elif data == "adm_setimg" and uid in ADMIN_IDS:
        smart_edit(cid, uid, "🖼️ <b>أرسل الصورة الآن:</b>",
                   types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))
        set_pending(uid, "set_image")

    elif data == "adm_delimg" and uid in ADMIN_IDS:
        ss("bot_image", "")
        with get_db() as c:
            c.execute("UPDATE users SET has_image=0")
        bot.answer_callback_query(call.id, "✅ تم حذف الصورة")
        show_admin(cid, uid)

    elif data == "adm_apps" and uid in ADMIN_IDS:
        with get_db() as c:
            apps = c.execute("SELECT * FROM apps").fetchall()
        mk = types.InlineKeyboardMarkup(row_width=2)
        for a in apps:
            mk.add(btn(f"🗑 {a[1]}", f"del_app_{a[0]}"))
        mk.add(back("admin_panel"))
        smart_edit(cid, uid, "📱 <b>اختر التطبيق للحذف:</b>", mk)

    elif data == "add_app" and uid in ADMIN_IDS:
        smart_edit(cid, uid, "✏️ <b>أرسل اسم التطبيق:</b>",
                   types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))
        set_pending(uid, "add_app")

    elif data.startswith("del_app_") and uid in ADMIN_IDS:
        aid = data.split("_")[2]
        with get_db() as c:
            c.execute("DELETE FROM apps WHERE id=?", (aid,))
        bot.answer_callback_query(call.id, "✅ تم الحذف")
        with get_db() as c:
            apps = c.execute("SELECT * FROM apps").fetchall()
        mk = types.InlineKeyboardMarkup(row_width=2)
        for a in apps:
            mk.add(btn(f"🗑 {a[1]}", f"del_app_{a[0]}"))
        mk.add(back("admin_panel"))
        smart_edit(cid, uid, "📱 <b>اختر التطبيق للحذف:</b>", mk)

    elif data == "adm_combos" and uid in ADMIN_IDS:
        with get_db() as c:
            apps = c.execute("SELECT name FROM apps").fetchall()
        mk = types.InlineKeyboardMarkup(row_width=3)
        for a in apps:
            mk.add(btn(a[0], f"up_combo_{a[0]}"))
        mk.add(back("admin_panel"))
        smart_edit(cid, uid, "📦 <b>اختر التطبيق لرفع الأرقام:</b>", mk)

    elif data.startswith("up_combo_") and uid in ADMIN_IDS:
        app_name = data[9:]
        smart_edit(cid, uid, f"📤 <b>رفع أرقام {app_name}</b>\nأرسل ملف TXT بالأرقام.",
                   types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))
        set_pending(uid, "upload_combo", app_name)

    elif data == "del_all_combos" and uid in ADMIN_IDS:
        with get_db() as c:
            count = c.execute("SELECT COUNT(*) FROM combos").fetchone()[0]
            c.execute("DELETE FROM combos")
        smart_edit(cid, uid,
            f"✅ <b>تم حذف جميع الأرقام</b>\n\n"
            f"🗑 عدد السجلات المحذوفة: <b>{count}</b>",
            types.InlineKeyboardMarkup().add(back("admin_panel")))

    elif data == "adm_stats" and uid in ADMIN_IDS:
        with get_db() as c:
            u  = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            a  = c.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
            s  = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            h  = c.execute("SELECT COUNT(*) FROM history").fetchone()[0]
            bl = c.execute("SELECT COUNT(*) FROM blocked_numbers").fetchone()[0]
            tc = c.execute("SELECT SUM(total_codes) FROM users").fetchone()[0] or 0
        smart_edit(cid, uid,
            f"📊 <b>إحصائيات البوت</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"👥 المستخدمون: <b>{u}</b>\n"
            f"📱 التطبيقات: <b>{a}</b>\n"
            f"⏳ جلسات نشطة: <b>{s}</b>\n"
            f"📨 رسائل معالجة: <b>{h}</b>\n"
            f"🎯 أكواد موزّعة: <b>{tc}</b>\n"
            f"🚫 أرقام محظورة: <b>{bl}</b>",
            types.InlineKeyboardMarkup().add(back("admin_panel")))

    elif data == "adm_squad_creds" and uid in ADMIN_IDS:
        cur_user = gs("squad_user") or SQUAD_USER
        status = "🟢 متصل" if squad_logged_in else "🔴 غير متصل"
        smart_edit(cid, uid,
            f"🔑 <b>معلومات سكواد</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 اليوزر:    <code>{cur_user}</code>\n"
            f"🔒 الباسورد: <code>{'•' * 8}</code>\n"
            f"📡 الحالة:    <b>{status}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"<i>اختر ما تريد:</i>",
            types.InlineKeyboardMarkup(row_width=1).add(
                btn("🔍 فحص الاتصال",      "adm_squad_check"),
                btn("👤 تغيير اليوزر",     "adm_squad_set_user"),
                btn("🔒 تغيير الباسورد",  "adm_squad_set_pass"),
                back("admin_panel")
            )
        )

    elif data == "adm_squad_check" and uid in ADMIN_IDS:
        bot.answer_callback_query(call.id, "⏳ جاري فحص الاتصال...")
        squad_session.cookies.clear()
        squad_logged_in = False
        ok = squad_login()
        cur_user = gs("squad_user") or SQUAD_USER
        if ok:
            try:
                squad_session.get(SQUAD_BASE + "/agent/MySMSNumbers",
                                  headers={"User-Agent": "Mozilla/5.0"})
                res = squad_session.get(SQUAD_NUMBERS,
                    headers=squad_h(SQUAD_BASE + "/agent/MySMSNumbers"),
                    params={"frange": "", "fclient": "", "iDisplayStart": 0,
                            "iDisplayLength": 5000, "sEcho": 1},
                    timeout=10)
                data_json = res.json()
                nums_count = data_json.get("iTotalRecords", len(data_json.get("aaData", [])))
                status_text = (
                    f"✅ <b>الاتصال صحيح!</b>\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n"
                    f"👤 اليوزر:   <code>{cur_user}</code>\n"
                    f"📡 الحالة:   🟢 <b>متصل بنجاح</b>\n"
                    f"📱 الأرقام:  <b>{nums_count}</b> رقم متاح\n"
                    f"━━━━━━━━━━━━━━━━━━━━━"
                )
            except Exception as e:
                status_text = (
                    f"⚠️ <b>دخول ناجح لكن فشل جلب البيانات</b>\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n"
                    f"👤 اليوزر:  <code>{cur_user}</code>\n"
                    f"📡 الحالة:  🟡 <b>متصل جزئياً</b>\n"
                    f"⚠️ {str(e)[:100]}\n"
                    f"━━━━━━━━━━━━━━━━━━━━━"
                )
        else:
            status_text = (
                f"❌ <b>فشل الاتصال!</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 اليوزر:   <code>{cur_user}</code>\n"
                f"📡 الحالة:   🔴 <b>غير متصل</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"<i>تحقق من اليوزر والباسورد.</i>"
            )
        smart_edit(cid, uid, status_text,
            types.InlineKeyboardMarkup(row_width=1).add(
                btn("🔄 إعادة الفحص",     "adm_squad_check"),
                btn("👤 تغيير اليوزر",    "adm_squad_set_user"),
                btn("🔒 تغيير الباسورد", "adm_squad_set_pass"),
                back("admin_panel")
            )
        )

    elif data == "adm_squad_set_user" and uid in ADMIN_IDS:
        set_pending(uid, "squad_new_user")
        smart_edit(cid, uid,
            f"👤 <b>تغيير يوزر سكواد</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"أرسل اليوزر الجديد:",
            types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))

    elif data == "adm_squad_set_pass" and uid in ADMIN_IDS:
        set_pending(uid, "squad_new_pass")
        smart_edit(cid, uid,
            f"🔒 <b>تغيير باسورد سكواد</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"أرسل الباسورد الجديد:",
            types.InlineKeyboardMarkup().add(btn("❌ إلغاء", "cancel_input")))

    elif data == "adm_lang" and uid in ADMIN_IDS:
        cur_lang = gs("bot_lang") or "ar"
        ar_check = "✅ " if cur_lang == "ar" else ""
        en_check = "✅ " if cur_lang == "en" else ""
        smart_edit(cid, uid,
            f"🌐 <b>لغة البوت</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"اللغة الافتراضية الحالية:\n"
            f"<b>{'🇸🇦 العربية' if cur_lang == 'ar' else '🇬🇧 الإنجليزية'}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"<i>هون تختار اللغة الافتراضية للمستخدمين الجدد:</i>",
            types.InlineKeyboardMarkup(row_width=1).add(
                btn(f"{ar_check}🇸🇦 العربية (افتراضي)", "set_lang_ar"),
                btn(f"{en_check}🇬🇧 English",            "set_lang_en"),
                back("admin_panel")
            )
        )

    elif data in ("set_lang_ar", "set_lang_en") and uid in ADMIN_IDS:
        lang = "ar" if data == "set_lang_ar" else "en"
        ss("bot_lang", lang)
        lang_name = "🇸🇦 العربية" if lang == "ar" else "🇬🇧 English"
        bot.answer_callback_query(call.id, f"✅ تم تغيير اللغة إلى {lang_name}", show_alert=True)
        show_admin(cid, uid)

    elif data in ("pick_lang_ar", "pick_lang_en"):
        lang = "ar" if data == "pick_lang_ar" else "en"
        ss(f"lang_{uid}", lang)
        try: bot.delete_message(cid, call.message.message_id)
        except: pass
        if not check_sub(cid, uid): return
        show_home(cid, uid)

    elif data == "toggle_lang":
        cur = get_lang(uid)
        new_lang = "en" if cur == "ar" else "ar"
        ss(f"lang_{uid}", new_lang)
        show_home(cid, uid)

    elif data == "cancel_input":
        with get_db() as c:
            c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
        show_home(cid, uid)

    elif data == "none":
        pass

# ═══════════════════════════════════════════
#           معالج الرسائل
# ═══════════════════════════════════════════
@bot.message_handler(content_types=['text', 'photo', 'document'])
def handle_inputs(msg):
    global SQUAD_USER, SQUAD_PASS, squad_logged_in
    uid = msg.from_user.id
    cid = msg.chat.id
    logger.info(f"✉️ uid={uid} type={msg.content_type}")
    with get_db() as c:
        pending = c.execute("SELECT action,data FROM pending_inputs WHERE user_id=?", (uid,)).fetchone()
    if not pending: return
    action, pdata = pending

    try:
        if action == "add_app" and msg.text:
            with get_db() as c:
                try:
                    c.execute("INSERT INTO apps(name) VALUES(?)", (msg.text.strip(),))
                    bot.reply_to(msg, f"✅ تم إضافة <b>{msg.text.strip()}</b>")
                except:
                    bot.reply_to(msg, "❌ التطبيق موجود مسبقاً")
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            show_home(cid, uid)

        elif action == "set_image" and msg.photo:
            ss("bot_image", msg.photo[-1].file_id)
            with get_db() as c:
                c.execute("UPDATE users SET has_image=1 WHERE user_id=?", (uid,))
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            bot.reply_to(msg, "✅ تم تعيين الصورة")
            show_home(cid, uid)

        elif action == "broadcast" and msg.text and uid in ADMIN_IDS:
            with get_db() as c:
                users = c.execute("SELECT user_id FROM users").fetchall()
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            ok = 0
            for (u_id,) in users:
                try:
                    bot.send_message(u_id, f"📣 <b>رسالة من الإدارة:</b>\n\n{msg.text}")
                    ok += 1
                    time.sleep(0.05)
                except: pass
            bot.reply_to(msg, f"✅ تم الإرسال لـ <b>{ok}</b> من {len(users)}")
            show_home(cid, uid)

        elif action == "ban_user" and msg.text and uid in ADMIN_IDS:
            ss(f"ban_{msg.text.strip()}", "1")
            with get_db() as c:
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            bot.reply_to(msg, f"🚫 تم حظر <code>{msg.text.strip()}</code>")
            show_home(cid, uid)

        elif action == "unban_user" and msg.text and uid in ADMIN_IDS:
            with get_db() as c:
                c.execute("DELETE FROM settings WHERE key=?", (f"ban_{msg.text.strip()}",))
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            bot.reply_to(msg, f"✅ تم رفع الحظر عن <code>{msg.text.strip()}</code>")
            show_home(cid, uid)

        elif action == "block_num" and msg.text and uid in ADMIN_IDS:
            num = re.sub(r'\D', '', msg.text.strip())
            with get_db() as c:
                c.execute("INSERT OR IGNORE INTO blocked_numbers(number,blocked_at) VALUES(?,?)",
                          (num, datetime.now().strftime('%Y-%m-%d %H:%M')))
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            bot.reply_to(msg, f"🚫 تم حظر الرقم <code>{num}</code>")
            show_home(cid, uid)

        elif action == "squad_count_input" and msg.text and uid in ADMIN_IDS:
            parts = pdata.split("|", 2)
            code = parts[0]
            app_name = parts[1]
            existing_count = int(parts[2])
            raw = gs(f"squad_countries_{uid}")
            if not raw:
                bot.reply_to(msg, "❌ انتهت الجلسة، أعد فتح أرقام سكواد")
                return
            by_country = json.loads(raw)
            available = by_country.get(code, [])
            total_available = len(available)
            label = COUNTRY_MAP.get(code, f"🌍 {code}")
            flag = label.split()[0]
            txt = msg.text.strip().lower()
            if txt == "all":
                count = total_available
            else:
                try:
                    count = int(txt)
                except:
                    bot.reply_to(msg, "❌ أرسل رقماً صحيحاً أو كلمة <code>all</code>")
                    return
            if count <= 0:
                bot.reply_to(msg, "❌ العدد يجب أن يكون أكبر من صفر")
                return
            count = min(count, total_available)
            with get_db() as c2:
                c2.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            if existing_count > 0:
                mk = types.InlineKeyboardMarkup(row_width=1)
                mk.add(btn(f"🔀 دمج مع الأرقام القديمة ({existing_count})",
                           f"rxmerge_merge_{uid}_{code}_{app_name}_{count}", "primary"))
                mk.add(btn(f"🗑 استبدال الأرقام القديمة بـ {count} رقم جديد",
                           f"rxmerge_replace_{uid}_{code}_{app_name}_{count}"))
                mk.add(btn("❌ إلغاء", "adm_squad_numbers"))
                bot.send_message(cid,
                    f"⚠️ <b>يوجد أرقام قديمة!</b>\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n"
                    f"📱 التطبيق:     <b>{app_name}</b>\n"
                    f"🌍 الدولة:      {flag} <b>{label}</b>\n"
                    f"📦 قديمة:       <b>{existing_count}</b> رقم\n"
                    f"➕ ستضاف:      <b>{count}</b> رقم\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n"
                    f"<i>اختر الطريقة:</i>", reply_markup=mk)
            else:
                nums = available[:count]
                with get_db() as c2:
                    c2.execute("INSERT OR REPLACE INTO combos(service,country_code,numbers) VALUES(?,?,?)",
                               (app_name.upper(), code, json.dumps(nums)))
                mk = types.InlineKeyboardMarkup(row_width=1)
                mk.add(btn("🔙 رجوع للدول", "adm_squad_numbers"))
                mk.add(back("admin_panel"))
                bot.send_message(cid,
                    f"✅ <b>تمت الإضافة بنجاح!</b>\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n"
                    f"📱 التطبيق:  <b>{app_name}</b>\n"
                    f"🌍 الدولة:   {flag} <b>{label}</b>\n"
                    f"📦 المجموع:  <b>{len(nums)}</b> رقم\n"
                    f"━━━━━━━━━━━━━━━━━━━━━", reply_markup=mk)

        elif action == "squad_new_user" and msg.text and uid in ADMIN_IDS:
            new_user = msg.text.strip()
            ss("squad_user", new_user)
            SQUAD_USER = new_user
            squad_logged_in = False
            with get_db() as c:
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            bot.reply_to(msg,
                f"✅ <b>تم تغيير اليوزر!</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 اليوزر الجديد: <code>{new_user}</code>\n"
                f"<i>سيتم إعادة تسجيل الدخول تلقائياً.</i>")
            show_admin(cid, uid)

        elif action == "squad_new_pass" and msg.text and uid in ADMIN_IDS:
            new_pass = msg.text.strip()
            ss("squad_pass", new_pass)
            SQUAD_PASS = new_pass
            squad_logged_in = False
            with get_db() as c:
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            bot.reply_to(msg,
                f"✅ <b>تم تغيير الباسورد!</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"🔒 تم الحفظ بنجاح\n"
                f"<i>سيتم إعادة تسجيل الدخول تلقائياً.</i>")
            show_admin(cid, uid)

        elif action == "withdraw_info" and msg.text:
            with get_db() as c:
                u = c.execute("SELECT balance FROM users WHERE user_id=?", (uid,)).fetchone()
                balance = round(u[0], 3) if u else 0
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            try:
                uname = msg.from_user.username or "—"
                bot.send_message(ADMIN_IDS[0],
                    f"💸 <b>طلب سحب جديد!</b>\n\n"
                    f"👤 المستخدم: @{uname} (<code>{uid}</code>)\n"
                    f"💰 المبلغ: <b>${balance}</b>\n"
                    f"📋 التفاصيل:\n{msg.text}")
            except: pass
            bot.reply_to(msg,
                f"✅ <b>تم إرسال طلب السحب!</b>\n\n"
                f"💰 المبلغ: <b>${balance}</b>\n"
                f"⏳ سيتم مراجعة طلبك خلال 24 ساعة")
            show_home(cid, uid)

        elif action == "upload_combo" and msg.document:
            fi = bot.get_file(msg.document.file_id)
            content = bot.download_file(fi.file_path).decode('utf-8', errors='ignore')
            sorted_nums = {}
            total = 0
            for line in content.splitlines():
                phone = re.sub(r'\D', '', line)
                if len(phone) < 7: continue
                fc = "UNKNOWN"
                for code in sorted(COUNTRY_MAP.keys(), key=len, reverse=True):
                    if phone.startswith(code):
                        fc = code
                        break
                if fc != "UNKNOWN":
                    sorted_nums.setdefault(fc, []).append(phone)
                    total += 1
            with get_db() as c:
                for code, nums in sorted_nums.items():
                    ex = c.execute("SELECT numbers FROM combos WHERE service=? AND country_code=?",
                                   (pdata.upper(), code)).fetchone()
                    nl = list(set(json.loads(ex[0]) + nums)) if ex else nums
                    c.execute("INSERT OR REPLACE INTO combos(service,country_code,numbers) VALUES(?,?,?)",
                              (pdata.upper(), code, json.dumps(nl)))
                c.execute("DELETE FROM pending_inputs WHERE user_id=?", (uid,))
            bot.reply_to(msg, f"✅ تم رفع <b>{total}</b> رقم!")
            show_home(cid, uid)

    except Exception as e:
        logger.error(f"handle_inputs: {e}", exc_info=True)
        bot.reply_to(msg, "❌ حدث خطأ، حاول مجدداً")

# ═══════════════════════════════════════════
#           تشغيل البوت
# ═══════════════════════════════════════════
if __name__ == "__main__":
    logger.info("🔧 تهيئة قاعدة البيانات...")
    init_db()
    logger.info("✅ قاعدة البيانات جاهزة")
    saved_user = gs("squad_user")
    saved_pass = gs("squad_pass")
    if saved_user: SQUAD_USER = saved_user
    if saved_pass: SQUAD_PASS = saved_pass
    logger.info(f"🔑 بيانات سكواد: {SQUAD_USER}")
    logger.info("🔗 تسجيل الدخول على سكواد...")
    ok = squad_login()
    logger.info(f"{'✅ تم تسجيل الدخول' if ok else '⚠️ فشل تسجيل الدخول'}")
    logger.info("🚀 بدء مراقبة الرسائل...")
    threading.Thread(target=monitor_loop, daemon=True).start()
    logger.info("🤖 البوت يعمل الآن ✅")
    bot.infinity_polling(timeout=60, long_polling_timeout=60)
