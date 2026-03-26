"""Text-to-Speech service for generating audio narration.

Supports:
1. Google TTS (online, high quality)
2. Offline fallback using wave module (generates spoken-pace silence with timing markers)
"""

import os
import uuid
import struct
import wave
import math
from config.settings import settings


async def generate_tts(text: str, language: str = "ko", slow: bool = False) -> str:
    """Generate TTS audio from text and return the file path."""
    os.makedirs(settings.OUTPUT_DIR, exist_ok=True)

    filename = f"tts_{uuid.uuid4().hex[:8]}"
    clean_text = text.replace("\n\n", ". ").replace("\n", " ").strip()

    # Try Google TTS first
    try:
        from gtts import gTTS
        output_path = os.path.join(settings.OUTPUT_DIR, filename + ".mp3")
        tts = gTTS(text=clean_text, lang=language, slow=slow)
        tts.save(output_path)
        return output_path
    except Exception:
        pass

    # Fallback: generate WAV with simple tone markers for each segment
    output_path = os.path.join(settings.OUTPUT_DIR, filename + ".wav")
    _generate_offline_audio(text, output_path)
    return output_path


def _generate_offline_audio(text: str, output_path: str):
    """Generate a WAV audio file with tones synced to text segments.

    Each text segment gets a short tone beep followed by silence
    timed to approximate natural reading speed (~4 chars/sec for Korean).
    """
    sample_rate = 44100
    segments = [s.strip() for s in text.split("\n") if s.strip()]
    if not segments:
        segments = [text]

    all_frames = bytearray()

    for i, segment in enumerate(segments):
        # Calculate reading time: ~4 Korean characters per second
        char_count = len(segment.replace(" ", ""))
        read_duration = max(1.0, char_count / 4.0)

        # Generate a short tone beep at start of each segment (200ms)
        beep_duration = 0.15
        beep_freq = 440 + (i % 5) * 80  # Vary pitch slightly per segment
        beep_frames = _generate_tone(beep_freq, beep_duration, sample_rate, volume=0.3)
        all_frames.extend(beep_frames)

        # Silence for the rest of reading duration
        silence_duration = max(0.3, read_duration - beep_duration)
        silence_frames = _generate_silence(silence_duration, sample_rate)
        all_frames.extend(silence_frames)

        # Small pause between segments
        pause_frames = _generate_silence(0.3, sample_rate)
        all_frames.extend(pause_frames)

    # Write WAV file
    with wave.open(output_path, "w") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)  # 16-bit
        wav.setframerate(sample_rate)
        wav.writeframes(bytes(all_frames))


def _generate_tone(freq: float, duration: float, sample_rate: int, volume: float = 0.5) -> bytes:
    """Generate a sine wave tone."""
    n_frames = int(sample_rate * duration)
    frames = bytearray()
    for i in range(n_frames):
        # Apply fade in/out for smooth sound
        t = i / sample_rate
        envelope = 1.0
        fade_len = 0.02
        if t < fade_len:
            envelope = t / fade_len
        elif t > duration - fade_len:
            envelope = (duration - t) / fade_len

        value = volume * envelope * math.sin(2 * math.pi * freq * t)
        frames.extend(struct.pack("<h", int(value * 32767)))
    return bytes(frames)


def _generate_silence(duration: float, sample_rate: int) -> bytes:
    """Generate silence."""
    n_frames = int(sample_rate * duration)
    return b"\x00\x00" * n_frames


async def get_audio_duration(audio_path: str) -> float:
    """Get the duration of an audio file in seconds."""
    # Try WAV first (our offline format)
    if audio_path.endswith(".wav"):
        try:
            with wave.open(audio_path, "r") as wav:
                frames = wav.getnframes()
                rate = wav.getframerate()
                return frames / rate
        except Exception:
            pass

    # Try moviepy for MP3
    try:
        from moviepy.editor import AudioFileClip
        clip = AudioFileClip(audio_path)
        duration = clip.duration
        clip.close()
        return duration
    except Exception:
        pass

    # Last resort: estimate
    file_size = os.path.getsize(audio_path)
    if audio_path.endswith(".wav"):
        return file_size / (44100 * 2)  # 16-bit mono
    return file_size / 2000  # rough estimate for MP3
