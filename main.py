import telebot
import time
import os
import uuid
import re
import random
from flask import Flask
from threading import Thread
from telebot import apihelper
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import yt_dlp

# --- 1. SERVER STATUS ---
app = Flask(__name__)
@app.route('/')
def home(): 
    return "STATUS: ONLINE | SYSTEM: OPERATIONAL 🟢"
    
def run_flask(): 
    app.run(host='0.0.0.0', port=7860)

# --- 2. CONFIGURATION ---
API_TOKEN = "8481534837:AAH89MQlZhTO9DlLUlfqbv7ulIPxJMQdXYg"
bot = telebot.TeleBot(API_TOKEN)

# --- 3. NETWORK ROUTING (Proxy System) ---
# Necessary for establishing connection via restricted servers
PROXY_POOL = [
    "http://51.159.115.233:3128",
    "http://139.59.1.14:8080",
    "http://20.111.54.16:8123",
    "http://167.71.29.138:8080",
    "http://165.22.215.111:8080",
    "http://203.24.108.161:80",
    "http://43.134.229.98:3128",
    "http://20.210.113.32:80",
    "http://20.24.43.214:8123",
    "http://103.152.112.162:80"
]

CURRENT_PROXY = None

def initialize_network():
    global CURRENT_PROXY
    print(" [SYSTEM] Initializing Network Connection...")
    random.shuffle(PROXY_POOL)
    
    for proxy in PROXY_POOL:
        try:
            apihelper.proxy = {'https': proxy}
            bot.get_me() 
            print(f" [SUCCESS] Connected via Gateway: {proxy}")
            CURRENT_PROXY = proxy
            return True
        except:
            continue
            
    print(" [WARNING] Network Congestion. Retrying...")
    return False

# Initialize Connection
initialize_network()

# --- 4. SESSION MANAGER ---
URL_STORE = {}
def save_session(url):
    session_id = str(uuid.uuid4())[:8]
    URL_STORE[session_id] = url
    return session_id
def get_session(session_id):
    return URL_STORE.get(session_id)

# --- 5. MEDIA PROCESSING ENGINE (Secure Core) ---
def process_media_request(url, action):
    filename = f"secure_media_{uuid.uuid4()}"
    cookie_path = '/code/cookies.txt' if os.path.exists('/code/cookies.txt') else 'cookies.txt'
    
    # Advanced Options
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'outtmpl': f'/tmp/{filename}.%(ext)s',
        'cookiefile': cookie_path,
        'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }

    print(f" [ENGINE] Processing URL: {url}")

    try:
        # --- VIDEO PROCESSING ---
        if action == 'vid':
            ydl_opts['format'] = 'best'
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                return ydl.prepare_filename(info), "file"

        # --- AUDIO EXTRACTION ---
        if action == 'aud':
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3'}]
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
                return f"/tmp/{filename}.mp3", "file"
        
        # --- METADATA RETRIEVAL ---
        if action in ['img', 'cap']:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if action == 'cap': return info.get('title') or info.get('description'), "text"
                if action == 'img': return info.get('thumbnail'), "url"

    except Exception as e:
        return None, str(e)
    
    return None, "Unknown System Error"

# --- 6. INTERFACE HANDLERS ---
@bot.message_handler(commands=['start'])
def start(m):
    welcome_text = (
        "👋 **Welcome to Premium Media Downloader**\n\n"
        "✅ **Status:** Online\n"
        "🔒 **Security:** Encrypted\n\n"
        "Please send a valid TikTok or Instagram link to proceed."
    )
    bot.reply_to(m, welcome_text, parse_mode="Markdown")

@bot.message_handler(func=lambda m: True)
def handle_link(m):
    url_match = re.search(r'(https?://[^\s]+)', m.text)
    if not url_match: return
    url = url_match.group(0)
    
    # Filter for supported platforms
    if not any(x in url for x in ["tiktok", "instagram", "reel", "short"]): 
        return

    session_id = save_session(url)
    
    # Professional Button Layout
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🎥 Download Video", callback_data=f"vid|{session_id}"),
        InlineKeyboardButton("🎵 Extract Audio", callback_data=f"aud|{session_id}"),
        InlineKeyboardButton("🖼️ View Thumbnail", callback_data=f"img|{session_id}"),
        InlineKeyboardButton("📝 Copy Caption", callback_data=f"cap|{session_id}")
    )
    bot.reply_to(m, "⚙️ **Select Download Format:**", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: True)
def callback(c):
    try:
        action, session_id = c.data.split("|")
        url = get_session(session_id)
        if not url: return

        # User Feedback
        bot.answer_callback_query(c.id, "Processing Request...")
        
        # Action Indicators
        if action == 'vid': bot.send_chat_action(c.message.chat.id, 'upload_video')
        elif action == 'aud': bot.send_chat_action(c.message.chat.id, 'upload_voice')
        elif action == 'img': bot.send_chat_action(c.message.chat.id, 'upload_photo')
        
        # Execution
        result, type_ = process_media_request(url, action)
        chat_id = c.message.chat.id
        
        if not result:
            error_msg = f"⚠️ **Process Failed.**\nTechnical Details: `{type_}`"
            bot.send_message(chat_id, error_msg, parse_mode="Markdown")
            return

        # Delivery
        if type_ == "text": 
            bot.send_message(chat_id, f"📝 **Caption:**\n\n{result}")
        elif type_ == "url": 
            bot.send_photo(chat_id, result, caption="🖼️ **Thumbnail Preview**")
        elif type_ == "file":
            try:
                with open(result, 'rb') as f:
                    if action == 'vid': 
                        bot.send_video(chat_id, f, caption="✅ **Download Complete** | Premium Downloader")
                    elif action == 'aud': 
                        bot.send_audio(chat_id, f, caption="🎵 **Audio Extracted Successfully**")
            finally:
                if os.path.exists(result): os.remove(result)

    except Exception as e:
        print(f" [ERROR] Handler Exception: {e}")

# --- 7. SYSTEM MONITOR ---
if __name__ == "__main__":
    Thread(target=run_flask).start()
    
    while True:
        try:
            if not CURRENT_PROXY:
                initialize_network()
            
            print(" [SYSTEM] Monitoring for requests...")
            bot.infinity_polling(timeout=60, long_polling_timeout=30)
            
        except Exception as e:
            print(f" [WARNING] Connection Reset: {e}")
            CURRENT_PROXY = None 
            time.sleep(2)
