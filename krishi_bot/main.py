import logging
import io
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from core.config import TELEGRAM_BOT_TOKEN
from services.maps_service import MapsService
from services.gemini_service import GeminiService
from services.market_service import MarketService
from services.scheme_service import SchemeService
from services.weather_service import WeatherService
from services.tts_service import TTSService

# Initialize Services
gemini_service = GeminiService()
market_service = MarketService()
scheme_service = SchemeService()
weather_service = WeatherService()
tts_service = TTSService()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# State Management
USER_DATA = {}
STATES = {
    'SELECT_LANG': 0,
    'ASK_NAME': 1,
    'ASK_LOCATION': 2,
    'ASK_CROP': 3,
    'READY': 4
}

# Language Config
LANGUAGES = {
    'en': "English",
    'hi': "Hindi",
    'kn': "Kannada",
    'te': "Telugu"
}

# Global 'Share GPS' button definition helper
location_keyboard = KeyboardButton(text="📍 Share GPS", request_location=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    # Reset State
    USER_DATA[chat_id] = {'state': STATES['SELECT_LANG']}
    
    # Language Keyboard
    keyboard = [
        [InlineKeyboardButton("English 🇬🇧", callback_data='en'), InlineKeyboardButton("हिन्दी 🇮🇳", callback_data='hi')],
        [InlineKeyboardButton("Kannada 🥥", callback_data='kn'), InlineKeyboardButton("Telugu 🌶️", callback_data='te')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await context.bot.send_message(
        chat_id=chat_id,
        text=f"Namaste {user.first_name}! 🙏\nPlease select your language:",
        reply_markup=reply_markup
    )

async def send_voice_question(chat_id, text, lang, context):
    """Helper to send text and accompanying voice note"""
    # Send Text
    await context.bot.send_message(chat_id=chat_id, text=text)
    
    # Check Voice Flag (Default True)
    if USER_DATA.get(chat_id, {}).get('voice_enabled', True):
        # Send Voice (Truncate text for TTS)
        # Simple cleanup: Remove markdown and specific emojis that sound bad
        tts_text = text.replace('*', '').replace('📍', '').replace('🤖', '').replace('🌸', '').replace('🌾', '')
        tts_text = tts_text[:500] 
        
        audio = await TTSService.generate_audio(tts_text, lang)
        if audio:
            await context.bot.send_voice(chat_id=chat_id, voice=audio)

async def change_language_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    
    # Reuse language keyboard
    keyboard = [
        [InlineKeyboardButton("English 🇬🇧", callback_data='en'), InlineKeyboardButton("हिन्दी 🇮🇳", callback_data='hi')],
        [InlineKeyboardButton("Kannada 🥥", callback_data='kn'), InlineKeyboardButton("Telugu 🌶️", callback_data='te')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text("🌐 Choose your language:", reply_markup=reply_markup)

async def toggle_voice_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    
    # Toggle logic
    current_status = USER_DATA.get(chat_id, {}).get('voice_enabled', True)
    new_status = not current_status
    
    USER_DATA[chat_id] = USER_DATA.get(chat_id, {})
    USER_DATA[chat_id]['voice_enabled'] = new_status
    
    status_text = "ON 🔊" if new_status else "OFF 🔇"
    await update.message.reply_text(f"Audio Assistant is now **{status_text}**.", parse_mode="Markdown")

# ... (Existing handlers) ...



async def handle_language_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    lang = query.data
    chat_id = query.message.chat_id
    
    # Save Language
    USER_DATA[chat_id]['lang'] = lang
    USER_DATA[chat_id]['state'] = STATES['ASK_NAME']
    
    await query.edit_message_text(text=f"Selected: {LANGUAGES[lang]}")
    
    # Ask Name
    question = "I'm BloomBot, your AI farming companion. 🤖 May I know your name?"
    if lang == 'hi': question = "मैं ब्लूमबॉट हूं, आपका एआई खेती साथी। क्या मैं आपका नाम जान सकता हूँ?"
    elif lang == 'kn': question = "ನಾನು ಬ್ಲೂಮ್‌ಬಾಟ್, ನಿಮ್ಮ ಕೃಷಿ ಸಂಗಾತಿ. ನಿಮ್ಮ ಹೆಸರೇನು?"
    elif lang == 'te': question = "నేను బ్లూమ్‌బాట్, మీ వ్యవసాయ సహచరుడిని. మీ పేరు ఏమిటి?"
    
    await send_voice_question(chat_id, question, lang, context)

async def handle_voice_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    
    # Download Voice
    voice_file = await update.message.voice.get_file()
    voice_stream = io.BytesIO()
    await voice_file.download_to_memory(out=voice_stream)
    voice_bytes = voice_stream.getvalue()
    
    # Transcribe
    await update.message.reply_text("🎧 Listening...")
    lang = USER_DATA.get(chat_id, {}).get('lang', 'en')
    text_content = await gemini_service.transcribe_audio(voice_bytes, mime_type="audio/ogg", language_code=lang)
    
    if not text_content:
        await update.message.reply_text("Sorry, I could not hear you clearly. Please try again.")
        return

    await update.message.reply_text(f"🗣️ You said: *{text_content}*", parse_mode="Markdown")
    
    # Pass to Text Handler logic to process the content
    update.message.text = text_content
    await handle_text_input(update, context)

async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = update.message.text
    data = USER_DATA.get(chat_id, {})
    state = data.get('state')
    lang = data.get('lang', 'en')
    
    if state == STATES['ASK_NAME']:
        data['name'] = text
        data['state'] = STATES['ASK_LOCATION']
        
        # Ask Location
        q = "Great to meet you! 🤝 To help you best, I need to visit your farm virtually. Could you share your GPS location?"
        if lang == 'hi': q = "मिलकर अच्छा लगा! आपकी मदद करने के लिए, मुझे आपके खेत की लोकेशन चाहिए।"
        elif lang == 'kn': q = "ಭೇಟಿಯಾಗಿದ್ದು ಸಂತೋಷ! ನಿಮಗೆ ಸಹಾಯ ಮಾಡಲು, ನಿಮ್ಮ ಜಮೀನಿನ ಸ್ಥಳವನ್ನು ಹಂಚಿಕೊಳ್ಳಿ."
        elif lang == 'te': q = "మిమ్మల్ని కలవడము ఆనందంగా ఉంది! సహాయం చేయడానికి, దయచేసి మీ పొలం లొకేషన్ షేర్ చేయండి."
        
        markup = ReplyKeyboardMarkup([[location_keyboard]], one_time_keyboard=True, resize_keyboard=True)
        
        await send_voice_question(chat_id, q, lang, context)
        await context.bot.send_message(chat_id=chat_id, text="👇 Or click button", reply_markup=markup)

    elif state == STATES['ASK_LOCATION']:
        # Check for Google Maps Link
        import re
        maps_pattern = r'google\.com/maps|maps\.app\.goo\.gl'
        
        if re.search(maps_pattern, text):
            lat, lon = 12.9716, 77.5946 # Default/Demo
            USER_DATA[chat_id]['lat'] = lat
            USER_DATA[chat_id]['lon'] = lon
            USER_DATA[chat_id]['location_text'] = "Shared via Link"
            USER_DATA[chat_id]['state'] = STATES['ASK_CROP']
            
            await context.bot.send_message(chat_id=chat_id, text="📍 Link received! Pinpointing your farm...")
            
            map_url = MapsService.get_satellite_image_url(lat, lon)
            
            map_caption = "We found your farm! 🛰️"
            if lang == 'hi': map_caption = "हमें आपका खेत मिल गया! 🛰️"
            elif lang == 'kn': map_caption = "ನಿಮ್ಮ ಜಮೀನು ಸಿಕ್ಕಿತು! 🛰️"
            elif lang == 'te': map_caption = "మీ పొలం దొరికింది! 🛰️"
            await context.bot.send_photo(chat_id=chat_id, photo=map_url, caption=map_caption)
            
            weather_data = WeatherService.get_weather_report(lat, lon)
            
            # Localize Weather Message
            w_header = "Forecast for your farm"
            w_up = "Upcoming"
            if lang == 'hi':
                w_header = "आपके खेत का मौसम"
                w_up = "आगामी"
            elif lang == 'kn':
                w_header = "ನಿಮ್ಮ ಜಮೀನಿನ ಹವಾಮಾನ"
                w_up = "ಮುಂಬರುವ"
            elif lang == 'te':
                w_header = "మీ పొలం వಾತಾವರಣం"
                w_up = "రాబోయే"

            weather_msg = f"🌦️ **{w_header}**:\n{weather_data['current']}\n\n📅 **{w_up}**:\n{weather_data['forecast']}"
            await send_voice_question(chat_id, weather_msg, lang, context)
            
            q = "Wonderful! What beautiful flowers or crops are you growing this season? 🌸"
            if lang == 'hi': q = "बढ़िया! आप इस मौसम में कौन से फूल या फसल उगा रहे हैं?"
            elif lang == 'kn': q = "ಅದ್ಭುತ! ಈ ಋತುವಿನಲ್ಲಿ ನೀವು ಯಾವ ಹೂವುಗಳನ್ನು ಬೆಳೆಯುತ್ತಿದ್ದೀರಿ?"
            elif lang == 'te': q = "అದ್ಭುతం! ఈ సీజన్‌లో మీరు ఏ పూల పంటలు ಪಂಡಿస్తున్నారు?"
            await send_voice_question(chat_id, q, lang, context)
            return

        # If text is provided instead of location pin
        data['location_text'] = text
        data['state'] = STATES['ASK_CROP']
        
        # Assume lat/lon is missing if text is used, maybe geocode later. 
        # For now, we skip weather magic if no lat/lon, or use default.
        
        q = "Wonderful! What beautiful flowers or crops are you growing this season? 🌸"
        if lang == 'hi': q = "बढ़िया! आप इस मौसम में कौन से फूल या फसल उगा रहे हैं?"
        elif lang == 'kn': q = "ಅದ್ಭುತ! ಈ ಋತುವಿನಲ್ಲಿ ನೀವು ಯಾವ ಹೂವುಗಳನ್ನು ಬೆಳೆಯುತ್ತಿದ್ದೀರಿ?"
        elif lang == 'te': q = "అದ್ಭುతం! ಈ సీజన్‌లో ನೀವು ఏ పూల పంటలు పಂಡಿస్తున్నారు?"
        await send_voice_question(chat_id, q, lang, context)
        
    elif state == STATES['ASK_CROP']:
        data['crop'] = text
        data['state'] = STATES['READY']
        
        # 1. Scheme Magic (Immediate Subsidy Info)
        lat = data.get('lat', 12.9716)
        lon = data.get('lon', 77.5946)
        
        await context.bot.send_message(chat_id=chat_id, text="🌾 Setting up your farm profile...")
        
        schemes = await scheme_service.get_matching_schemes(text, (lat, lon), lang=lang)
        
        scheme_msg = f"Here are some subsidies for {text}:\n\n{schemes}"
        if lang == 'hi': scheme_msg = f"यहाँ {text} के लिए कुछ सब्सिडी दी गई हैं:\n\n{schemes}"
        elif lang == 'kn': scheme_msg = f"ಇಲ್ಲಿ {text} ಗಾಗಿ ಕೆಲವು ಸಬ್ಸಿಡಿಗಳಿವೆ:\n\n{schemes}"
        elif lang == 'te': scheme_msg = f"ఇక్కడ {text} కోసం కొన్ని సబ్సిడీలు ఉన్నాయి:\n\n{schemes}"
        
        await send_voice_question(chat_id, scheme_msg, lang, context)
        
        # 2. Final Welcome
        msg = f"Setup Complete! Welcome {data.get('name', 'farmer')}."
        if lang == 'hi': msg = f"सेटअप पूरा हुआ! स्वागत है {data.get('name', 'किसान')}।"
        elif lang == 'kn': msg = f"ಸೆಟಪ್ ಪೂರ್ಣಗೊಂಡಿದೆ! ಸ್ವಾಗತ {data.get('name', 'ರೈತ')}।"
        elif lang == 'te': msg = f"సెటಪ್ పూర్తయింది! స్వాగతం {data.get('name', 'రైతు')}।"
        
        await send_voice_question(chat_id, msg, lang, context)
        await update.message.reply_text("Type /daily for updates.")

async def handle_location_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    
    data = USER_DATA.get(chat_id, {})
    state = data.get('state')
    lang = data.get('lang', 'en')

    if state != STATES['ASK_LOCATION']:
        await context.bot.send_message(chat_id=chat_id, text="Please use /start to begin setup.")
        return

    lat = update.message.location.latitude
    lon = update.message.location.longitude
    
    # Save & Move to next
    USER_DATA[chat_id]['lat'] = lat
    USER_DATA[chat_id]['lon'] = lon
    USER_DATA[chat_id]['location_text'] = "Shared Location"
    USER_DATA[chat_id]['state'] = STATES['ASK_CROP']
    
    # 1. Satellite Magic
    map_url = MapsService.get_satellite_image_url(lat, lon)
    
    map_caption = "We found your farm! 🛰️"
    if lang == 'hi': map_caption = "हमें आपका खेत मिल गया! 🛰️"
    elif lang == 'kn': map_caption = "ನಿಮ್ಮ ಜಮೀನು ಸಿಕ್ಕಿತು! 🛰️"
    elif lang == 'te': map_caption = "మీ పొలం దొరికింది! 🛰️"
    
    await context.bot.send_photo(chat_id=chat_id, photo=map_url, caption=map_caption)
    
    # 2. Weather Magic (Immediate Forecast)
    # Using the updated WeatherService method
    weather_data = WeatherService.get_weather_report(lat, lon)
    
    # Localize Weather Message
    w_header = "Forecast for your farm"
    w_up = "Upcoming"
    if lang == 'hi':
        w_header = "आपके खेत का मौसम"
        w_up = "आगामी"
    elif lang == 'kn':
        w_header = "ನಿಮ್ಮ ಜಮೀನಿನ ಹವಾಮಾನ"
        w_up = "ಮುಂಬರುವ"
    elif lang == 'te':
        w_header = "మీ పొలం వాతావరణం"
        w_up = "రాబోయే"

    weather_msg = f"🌦️ **{w_header}**:\n{weather_data['current']}\n\n📅 **{w_up}**:\n{weather_data['forecast']}"
    
    await send_voice_question(chat_id, weather_msg, lang, context)
    
    # Ask Crop
    q = "Wonderful! What beautiful flowers or crops are you growing this season? 🌸"
    if lang == 'hi': q = "बढ़िया! आप इस मौसम में कौन से फूल या फसल उगा रहे हैं?"
    elif lang == 'kn': q = "ಅದ್ಭುತ! ಈ ಋತುವಿನಲ್ಲಿ ನೀವು ಯಾವ ಹೂವುಗಳನ್ನು ಬೆಳೆಯುತ್ತಿದ್ದೀರಿ?"
    elif lang == 'te': q = "అద్భుతం! ఈ సీజన్‌లో మీరు ఏ పూల పంటలు పండిస్తున్నారు?"
    await send_voice_question(chat_id, q, lang, context)

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat_id = update.effective_chat.id
    lang = USER_DATA.get(chat_id, {}).get('lang', 'en')
    
    # Get photo
    photo_file = await update.message.photo[-1].get_file()
    image_stream = io.BytesIO()
    await photo_file.download_to_memory(out=image_stream)
    image_bytes = image_stream.getvalue()
    
    await update.message.reply_text("🔎 **Active Eyes System**: Analyzing image...")
    
    # Analyze
    analysis_result = await gemini_service.analyze_image(image_bytes)
    
    # Send Result (Audio + Text)
    await send_voice_question(chat_id, analysis_result, lang, context)

async def schemes_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_data = USER_DATA.get(chat_id, {})
    user_crop = user_data.get('crop', 'Flowers')
    lang = user_data.get('lang', 'en')
    
    msg = f"🏛️ Finding government schemes for **{user_crop}** farmers..."
    if lang == 'hi': msg = f"🏛️ **{user_crop}** किसानों के लिए सरकारी योजनाएं ढूंढी जा रही हैं..."
    elif lang == 'kn': msg = f"🏛️ **{user_crop}** ರೈತರಿಗಾಗಿ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ಹುಡುಕಲಾಗುತ್ತಿದೆ..."
    elif lang == 'te': msg = f"🏛️ **{user_crop}** రైతుల కోసం ప్రభుత్వ పథకాలను వెతుకుతోంది..."
    
    await update.message.reply_text(msg)
    
    lat = user_data.get('lat', 12.9716) 
    lon = user_data.get('lon', 77.5946) 

    match_text = await scheme_service.get_matching_schemes(user_crop, (lat, lon))
    
    await send_voice_question(chat_id, match_text, lang, context)

async def daily_briefing(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_data = USER_DATA.get(chat_id, {})
    user_crop = user_data.get('crop', 'Flowers')
    lang = user_data.get('lang', 'en')
    loc = user_data.get('location_text', 'India')
    
    # Use saved location if available, otherwise default
    lat = user_data.get('lat', 12.9716)
    lon = user_data.get('lon', 77.5946)
    
    msg = "🌅 **Good Morning!** Preparing your daily farm digest..."
    if lang == 'hi': msg = "🌅 **सुप्रभात!** आपकी दैनिक कृषि डायरी तैयार की जा रही है..."
    elif lang == 'kn': msg = "🌅 **ಶುಭೋದಯ!** ನಿಮ್ಮ ದೈನಂದಿನ ಕೃಷಿ ವರದಿಯನ್ನು ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ..."
    elif lang == 'te': msg = "🌅 **శుభోదయం!** మీ రోజువారీ వ్యవసాయ నివేదిక సిద్ధం చేయబడుతోంది..."
    
    await update.message.reply_text(msg)
    
    # 1. Gather Intelligence
    weather_data = WeatherService.get_weather_report(lat, lon)
    weather_str = weather_data['current']
    market = await market_service.get_market_update(user_crop, lang=lang) # Pass lang
    news = await gemini_service.generate_farming_news(loc, user_crop, LANGUAGES[lang])
    
    # 2. Text Summary
    summary_msg = f"""
    🗓️ **Daily Update**
    
    🌤️ **Weather**: {weather_str}
    
    {market}
    
    📰 **Headlines**:
    {news}
    
    🎙️ *Listen to the full update below:*
    """
    await update.message.reply_text(summary_msg, parse_mode="Markdown")

    # 3. Generate Audio Script
    prompt = f"""
    Create a 'Good Morning' briefing for a {user_crop} farmer.
    Language: {LANGUAGES[lang]}.
    
    Data:
    - Weather: {weather_str}
    - News: {news}
    
    Script (Friendly, warm, under 50 words).
    IMPORTANT: Write the script IN THE TARGET LANGUAGE ({LANGUAGES[lang]}) using that language's script (e.g., Devanagari for Hindi).
    """
    
    script = f"Namaste! Here is your update. Weather: {weather_str}. Please check the text for details." 
    try:
        generated = await gemini_service.model.generate_content(prompt).text
        if generated: script = generated
    except Exception as e:
        print(f"Script Error: {e}")
        
    # 4. Send Audio
    audio_bytes = await TTSService.generate_audio(script.replace('*',''), lang)
    if audio_bytes:
        await context.bot.send_voice(chat_id=chat_id, voice=audio_bytes, caption="📢 Farm Update")

async def breaking_news_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_data = USER_DATA.get(chat_id, {})
    lang = user_data.get('lang', 'en')
    
    # Alert Content
    alert_text = "🚨 **BREAKING NEWS** 🚨\n\nNew 90% Subsidy announced for Solar Water Pumps! Apply before Feb 20th."
    if lang == 'hi':
        alert_text = "🚨 **ब्रेकिंग न्यूज़** 🚨\n\nसौर जल पंपों के लिए 90% सब्सिडी की घोषणा! 20 फरवरी से पहले आवेदन करें।"
    elif lang == 'kn':
        alert_text = "🚨 **ತಾಜಾ ಸುದ್ದಿ** 🚨\n\nಸೌರ ನೀರಿನ ಪಂಪ್‌ಗಳಿಗೆ 90% ಸಬ್ಸಿಡಿ ಪ್ರಕಟಿಸಲಾಗಿದೆ! ಫೆಬ್ರವರಿ 20 ರ ಮೊದಲು ಅರ್ಜಿ ಸಲ್ಲಿಸಿ."
    elif lang == 'te':
        alert_text = "🚨 **తాజా వార్తలు** 🚨\n\nసోలార్ వాటర్ పంపులకు 90% సబ్సిడీ ప్రకటించారు! ఫిబ్రవరి 20 లోపు దరఖాస్తు చేసుకోండి."
        
    await send_voice_question(chat_id, alert_text, lang, context)

async def cctv_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    lang = USER_DATA.get(chat_id, {}).get('lang', 'en')
    
    await update.message.reply_text("🔄 Connecting to Farm Cam Sector B...")
    
    # Load Dummy Image
    try:
        with open('krishi_bot/data/cctv_image.jpg', 'rb') as f:
            image_bytes = f.read()
            
        await context.bot.send_photo(
            chat_id=chat_id, 
            photo=image_bytes, 
            caption="🎥 **Live Feed: Section B (Polyhouse 1)**"
        )
        
        await update.message.reply_text("🔎 **Active Eyes System**: Analyzing feed for anomalies...")
        
        # Analyze
        analysis_result = await gemini_service.analyze_image(image_bytes)
        
        # Send Result
        await send_voice_question(chat_id, analysis_result, lang, context)
        
    except FileNotFoundError:
        await update.message.reply_text("⚠️ CCTV Feed Offline (Demo Image Missing).")

if __name__ == '__main__':
    if not TELEGRAM_BOT_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN not found. Please set it in .env")
        exit(1)
        
    application = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('language', change_language_command))
    application.add_handler(CommandHandler('voice', toggle_voice_command))
    application.add_handler(CommandHandler('breaking', breaking_news_command))
    application.add_handler(CommandHandler('cctv', cctv_command)) # New
    
    application.add_handler(CallbackQueryHandler(handle_language_select))
    application.add_handler(MessageHandler(filters.VOICE, handle_voice_message))
    application.add_handler(MessageHandler(filters.LOCATION, handle_location_input))
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_text_input))
    
    application.add_handler(CommandHandler('schemes', schemes_command))
    application.add_handler(CommandHandler('daily', daily_briefing))
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    
    print("🤖 Krishi Bot Multilingual is active...")
    application.run_polling()
