import json
import os
from services.gemini_service import GeminiService

class SchemeService:
    def __init__(self):
        self.gemini = GeminiService()
        self.schemes = self._load_schemes()

    def _load_schemes(self):
        try:
            path = os.path.join(os.path.dirname(__file__), '../data/schemes.json')
            with open(path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading schemes: {e}")
            return []

    async def get_matching_schemes(self, crop: str, location: tuple, lang: str = 'en') -> str:
        """
        Uses Gemini to match user profile against the loaded schemes.
        """
        if not self.schemes:
            return "No schemes database found."

        schemes_text = json.dumps(self.schemes, indent=2)
        
        prompt = f"""
        You are a Government Scheme Advisor for Farmers.
        
        User Profile:
        - Crop: {crop}
        - Location Lat/Long: {location}
        
        Available Schemes (JSON):
        {schemes_text}
        
        Task:
        1. Select the Top 2-3 schemes that are most relevant to a {crop} farmer.
        2. Explain *why* they should apply.
        3. Format as a readable list with emojis.
        
        IMPORTANT: Your response must be in the target language script for language code '{lang}'.
        If lang is 'hi', use Devanagari. If 'kn', use Kannada script. If 'te', use Telugu script.
        
        Output Format:
        🏛️ **[Scheme Name]**
        💰 Benefit: [Benefit]
        ℹ️ Why: [Reason]
        """
        
        try:
            # We reuse the Gemini Service's model directly if accessible
            if self.gemini.model:
                response = self.gemini.model.generate_content(prompt)
                return response.text
            else:
                raise Exception("Model not initialized")
        except Exception as e:
            print(f"Scheme API Error: {e}")
            # Fallback: Return top 3 schemes from JSON directly
            fallback_schemes = self.schemes[:3]
            formatted = "⚠️ (Offline Mode) Here are popular schemes:\n\n"
            if lang == 'kn': formatted = "⚠️ (ಆಫ್‌ಲೈನ್ ಮೋಡ್) ಜನಪ್ರಿಯ ಯೋಜನೆಗಳು ಇಲ್ಲಿವೆ:\n\n"
            elif lang == 'hi': formatted = "⚠️ (ऑफ़लाइन मोड) यहाँ लोकप्रिय योजनाएँ हैं:\n\n"
            elif lang == 'te': formatted = "⚠️ (ఆఫ్‌లైన్ మోడ్) ఇక్కడ ప్రసిద్ధ పథకాలు ఉన్నాయి:\n\n"
            
            for s in fallback_schemes:
                # Note: Fallback content will still be English unless we manually translate the JSON
                formatted += f"🏛️ **{s['name']}**\n💰 {s.get('benefit', 'Subsidy available')}\n\n"
            return formatted
            for s in fallback_schemes:
                formatted += f"🏛️ **{s['name']}**\n💰 {s.get('benefit', 'Subsidy available')}\n\n"
            return formatted
