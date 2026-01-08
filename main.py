import os
import re
import requests
import time
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext, CallbackQueryHandler
import yt_dlp
from flask import Flask
from threading import Thread
from urllib.parse import urlparse

# ========== إعدادات البوت ==========
TOKEN = os.environ.get("TOKEN", "8254913522:AAH4NavNtC8JsP-EgN9hu0J3OaloG4EfVRo")
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "@DownloadGate")
CHANNEL_LINK = f"https://t.me/{CHANNEL_USERNAME[1:]}"

# ========== Flask للبقاء نشط ==========
app = Flask(__name__)

@app.route('/')
def home():
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Telegram Video Bot</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{ 
                font-family: Arial, sans-serif; 
                text-align: center; 
                padding: 50px; 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }}
            .container {{ 
                max-width: 600px; 
                margin: 0 auto; 
                background: rgba(255,255,255,0.1);
                padding: 30px;
                border-radius: 15px;
                backdrop-filter: blur(10px);
            }}
            h1 {{ font-size: 2.5em; margin-bottom: 20px; }}
            .status {{ 
                background: green; 
                color: white; 
                padding: 10px 20px; 
                border-radius: 20px; 
                display: inline-block;
                font-weight: bold;
                margin: 10px;
            }}
            .info {{ 
                margin: 20px 0; 
                text-align: left;
                background: rgba(255,255,255,0.2);
                padding: 20px;
                border-radius: 10px;
            }}
            a {{ 
                color: #fff; 
                text-decoration: underline;
                font-weight: bold;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🤖 Telegram Video Downloader Bot</h1>
            <div class="status">✅ ONLINE</div>
            <div class="info">
                <p><strong>🔄 Status:</strong> Running 24/7</p>
                <p><strong>📅 Started:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
                <p><strong>📢 Channel:</strong> {CHANNEL_USERNAME}</p>
                <p><strong>⚡ Uptime:</strong> Always Active</p>
                <p><strong>🔗 Bot Link:</strong> <a href="https://t.me/{TOKEN.split(':')[0]}_bot">@{TOKEN.split(':')[0]}_bot</a></p>
            </div>
            <p>Bot is running smoothly on GitHub + Railway!</p>
            <p>Supports: TikTok, Instagram, YouTube, Twitter, Facebook</p>
        </div>
    </body>
    </html>
    """

@app.route('/ping')
def ping():
    return "pong"

@app.route('/health')
def health():
    return {
        "status": "active",
        "bot": "running",
        "channel": CHANNEL_USERNAME,
        "timestamp": datetime.now().isoformat(),
        "uptime": "24/7"
    }

def run_flask():
    app.run(host='0.0.0.0', port=8080, debug=False, threaded=True)

Thread(target=run_flask, daemon=True).start()

# ========== إعداد التسجيل ==========
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('bot.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# ========== دالة التحقق من الاشتراك ==========
def check_subscription(user_id):
    """تحقق إذا كان المستخدم مشترك في القناة"""
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/getChatMember"
        params = {
            "chat_id": CHANNEL_USERNAME,
            "user_id": user_id
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        logger.info(f"🔍 تحقق الاشتراك - المستخدم: {user_id}, القناة: {CHANNEL_USERNAME}")
        
        if data.get("ok"):
            status = data.get("result", {}).get("status")
            logger.info(f"📊 حالة المستخدم {user_id}: {status}")
            
            if status in ["creator", "administrator", "member"]:
                return True
        
        return False
    except Exception as e:
        logger.error(f"خطأ في التحقق: {e}")
        return False

# ========== دالة تنزيل الفيديو ==========
def download_video(url):
    """تنزيل الفيديو باستخدام yt-dlp مع معالجة جميع المنصات"""
    try:
        # إنشاء مجلد التحميلات
        os.makedirs("downloads", exist_ok=True)
        
        # إعدادات yt-dlp لجميع المنصات
        ydl_opts = {
            'outtmpl': 'downloads/%(title).100s.%(ext)s',
            'quiet': False,
            'no_warnings': False,
            'format': 'best[filesize<50M]/best',
            'merge_output_format': 'mp4',
            'socket_timeout': 30,
            'retries': 10,
            'fragment_retries': 10,
            'extractor_retries': 3,
            'ignoreerrors': False,
            'progress_hooks': [],
            'noprogress': True,
            'consoletitle': False,
            'cachedir': False,
            'no_color': True,
        }
        
        # إعدادات خاصة لكل منصة
        if 'instagram.com' in url:
            ydl_opts['extractor_args'] = {'instagram': {'post_data': 'mp4'}}
            ydl_opts['cookiefile'] = 'cookies.txt' if os.path.exists('cookies.txt') else None
            
        elif 'tiktok.com' in url:
            ydl_opts['referer'] = 'https://www.tiktok.com/'
            ydl_opts['headers'] = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
            
        elif 'twitter.com' in url or 'x.com' in url:
            ydl_opts['extractor_args'] = {'twitter': {'format': 'mp4'}}
            
        elif 'facebook.com' in url or 'fb.watch' in url:
            ydl_opts['extractor_args'] = {'facebook': {'format': 'mp4'}}
            
        elif 'snapchat.com' in url:
            ydl_opts['extractor_args'] = {'snapchat': {'format': 'mp4'}}
        
        logger.info(f"⏬ بدء تنزيل الفيديو من: {url}")
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # استخراج المعلومات وتنزيل الفيديو
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            logger.info(f"📁 تم إنشاء الملف: {filename}")
            
            # التحقق من وجود الملف
            if os.path.exists(filename):
                return filename
            
            # إذا كان الاسم بدون امتداد، جرب مع .mp4
            if not filename.endswith('.mp4'):
                mp4_file = filename + '.mp4'
                if os.path.exists(mp4_file):
                    return mp4_file
                
                # أو بدون الامتداد الحالي + .mp4
                base_name = os.path.splitext(filename)[0]
                mp4_file = base_name + '.mp4'
                if os.path.exists(mp4_file):
                    return mp4_file
            
            # البحث عن أي ملف في مجلد التحميلات
            for file in os.listdir('downloads'):
                if file.endswith('.mp4') or file.endswith('.webm'):
                    return os.path.join('downloads', file)
        
        return None
        
    except Exception as e:
        logger.error(f"❌ خطأ في التنزيل: {e}")
        return None

# ========== دالة تنظيف الملفات القديمة ==========
def cleanup_old_files():
    """حذف الملفات الأقدم من ساعة"""
    try:
        if os.path.exists("downloads"):
            now = time.time()
            for filename in os.listdir("downloads"):
                filepath = os.path.join("downloads", filename)
                if os.path.isfile(filepath):
                    file_age = now - os.path.getmtime(filepath)
                    if file_age > 3600:  # أقدم من ساعة
                        os.remove(filepath)
                        logger.info(f"🧹 حذف ملف قديم: {filename}")
    except Exception as e:
        logger.error(f"خطأ في التنظيف: {e}")

# ========== معالجة /start ==========
def start(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    
    logger.info(f"👤 المستخدم {user_name} ({user_id}) ضغط /start")
    
    # التحقق من الاشتراك
    is_subscribed = check_subscription(user_id)
    
    if not is_subscribed:
        keyboard = [
            [InlineKeyboardButton("📢 اشترك في القناة", url=CHANNEL_LINK)],
            [InlineKeyboardButton("✅ تحقق من الاشتراك", callback_data="check_sub")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        update.message.reply_text(
            f"🔐 **مرحباً {user_name}!**\n\n"
            f"⚡ **للاستفادة من البوت يجب الاشتراك في قناتنا أولاً**\n\n"
            f"📢 **القناة:** {CHANNEL_USERNAME}\n"
            f"🔗 **الرابط:** {CHANNEL_LINK}\n\n"
            "**خطوات الاستخدام:**\n"
            "1️⃣ اضغط على زر 'اشترك في القناة'\n"
            "2️⃣ انضم للقناة\n"
            "3️⃣ عد للبوت واضغط 'تحقق من الاشتراك'\n"
            "4️⃣ أرسل رابط الفيديو للتحميل\n\n"
            "⚠️ **ملاحظة:** لن يعمل البوت بدون الاشتراك!",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    else:
        update.message.reply_text(
            f"🎉 **أهلاً وسهلاً {user_name}!**\n\n"
            "✅ **تم التحقق من اشتراكك بنجاح!**\n\n"
            "📥 **يمكنك الآن إرسال روابط الفيديو من:**\n"
            "• 🎵 TikTok\n• 📸 Instagram\n• 📺 YouTube\n• 🐦 Twitter\n"
            "• 📘 Facebook\n• 👻 Snapchat\n\n"
            "⚡ **سيقوم البوت بتحميل الفيديو وإرساله لك مباشرة!**\n\n"
            "💡 **مثال على الروابط:**\n"
            "https://www.tiktok.com/...\n"
            "https://www.youtube.com/...\n"
            "https://www.instagram.com/...",
            parse_mode="Markdown"
        )

# ========== معالجة زر التأكيد ==========
def button_callback(update: Update, context: CallbackContext):
    query = update.callback_query
    user_id = query.from_user.id
    user_name = query.from_user.first_name
    
    query.answer()
    
    if query.data == "check_sub":
        is_subscribed = check_subscription(user_id)
        
        if is_subscribed:
            keyboard = [[InlineKeyboardButton("🚀 إرسال رابط فيديو الآن", switch_inline_query_current_chat="")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            query.edit_message_text(
                f"✅ **تهانينا {user_name}!**\n\n"
                "🎊 **تم التحقق من اشتراكك بنجاح!**\n\n"
                "📥 **يمكنك الآن إرسال أي رابط فيديو:**\n"
                "• TikTok • Instagram • YouTube • Twitter • Facebook • Snapchat\n\n"
                "⚡ **سيتم تحميله وإرساله لك فوراً!**",
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
        else:
            keyboard = [
                [InlineKeyboardButton("📢 اشترك في القناة الآن", url=CHANNEL_LINK)],
                [InlineKeyboardButton("🔄 تحقق مرة أخرى", callback_data="check_sub")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            query.edit_message_text(
                f"❌ **عذراً {user_name}!**\n\n"
                "⚠️ **لم يتم العثور على اشتراكك بعد!**\n\n"
                f"**يرجى:**\n"
                f"1️⃣ الانضمام للقناة: {CHANNEL_USERNAME}\n"
                f"2️⃣ الانتظار بضع ثواني\n"
                f"3️⃣ الضغط على 'تحقق مرة أخرى'\n\n"
                f"🔗 **رابط القناة:** {CHANNEL_LINK}",
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )

# ========== معالجة الروابط ==========
def handle_message(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    url = update.message.text.strip()
    
    logger.info(f"📩 رسالة من {user_name} ({user_id}): {url[:100]}")
    
    # التحقق من الاشتراك
    if not check_subscription(user_id):
        keyboard = [
            [InlineKeyboardButton("📢 اشترك في القناة", url=CHANNEL_LINK)],
            [InlineKeyboardButton("✅ تحقق من الاشتراك", callback_data="check_sub")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        update.message.reply_text(
            f"❌ **عذراً {user_name}!**\n\n"
            "🔒 **يجب الاشتراك في القناة أولاً لاستخدام البوت!**\n\n"
            f"📢 **القناة:** {CHANNEL_USERNAME}\n"
            f"🔗 **الرابط:** {CHANNEL_LINK}",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
        return
    
    # التحقق من أن الرابط صحيح
    if not re.match(r'^https?://', url):
        update.message.reply_text(
            "❌ **رابط غير صالح!**\n\n"
            "📝 **يرجى إرسال رابط يبدأ بـ http:// أو https://**",
            parse_mode="Markdown"
        )
        return
    
    # كشف المنصة
    platforms = {
        "TikTok 🎵": ["tiktok.com"],
        "Instagram 📸": ["instagram.com"],
        "YouTube 📺": ["youtube.com", "youtu.be"],
        "Twitter 🐦": ["twitter.com", "x.com"],
        "Facebook 📘": ["facebook.com", "fb.watch"],
        "Snapchat 👻": ["snapchat.com"]
    }
    
    platform_name = "غير معروف"
    for name, domains in platforms.items():
        for domain in domains:
            if domain in url.lower():
                platform_name = name
                break
    
    if platform_name == "غير معروف":
        update.message.reply_text(
            "❌ **المنصة غير مدعومة حالياً!**\n\n"
            "✅ **المنصات المدعومة:**\n"
            "• 🎵 TikTok\n• 📸 Instagram\n• 📺 YouTube\n• 🐦 Twitter\n"
            "• 📘 Facebook\n• 👻 Snapchat",
            parse_mode="Markdown"
        )
        return
    
    # إرسال رسالة الانتظار
    status_msg = update.message.reply_text(
        f"⏳ **جاري تحميل الفيديو من {platform_name}...**\n\n"
        "⚡ **قد يستغرق ذلك بضع ثواني**\n"
        "📊 **جاري معالجة طلبك...**",
        parse_mode="Markdown"
    )
    
    try:
        # تنزيل الفيديو
        file_path = download_video(url)
        
        if not file_path or not os.path.exists(file_path):
            context.bot.edit_message_text(
                chat_id=update.effective_chat.id,
                message_id=status_msg.message_id,
                text="❌ **فشل تحميل الفيديو!**\n\n"
                     "⚠️ **الأسباب المحتملة:**\n"
                     "• الرابط غير صحيح\n• الفيديو محذوف\n"
                     "• المشكلة من المصدر\n\n"
                     "💡 **جرب رابطاً آخر**",
                parse_mode="Markdown"
            )
            return
        
        # التحقق من حجم الملف
        file_size = os.path.getsize(file_path) / (1024 * 1024)  # بالـ MB
        
        if file_size > 50:
            context.bot.edit_message_text(
                chat_id=update.effective_chat.id,
                message_id=status_msg.message_id,
                text="❌ **الفيديو كبير جداً!**\n\n"
                     "⚠️ **حد تليجرام:** 50MB كحد أقصى\n"
                     f"📊 **حجم الفيديو:** {file_size:.1f}MB",
                parse_mode="Markdown"
            )
            os.remove(file_path)
            return
        
        # إرسال الفيديو
        context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=status_msg.message_id,
            text="📤 **جاري إرسال الفيديو...**\n\n"
                 "⚡ **شكراً لانتظارك**",
            parse_mode="Markdown"
        )
        
        with open(file_path, 'rb') as video:
            update.message.reply_video(
                video,
                caption=f"✅ **تم التحميل بنجاح!**\n\n"
                        f"📝 **المصدر:** {platform_name}\n"
                        f"👤 **بواسطة:** {user_name}\n"
                        f"📅 **الوقت:** {datetime.now().strftime('%H:%M:%S')}\n\n"
                        f"📢 **تابعنا:** {CHANNEL_USERNAME}",
                supports_streaming=True,
                parse_mode="Markdown"
            )
        
        # حذف رسالة الانتظار
        time.sleep(1)
        try:
            context.bot.delete_message(
                chat_id=update.effective_chat.id,
                message_id=status_msg.message_id
            )
        except:
            pass
        
        # حذف الملف
        os.remove(file_path)
        
        # تنظيف الملفات القديمة
        cleanup_old_files()
            
    except Exception as e:
        logger.error(f"خطأ في المعالجة: {e}")
        try:
            context.bot.edit_message_text(
                chat_id=update.effective_chat.id,
                message_id=status_msg.message_id,
                text=f"❌ **حدث خطأ!**\n\n"
                     f"⚠️ **التفاصيل:** {str(e)[:100]}\n\n"
                     "💡 **جرب رابطاً آخر**",
                parse_mode="Markdown"
            )
        except:
            update.message.reply_text("❌ حدث خطأ غير متوقع!")

# ========== الأمر /help ==========
def help_command(update: Update, context: CallbackContext):
    keyboard = [[InlineKeyboardButton("📢 انضم للقناة", url=CHANNEL_LINK)]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    update.message.reply_text(
        "🆘 **مركز المساعدة**\n\n"
        "📋 **أوامر البوت:**\n"
        "/start - بدء استخدام البوت\n"
        "/help - عرض هذه الرسالة\n"
        "/status - حالة البوت\n\n"
        "📌 **كيفية الاستخدام:**\n"
        "1️⃣ اشترك في القناة أولاً\n"
        "2️⃣ اضغط /start للتحقق\n"
        "3️⃣ أرسل رابط فيديو للتحميل\n\n"
        "✅ **المنصات المدعومة:**\n"
        "• 🎵 TikTok\n• 📸 Instagram\n• 📺 YouTube\n• 🐦 Twitter\n"
        "• 📘 Facebook\n• 👻 Snapchat\n\n"
        "⚠️ **ملاحظات:**\n"
        "• الحد الأقصى: 50MB\n"
        "• بعض الروابط قد لا تعمل\n"
        "• تأكد من الاشتراك أولاً\n\n"
        f"📢 **القناة:** {CHANNEL_USERNAME}",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

# ========== الأمر /status ==========
def status_command(update: Update, context: CallbackContext):
    update.message.reply_text(
        "📊 **حالة البوت:**\n\n"
        "✅ **يعمل على GitHub + Railway**\n"
        "⚡ **24/7 نشط**\n"
        "📡 **جاهز لاستقبال الروابط**\n"
        "🔄 **آخر تحديث:** " + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n\n"
        f"📢 **القناة:** {CHANNEL_USERNAME}\n"
        f"🔗 **الرابط:** {CHANNEL_LINK}",
        parse_mode="Markdown"
    )

# ========== معالجة الأخطاء ==========
def error_handler(update: Update, context: CallbackContext):
    logger.error(f"حدث خطأ: {context.error}")

# ========== التشغيل الرئيسي ==========
def main():
    # تنظيف الملفات القديمة عند البدء
    cleanup_old_files()
    
    logger.info("=" * 60)
    logger.info("🚀 بدء تشغيل بوت تحميل الفيديوهات")
    logger.info(f"📢 القناة: {CHANNEL_USERNAME}")
    logger.info(f"🔗 الرابط: {CHANNEL_LINK}")
    logger.info(f"🕐 الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)
    
    # إنشاء البوت
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher
    
    # إضافة المعالجات
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("help", help_command))
    dp.add_handler(CommandHandler("status", status_command))
    dp.add_handler(CallbackQueryHandler(button_callback))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_message))
    
    # معالج الأخطاء
    dp.add_error_handler(error_handler)
    
    # بدء البوت
    updater.start_polling(drop_pending_updates=True)
    
    logger.info("✅ البوت يعمل وبدأ في استقبال الرسائل...")
    logger.info("🌐 لوحة المراقبة: http://0.0.0.0:8080/")
    logger.info("🩺 رابط الصحة: http://0.0.0.0:8080/health")
    logger.info("📱 أرسل /start للبوت للبدء")
    logger.info("=" * 60)
    
    # البقاء في التشغيل
    updater.idle()

if __name__ == "__main__":
    main()