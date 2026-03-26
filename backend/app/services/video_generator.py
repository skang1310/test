"""Video generation service for creating YouTube Shorts.

Compatible with both moviepy v1 and v2.
"""

import os
import uuid
import shutil
import textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from config.settings import settings


def create_text_frame(
    text: str,
    width: int = 1080,
    height: int = 1920,
    bg_color: str = "#000000",
    font_color: str = "#FFFFFF",
    font_size: int = 60,
    position: str = "center",
) -> Image.Image:
    """Create a single frame with text overlay."""
    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    # Try system fonts in order
    font = None
    font_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansKR-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for fpath in font_paths:
        try:
            font = ImageFont.truetype(fpath, font_size)
            break
        except (OSError, IOError):
            continue
    if font is None:
        font = ImageFont.load_default()

    # Word wrap
    max_chars = max(1, (width - 120) // (font_size // 2))
    wrapped = textwrap.fill(text, width=max_chars)
    lines = wrapped.split("\n")

    # Calculate text block height
    line_height = font_size + 20
    total_text_height = len(lines) * line_height

    # Position
    if position == "top":
        y_start = height // 6
    elif position == "bottom":
        y_start = height - height // 6 - total_text_height
    else:  # center
        y_start = (height - total_text_height) // 2

    # Draw text with shadow for readability
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]
        x = (width - text_width) // 2
        y = y_start + i * line_height

        # Shadow
        draw.text((x + 3, y + 3), line, fill="#000000", font=font)
        # Main text
        draw.text((x, y), line, fill=font_color, font=font)

    return img


async def generate_video(
    script: str,
    audio_path: str,
    project_id: int,
    bg_color: str = "#000000",
    font_size: int = 60,
    font_color: str = "#FFFFFF",
    text_position: str = "center",
    add_subtitles: bool = True,
) -> str:
    """Generate a Shorts video with text overlays synced to audio."""
    os.makedirs(settings.OUTPUT_DIR, exist_ok=True)

    output_filename = f"shorts_{project_id}_{uuid.uuid4().hex[:8]}.mp4"
    output_path = os.path.join(settings.OUTPUT_DIR, output_filename)

    width = settings.VIDEO_WIDTH
    height = settings.VIDEO_HEIGHT
    fps = settings.VIDEO_FPS

    # Split script into subtitle segments
    segments = [s.strip() for s in script.split("\n") if s.strip()]
    if not segments:
        segments = [script]

    # Get audio duration
    from backend.app.services.tts_service import get_audio_duration
    audio_duration = await get_audio_duration(audio_path)
    segment_duration = audio_duration / len(segments)

    # Generate frames for each segment
    frame_dir = os.path.join(settings.OUTPUT_DIR, f"frames_{project_id}")
    os.makedirs(frame_dir, exist_ok=True)

    try:
        # moviepy v2 imports
        try:
            from moviepy import ImageClip, AudioFileClip, concatenate_videoclips
        except ImportError:
            from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

        clips = []
        for i, segment_text in enumerate(segments):
            frame = create_text_frame(
                segment_text, width, height, bg_color, font_color, font_size, text_position
            )
            frame_path = os.path.join(frame_dir, f"frame_{i:04d}.png")
            frame.save(frame_path)

            # moviepy v2 uses with_duration() instead of set_duration()
            clip = ImageClip(frame_path)
            try:
                clip = clip.with_duration(segment_duration)
            except AttributeError:
                clip = clip.set_duration(segment_duration)
            clips.append(clip)

        # Concatenate all clips
        video = concatenate_videoclips(clips, method="compose")

        # Add audio
        audio = AudioFileClip(audio_path)
        try:
            video = video.with_audio(audio)
        except AttributeError:
            video = video.set_audio(audio)

        # Write output
        video.write_videofile(
            output_path,
            fps=fps,
            codec="libx264",
            audio_codec="aac",
            threads=2,
            logger=None,
        )

        # Cleanup
        video.close()
        audio.close()
        for clip in clips:
            clip.close()

    finally:
        if os.path.exists(frame_dir):
            shutil.rmtree(frame_dir)

    return output_path


async def generate_thumbnail(
    title: str,
    project_id: int,
    bg_color: str = "#1a1a2e",
    font_color: str = "#FFFFFF",
) -> str:
    """Generate a thumbnail image for the Shorts video."""
    os.makedirs(settings.OUTPUT_DIR, exist_ok=True)

    filename = f"thumb_{project_id}_{uuid.uuid4().hex[:8]}.png"
    output_path = os.path.join(settings.OUTPUT_DIR, filename)

    frame = create_text_frame(
        title,
        width=1080,
        height=1920,
        bg_color=bg_color,
        font_color=font_color,
        font_size=80,
        position="center",
    )
    frame.save(output_path, "PNG")
    return output_path
