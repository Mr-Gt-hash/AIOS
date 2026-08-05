"""
AIOS Voice Engine
Handles wake word detection, Whisper Speech-to-Text decoding, and Text-to-Speech synthesis parameters.
"""
from typing import Dict, Any
from shared.utils import get_logger

logger = get_logger("aios.voice.engine")

class VoiceEngine:
    def __init__(self, wake_word: str = "jarvis"):
        self.wake_word = wake_word.lower()

    def detect_wake_word(self, phrase: str) -> bool:
        """Verify if wake word is active in vocal stream."""
        is_active = self.wake_word in phrase.lower()
        if is_active:
            logger.info(f"VoiceEngine: Wake word detected in phrase: '{phrase}'")
        return is_active

    def speech_to_text_whisper(self, audio_bytes: bytes, language: str = "en") -> str:
        """Simulate Whisper audio decoding to support Hinglish, Hindi, and English text translations."""
        logger.info(f"VoiceEngine: Decoding {len(audio_bytes)} bytes of audio via Whisper (lang={language})")
        # In mock / simulation context, we assume raw payload returns string.
        # Fallback translates sample byte hashes.
        h = hash(audio_bytes) % 3
        if h == 0:
            return "Jarvis connect youtube channel and then schedule video upload"
        elif h == 1:
            return "Jarvis backup database then get sla metrics"
        else:
            return "Jarvis search web for machine learning strategy"

    def text_to_speech(self, text: str) -> Dict[str, Any]:
        """Synthesize output response to return mock audio playback parameters."""
        logger.info(f"VoiceEngine: Synthesizing output vocal readouts: '{text}'")
        words_count = len(text.split())
        estimated_duration_sec = max(1.5, words_count * 0.4)
        return {
            "text": text,
            "sample_rate_hz": 22050,
            "duration_seconds": round(estimated_duration_sec, 2),
            "voice_modulation": "premium_male_sci_fi",
            "audio_encoding": "mp3_base64_simulated",
            "payload_bytes_len": words_count * 1024
        }

# Singleton instance
voice_engine = VoiceEngine()
