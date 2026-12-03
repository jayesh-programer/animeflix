import math
import os
import struct
import subprocess
import wave
from pathlib import Path

from django.conf import settings
from PIL import Image, ImageDraw, ImageFont

FFMPEG_CANDIDATE = (
    r'C:\Users\Kartik\AppData\Local\Programs\Python\Python312\Lib\site-packages'
    r'\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe'
)


def ensure_stream_assets():
    media_root = Path(settings.MEDIA_ROOT)
    streams_dir = media_root / 'streams'
    subs_dir = media_root / 'subtitles'
    streams_dir.mkdir(parents=True, exist_ok=True)
    subs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Generate WebVTT subtitle tracks
    en_vtt = subs_dir / 'sample_en.vtt'
    if not en_vtt.exists():
        en_vtt.write_text(
            "WEBVTT\n\n"
            "00:00:00.500 --> 00:00:04.500\n"
            "[ANIMEFLIX] Welcome to the authorized high-definition stream.\n\n"
            "00:00:04.800 --> 00:00:09.500\n"
            "\"Even across shattered skies, our resolve shines brighter than neon.\"\n\n"
            "00:00:09.800 --> 00:00:14.500\n"
            "Test playback speed, volume, fullscreen, and subtitle switching anytime.\n\n"
            "00:00:14.800 --> 00:00:19.800\n"
            "Your watch progress is automatically saved for seamless resume.\n",
            encoding='utf-8',
        )

    es_vtt = subs_dir / 'sample_es.vtt'
    if not es_vtt.exists():
        es_vtt.write_text(
            "WEBVTT\n\n"
            "00:00:00.500 --> 00:00:04.500\n"
            "[ANIMEFLIX] Bienvenido a la transmisión oficial en alta definición.\n\n"
            "00:00:04.800 --> 00:00:09.500\n"
            "\"Incluso bajo cielos fragmentados, nuestra voluntad brilla más que el neón.\"\n\n"
            "00:00:09.800 --> 00:00:14.500\n"
            "Prueba la velocidad, volumen, pantalla completa y subtítulos.\n\n"
            "00:00:14.800 --> 00:00:19.800\n"
            "Tu progreso se guarda automáticamente para continuar después.\n",
            encoding='utf-8',
        )

    # 2. Generate 3 stylized 20s MP4 streams using ffmpeg (if available)
    ffmpeg_bin = FFMPEG_CANDIDATE if os.path.exists(FFMPEG_CANDIDATE) else 'ffmpeg'
    configs = [
        ('animeflix_stream_1.mp4', (10, 8, 28), (124, 58, 237), (0, 212, 255), 'ARC I // NEON AWAKENING', 220),
        ('animeflix_stream_2.mp4', (6, 12, 26), (0, 180, 255), (168, 85, 247), 'ARC II // ASTRAL HORIZON', 261),
        ('animeflix_stream_3.mp4', (18, 6, 30), (236, 72, 153), (56, 189, 248), 'ARC III // ECLIPSE PROTOCOL', 293),
    ]

    for filename, bg_col, pri_col, sec_col, label, base_freq in configs:
        out_mp4 = streams_dir / filename
        if out_mp4.exists() and out_mp4.stat().st_size > 10_000:
            continue

        bg_img = streams_dir / f'_bg_{filename}.png'
        wav_path = streams_dir / f'_aud_{filename}.wav'
        _render_backdrop_image(bg_img, bg_col, pri_col, sec_col, label)
        _render_ambient_wav(wav_path, duration=20.0, base_freq=base_freq)

        cmd = [
            ffmpeg_bin,
            '-y',
            '-loop', '1',
            '-i', str(bg_img),
            '-i', str(wav_path),
            '-vf', (
                "scale=1280:720,"
                "drawbox=x='mod(t*180,1280)':y=650:w=220:h=4:color=0x00d4ff@0.9:t=fill,"
                "drawbox=x='1280-mod(t*140,1280)':y=68:w=180:h=3:color=0xa855f7@0.8:t=fill"
            ),
            '-c:v', 'libx264',
            '-preset', 'ultrafast',
            '-pix_fmt', 'yuv420p',
            '-c:a', 'aac',
            '-b:a', '96k',
            '-t', '20',
            '-movflags', '+faststart',
            str(out_mp4),
        ]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except Exception:
            pass
        finally:
            if bg_img.exists():
                bg_img.unlink()
            if wav_path.exists():
                wav_path.unlink()


def _render_backdrop_image(path, bg_col, pri_col, sec_col, label):
    w, h = 1280, 720
    img = Image.new('RGB', (w, h), bg_col)
    draw = ImageDraw.Draw(img)

    # Diagonal cyber-anime glow bands
    for i in range(0, w, 40):
        alpha_ratio = i / w
        r = int(bg_col[0] * (1 - alpha_ratio * 0.4) + pri_col[0] * alpha_ratio * 0.35)
        g = int(bg_col[1] * (1 - alpha_ratio * 0.4) + pri_col[1] * alpha_ratio * 0.35)
        b = int(bg_col[2] * (1 - alpha_ratio * 0.4) + pri_col[2] * alpha_ratio * 0.35)
        draw.line([(i, 0), (i - 200, h)], fill=(r, g, b), width=2)

    # Concentric cyber rings
    cx, cy = w // 2, h // 2 - 20
    for rad, col in [(240, pri_col), (185, sec_col), (130, pri_col)]:
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=3)

    # Horizon grid lines
    for gy in range(470, h, 28):
        draw.line([(0, gy), (w, gy)], fill=(35, 28, 70), width=1)

    font_big = ImageFont.load_default()
    draw.text((cx - 120, cy - 18), 'ANIMEFLIX // HD STREAM', fill=(255, 255, 255), font=font_big)
    draw.text((cx - 95, cy + 16), label, fill=sec_col, font=font_big)
    img.save(path)


def _render_ambient_wav(path, duration=20.0, base_freq=220.0):
    sample_rate = 22050
    num_samples = int(duration * sample_rate)
    with wave.open(str(path), 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(num_samples):
            t = i / sample_rate
            env = 0.25 * (0.6 + 0.4 * math.sin(2 * math.pi * 0.25 * t))
            val = (
                math.sin(2 * math.pi * base_freq * t) * 0.5
                + math.sin(2 * math.pi * (base_freq * 1.5) * t) * 0.3
                + math.sin(2 * math.pi * (base_freq * 2.0) * t) * 0.2
            ) * env
            sample = max(-32767, min(32767, int(val * 14000)))
            frames.extend(struct.pack('<h', sample))
        wf.writeframes(bytes(frames))
