import os
import logging
import telebot
from telebot import types
import requests
import yt_dlp
import re
from PIL import Image
import io

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Конфигурация
BOT_TOKEN = "YOUR_BOT_TOKEN"
CHANNEL_USERNAME = "YOUR_CHANNEL_USERNAME"  # Канал для подписки
ADMIN_CHAT_ID = YOUR_ID  # ID администратора

# Инициализация бота
bot = telebot.TeleBot(BOT_TOKEN)

# Поддерживаемые платформы
SUPPORTED_PLATFORMS = {
    'instagram': ['instagram.com'],
    'tiktok': ['tiktok.com', 'vm.tiktok.com'],
    'youtube': ['youtube.com', 'youtu.be'],
    'pinterest': ['pinterest.com', 'pin.it']
}

# Тексты на разных языках
TEXTS = {
    'ru': {
        'welcome': "Привет! 👋\n\nЯ помогаю скачивать видео и фото из Instagram, TikTok, YouTube и Pinterest — без водяных знаков и в лучшем качестве!\n\nПросто отправь ссылку — и получи видео за пару секунд.\n\nБот работает без рекламы.",
        'not_subscribed': "📢 Чтобы использовать бота, необходимо подписаться на наш канал!\n\nПожалуйста, подпишитесь на канал ниже, а затем нажмите кнопку 'Проверить подписку' ✅",
        'subscribed_success': "✅ Отлично! Теперь вы можете использовать бота. Отправьте мне ссылку на видео или фото.",
        'still_not_subscribed': "❌ Вы еще не подписались на канал. Пожалуйста, подпишитесь и нажмите 'Проверить подписку' снова.",
        'processing': "⏳ Обрабатываю вашу ссылку...",
        'invalid_url': "❌ Пожалуйста, отправьте действительную ссылку из поддерживаемых платформ:\n- Instagram\n- TikTok\n- YouTube\n- Pinterest",
        'error': "❌ Произошла ошибка при обработке ссылки. Попробуйте еще раз.",
        'file_too_large': "❌ Файл слишком большой для отправки через Telegram.",
        'unsupported_platform': "❌ Эта платформа пока не поддерживается.",
        'start_command': "Отправьте мне ссылку на видео или фото для скачивания!",
        'language_selected': "Язык установлен: Русский 🇷🇺",
        'check_subscription': "✅ Проверить подписку"
    },
    'en': {
        'welcome': "Hello! 👋\n\nI help download videos and photos from Instagram, TikTok, YouTube and Pinterest — without watermarks and in the best quality!\n\nJust send me a link — and get the video in seconds.\n\nBot works without ads.",
        'not_subscribed': "📢 To use the bot, you need to subscribe to our channel!\n\nPlease subscribe to the channel below, then click the 'Check Subscription' button ✅",
        'subscribed_success': "✅ Great! Now you can use the bot. Send me a link to video or photo.",
        'still_not_subscribed': "❌ You haven't subscribed to the channel yet. Please subscribe and click 'Check Subscription' again.",
        'processing': "⏳ Processing your link...",
        'invalid_url': "❌ Please send a valid link from supported platforms:\n- Instagram\n- TikTok\n- YouTube\n- Pinterest",
        'error': "❌ An error occurred while processing the link. Please try again.",
        'file_too_large': "❌ File is too large for Telegram.",
        'unsupported_platform': "❌ This platform is not supported yet.",
        'start_command': "Send me a link to video or photo to download!",
        'language_selected': "Language set: English 🇺🇸",
        'check_subscription': "✅ Check Subscription"
    }
}

# Хранилище для языковых предпочтений пользователей
user_languages = {}

def get_user_language(user_id):
    return user_languages.get(user_id, 'ru')

def check_subscription(user_id):
    """Проверка подписки пользователя на канал"""
    try:
        chat_member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        logger.info(f"User {user_id} status: {chat_member.status}")
        return chat_member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logger.error(f"Error checking subscription for user {user_id}: {e}")
        return False

def create_subscription_keyboard(lang):
    """Создание клавиатуры для подписки"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(
        types.InlineKeyboardButton("📢 Подписаться на канал", url=f"https://t.me/InGamesKl3vr")
    )
    keyboard.row(
        types.InlineKeyboardButton(TEXTS[lang]['check_subscription'], callback_data="check_sub")
    )
    return keyboard

def create_language_keyboard():
    """Создание клавиатуры для выбора языка"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru"),
        types.InlineKeyboardButton("🇺🇸 English", callback_data="lang_en")
    )
    return keyboard

def create_group_invite_keyboard():
    """Создание кнопки для добавления в группу"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("Добавить в группу", url=f"https://t.me/{bot.get_me().username}?startgroup=true"))
    return keyboard

def detect_platform(url):
    """Определение платформы по URL"""
    for platform, domains in SUPPORTED_PLATFORMS.items():
        for domain in domains:
            if domain in url.lower():
                return platform
    return None

def download_media(url, platform):
    """Скачивание медиа с разных платформ"""
    try:
        ydl_opts = {
            'outtmpl': 'downloads/%(title)s.%(ext)s',
            'quiet': True,
        }
        
        # Специальные настройки для разных платформ
        if platform == 'tiktok':
            ydl_opts['format'] = 'best'
        elif platform == 'youtube':
            ydl_opts['format'] = 'best[height<=720]'
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            return filename, None
            
    except Exception as e:
        logger.error(f"Download error for {platform}: {e}")
        return None, str(e)

@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = message.from_user.id
    lang = get_user_language(user_id)
    
    logger.info(f"User {user_id} started the bot")
    
    # Проверка подписки
    if not check_subscription(user_id):
        bot.send_message(
            message.chat.id, 
            TEXTS[lang]['not_subscribed'],
            reply_markup=create_subscription_keyboard(lang)
        )
        return
    
    # Если подписан - показываем приветствие
    bot.send_message(
        message.chat.id,
        TEXTS[lang]['welcome'],
        reply_markup=create_group_invite_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_subscription_callback(call):
    """Обработка проверки подписки"""
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    
    if check_subscription(user_id):
        bot.edit_message_text(
            TEXTS[lang]['subscribed_success'],
            call.message.chat.id,
            call.message.message_id
        )
        # Отправляем приветственное сообщение
        bot.send_message(
            call.message.chat.id,
            TEXTS[lang]['welcome'],
            reply_markup=create_group_invite_keyboard()
        )
    else:
        bot.answer_callback_query(call.id, TEXTS[lang]['still_not_subscribed'], show_alert=True)

@bot.message_handler(commands=['language'])
def language_command(message):
    """Команда для смены языка"""
    bot.send_message(
        message.chat.id,
        "Выберите язык / Choose language:",
        reply_markup=create_language_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith('lang_'))
def language_callback(call):
    """Обработка выбора языка"""
    user_id = call.from_user.id
    language = call.data.split('_')[1]
    
    user_languages[user_id] = language
    bot.answer_callback_query(call.id, TEXTS[language]['language_selected'])
    bot.edit_message_text(
        TEXTS[language]['language_selected'],
        call.message.chat.id,
        call.message.message_id
    )

@bot.message_handler(content_types=['text'])
def handle_text(message):
    user_id = message.from_user.id
    lang = get_user_language(user_id)
    
    # Проверка подписки
    if not check_subscription(user_id):
        bot.send_message(
            message.chat.id, 
            TEXTS[lang]['not_subscribed'],
            reply_markup=create_subscription_keyboard(lang)
        )
        return
    
    text = message.text.strip()
    
    # Проверка на URL
    url_pattern = re.compile(r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+')
    if not url_pattern.match(text):
        bot.send_message(message.chat.id, TEXTS[lang]['invalid_url'])
        return
    
    # Определение платформы
    platform = detect_platform(text)
    if not platform:
        bot.send_message(message.chat.id, TEXTS[lang]['unsupported_platform'])
        return
    
    # Отправка сообщения о обработке
    processing_msg = bot.send_message(message.chat.id, TEXTS[lang]['processing'])
    
    try:
        # Скачивание медиа
        file_path, error = download_media(text, platform)
        
        if error:
            bot.edit_message_text(
                TEXTS[lang]['error'] + f"\n\nError: {error}",
                message.chat.id,
                processing_msg.message_id
            )
            return
        
        # Отправка файла пользователю
        if file_path and os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            
            if file_size > 50 * 1024 * 1024:  # 50MB лимит Telegram
                bot.edit_message_text(
                    TEXTS[lang]['file_too_large'],
                    message.chat.id,
                    processing_msg.message_id
                )
            else:
                with open(file_path, 'rb') as file:
                    if file_path.lower().endswith(('.mp4', '.avi', '.mov', '.mkv', '.webm')):
                        bot.send_video(message.chat.id, file, supports_streaming=True)
                    elif file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                        bot.send_photo(message.chat.id, file)
                    else:
                        bot.send_document(message.chat.id, file)
                
                # Удаление временного файла
                try:
                    os.remove(file_path)
                except:
                    pass
                bot.delete_message(message.chat.id, processing_msg.message_id)
        
    except Exception as e:
        logger.error(f"Error in handle_text: {e}")
        bot.edit_message_text(
            TEXTS[lang]['error'],
            message.chat.id,
            processing_msg.message_id
        )

# Обработчик для новых участников в группах
@bot.message_handler(content_types=['new_chat_members'])
def new_chat_member(message):
    for new_member in message.new_chat_members:
        if new_member.id == bot.get_me().id:
            bot.send_message(
                message.chat.id,
                "Спасибо за добавление в группу! 🎉\n\n"
                "Я могу скачивать видео и фото из:\n"
                "• Instagram\n• TikTok\n• YouTube\n• Pinterest\n\n"
                "Просто отправьте ссылку в чат!",
                reply_markup=create_group_invite_keyboard()
            )

# Создание папки для загрузок
if not os.path.exists('downloads'):
    os.makedirs('downloads')

if __name__ == "__main__":
    logger.info("Bot started successfully!")
    logger.info(f"Bot username: @{bot.get_me().username}")
    logger.info(f"Channel to check: {CHANNEL_USERNAME}")
    
    try:
        bot.infinity_polling()
    except Exception as e:
        logger.error(f"Bot error: {e}")