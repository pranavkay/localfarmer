from gtts import gTTS
import io

class TTSService:
    @staticmethod
    async def generate_audio(text: str, lang: str = 'en') -> bytes:
        """
        Generates MP3 audio bytes from text using Google TTS (gTTS).
        """
        try:
            # Using gTTS for hackathon speed (no complex GCP Service Account needed)
            # In production, use google-cloud-texttospeech
            tts = gTTS(text=text, lang=lang, slow=False)
            
            fp = io.BytesIO()
            tts.write_to_fp(fp)
            fp.seek(0)
            
            return fp.getvalue()
        except Exception as e:
            print(f"TTS Error: {e}")
            return None
