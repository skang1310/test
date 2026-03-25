"""Text-to-Speech service for generating audio narration."""

import os
import uuid
from gtts import gTTS
from config.settings import settings


async def generate_tts(text: str, language: str = "ko", slow: bool = False) -> str:
    """Generate TTS audio from text and return the file path."""
    os.makedirs(settings.OUTPUT_DIR, exist_ok=True)

    filename = f"tts_{uuid.uuid4().hex[:8]}.mp3"
    output_path = os.path.join(settings.OUTPUT_DIR, filename)

    # Clean text for TTS (remove formatting markers)
    clean_text = text.replace("\n\n", ". ").replace("\n", " ").strip()

    tts = gTTS(text=clean_text, lang=language, slow=slow)
    tts.save(output_path)

    return output_path


async def get_audio_duration(audio_path: str) -> float:
    """Get the duration of an audio file in seconds."""
    try:
        from moviepy.editor import AudioFileClip
        clip = AudioFileClip(audio_path)
        duration = clip.duration
        clip.close()
        return duration
    except Exception:
        # Estimate based on file size (~16kbps for gTTS MP3)
        file_size = os.path.getsize(audio_path)
        return file_size / 2000  # rough estimate
