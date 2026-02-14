import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Google Gemini
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# Model Configuration
# Toggle this to 'models/gemini-3.0-pro' (or available generic) for the final build
# Start with 'models/gemini-1.5-flash' for speed/testing
# GEMINI_MODEL_NAME = "models/gemini-1.5-flash"
GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL_NAME", "models/gemini-1.5-flash") 

# Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Google Maps (for Satellite view)
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

print(f"🚀 Krishi Bot initialized with Model: {GEMINI_MODEL_NAME}")
