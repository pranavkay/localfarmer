from services.gemini_service import GeminiService

class MarketService:
    def __init__(self):
        self.gemini = GeminiService()

    async def get_market_update(self, crop: str, location_context: str = "local market", lang: str = 'en') -> str:
        """
        Uses Gemini to halluncinate (grounded if tool enabled) or estimate market trends.
        For Hackathon: We prompt Gemini to act as a Market Expert with Valentine's context.
        """
        prompt = f"""
        You are a Market Intelligence Expert for Floriculture in India.
        Date: February 14th (Valentine's Day Week).
        The user is growing '{crop}'.
        
        1. Give a realistic *estimated* market price range for {crop} today (in INR per bunch/kg).
           NOTE: Prices are currently HIGH due to Valentine's Day demand. (e.g., Red Roses ~₹400-600/bunch).
        2. Provide a 1-sentence market trend mentioning the "Valentine's Day rush".
        3. Keep it brief and encouraging.
        
        IMPORTANT: Your response must be in the target language script for language code '{lang}'.
        If lang is 'hi', use Devanagari. If 'kn', use Kannada script. If 'te', use Telugu script.
        
        Format:
        💰 **Market Rate**: [Price]
        📈 **Trend**: [Trend]
        """
        
        try:
            # We reuse the Gemini Service's model directly if accessible, or just use the generate method
            if self.gemini.model:
                response = self.gemini.model.generate_content(prompt)
                return response.text
            else:
                return f"💰 **Market Rate**: ₹450-600 per bunch\n📈 **Trend**: Peak demand due to Valentine's Day! 🌹"
        except Exception as e:
            return f"Could not fetch live prices. Estimated: ₹400+ (High Demand)."
