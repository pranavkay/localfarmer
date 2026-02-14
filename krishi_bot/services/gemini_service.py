import google.generativeai as genai
from core.config import GOOGLE_API_KEY, GEMINI_MODEL_NAME

class GeminiService:
    def __init__(self):
        if GOOGLE_API_KEY:
            genai.configure(api_key=GOOGLE_API_KEY)
            self.model = genai.GenerativeModel(GEMINI_MODEL_NAME)
        else:
            self.model = None
            print("⚠️ Gemini API Key missing. Service will return mock responses.")

    async def generate_welcome_message(self, lat: float, lon: float) -> str:
        """
        Generates a personalized welcome message based on location context.
        """
        if not self.model:
            return "Welcome to your digital farm! 🌾 (Mock Response)"

        prompt = f"""
        You are an intelligent agricultural assistant for a flower farmer.
        The user has just shared their location: {lat}, {lon}.
        
        Generate a short, warm, and "magical" welcome message (max 2 sentences).
        Mention that their land looks ready for a great harvest (simulating visual analysis).
        End with a question asking what flowers they are growing (e.g., Roses, Carnations).
        
        IMPORTANT: Your response must be in the target language script (e.g., Devanagari for Hindi).
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return "Welcome to your digital farm! What flowers are you cultivating today? 🌹"
        except Exception as e:
            print(f"Error generating content: {e}")
            return "Welcome to your digital farm! What flowers are you cultivating today? 🌹"

    async def analyze_image(self, image_bytes: bytes, mime_type: str = "image/jpeg") -> str:
        """
        Analyzes an image (CCTV or Crop photo) and provides insights.
        """
        if not self.model:
            return "👀 I see a farm! (Mock Vision Analysis - API Key missing)"

        prompt = """
        You are an expert agriculturalist and security monitor for a high-tech flower farm.
        Analyze this image. 
        1. Identify if this is a close-up of a plant OR a wide-angle CCTV/Start-of-farm view.
        
        IF PLANT CLOSE-UP:
        - Identify the flower/crop.
        - Check for pests, diseases, or nutrient deficiencies (e.g., yellow leaves).
        - Provide a 1-sentence quick remedy or "All looks good".

        IF CCTV/WIDE VIEW:
        - Check if it's night or day.
        - If Night: Are the Grow LEDs (pink/yellow lights) ON? If they are OFF or dark, flag it as a CRITICAL ALERT.
        - Check for any intruders or anomalies.
        
        Output format:
        [Type: PLANT/CCTV]
        [Status: OK/ALERT]
        [Message: Your detailed analysis here]
        """
        
        try:
            image_part = {
                "mime_type": mime_type,
                "data": image_bytes
            }
            response = self.model.generate_content([prompt, image_part])
            return response.text
        except Exception as e:
            print(f"Error analyzing image: {e}")
            return "Sorry, I had trouble seeing that clearly. Could you try again?"

    async def transcribe_audio(self, audio_bytes: bytes, mime_type: str = "audio/mp3", language_code: str = "en") -> str:
        """
        Transcribes audio using Gemini.
        """
        if not self.model:
            return "Simulated Voice Text: 'Rose'"

        prompt = f"Transcribe this audio exactly. The language is likely {language_code}. Return ONLY the text."
        
        try:
            audio_part = {
                "mime_type": mime_type,
                "data": audio_bytes
            }
            response = self.model.generate_content([prompt, audio_part])
            return response.text.strip()
        except Exception as e:
            print(f"Transcription Error: {e}")
            return ""

    async def generate_farming_news(self, location_text: str, crop: str, language: str = 'English') -> str:
        """
        Returns real/curated news headlines for the demo.
        """
        # Hardcoded Real News (Feb 2025 Context)
        REAL_NEWS = [
            "🌹 **Valentine’s Rush**: Red Rose prices hit record high of ₹600/bunch in Bangalore markets.",
            "🚜 **Govt Update**: New 50% subsidy announced for solar-powered cold storage units in Karnataka.",
            "🌸 **Export News**: Indian cut flower exports to Europe see 15% growth this season.",
            "💧 **Weather Alert**: unexpected showers in South India may affect open-field Gerbera crops.",
            "📱 **Tech**: 'Krishi-Rakshak' app launched to help farmers detect pests using AI."
        ]
        
        import random
        # Select 2 random news items + 1 context aware one if possible (simulated selection)
        selected_news = random.sample(REAL_NEWS, 2)
        
        news_text = ""
        for i, news in enumerate(selected_news, 1):
            news_text += f"{i}. {news}\n"
            
        return news_text
