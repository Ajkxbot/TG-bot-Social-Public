import telebot
import time
import os
import uuid
import re
from flask import Flask
from threading import Thread
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import yt_dlp

# --- 1. KEEP-ALIVE SERVER (Replit ko jagaye rakhne ke liye) ---
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is Alive on Replit! 🟢"

def run_flask():
    # Replit 0.0.0.0 par chalta hai
    app.run(host='0.0.0.0', port=8080)

# --- 2. CONFIG ---
API_TOKEN = "8481534837:AAH89MQlZhTO9DlLUlfqbv7ulIPxJMQdXYg"
bot = telebot.TeleBot(API_TOKEN)

# --- 3. SESSION MANAGER ---
URL_STORE = {}
def save_session(url):
    session_id = str(uuid.uuid4())[:8]
    URL_STORE[session_id] = url
    return session_id
def get_session(session_id):
    return URL_STORE.get(session_id)

# --- 4. MEDIA ENGINE (Replit Version) ---
def process_media_request(url, action):
    filename = f"media_{uuid.uuid4()}"
    # Replit root folder check
    cookie_path = 'cookies.txt'
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'outtmpl': f'{filename}.%(ext)s', # Replit par direct root mein save karein
        'cookiefile': cookie_path,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }

    print(f" [ENGINE] Processing: {url}")

    try:
        if action == 'vid':
            ydl_opts['format'] = 'best'
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                return ydl.prepare_filename(info), "file"

        if action == 'aud':
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3'}]
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
                return f"{filename}.mp3", "file"
        
        if action in ['img', 'cap']:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if action == 'cap': return info.get('title') or info.get('description'), "text"
                if action == 'img': return info.get('thumbnail'), "url"

    except Exception as e:
        return None, str(e)
    
    return None, "Error"

# --- 5. HANDLERS ---
@bot.message_handler(commands=['start'])
def start(m):
    bot.reply_to(m, "👋 **Replit Bot Online!**\nSend Link.")

@bot.message_handler(func=lambda m: True)
def handle_link(m):
    url_match = re.search(r'(https?://[^\s]+)', m.text)
    if not url_match: return
    url = url_match.group(0)
    
    if not any(x in url for x in ["tiktok", "instagram", "reel", "short"]): return

    session_id = save_session(url)
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🎥 Video", callback_data=f"vid|{session_id}"),
        InlineKeyboardButton("🎵 Audio", callback_data=f"aud|{session_id}"),
        InlineKeyboardButton("🖼️ Thumb", callback_data=f"img|{session_id}"),
        InlineKeyboardButton("📝 Caption", callback_data=f"cap|{session_id}")
    )
    bot.reply_to(m, "⚙️ **Select:**", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: True)
def callback(c):
    try:
        action, session_id = c.data.split("|")
        url = get_session(session_id)
        if not url: return

        bot.answer_callback_query(c.id, "Working...")
        
        if action == 'vid': bot.send_chat_action(c.message.chat.id, 'upload_video')
        elif action == 'aud': bot.send_chat_action(c.message.chat.id, 'upload_voice')
        
        result, type_ = process_media_request(url, action)
        chat_id = c.message.chat.id
        
        if not result:
            bot.send_message(chat_id, f"Error: {type_}")
            return

        if type_ == "text": bot.send_message(chat_id, result)
        elif type_ == "url": bot.send_photo(chat_id, result)
        elif type_ == "file":
            try:
                with open(result, 'rb') as f:
                    if action == 'vid': bot.send_video(chat_id, f)
                    elif action == 'aud': bot.send_audio(chat_id, f)
            finally:
                if os.path.exists(result): os.remove(result)

    except Exception as e:
        print(f"Error: {e}")

# --- 6. RUNNER ---
if __name__ == "__main__":
    Thread(target=run_flask).start()
    bot.infinity_polling()
