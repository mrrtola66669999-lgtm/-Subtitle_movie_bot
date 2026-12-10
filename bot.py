import os
import builtins

# Safely log print statements for remote diagnostics
_original_print = builtins.print
def custom_print(*args, **kwargs):
    _original_print(*args, **kwargs)
    try:
        import os
        log_file = "bot_output.log"
        # If log file is larger than 1MB, clear it
        if os.path.exists(log_file) and os.path.getsize(log_file) > 1024 * 1024:
            with open(log_file, "w", encoding="utf-8") as f:
                f.write("[LOG ROTATED]\n")
        with open(log_file, "a", encoding="utf-8", errors="replace") as f:
            f.write(" ".join(map(str, args)) + "\n")
    except Exception:
        pass
builtins.print = custom_print

import random
import logging
class FileLogHandler(logging.Handler):
    def emit(self, record):
        try:
            msg = self.format(record)
            log_file = "bot_output.log"
            if os.path.exists(log_file) and os.path.getsize(log_file) > 1024 * 1024:
                with open(log_file, "w", encoding="utf-8") as f:
                    f.write("[LOG ROTATED]\n")
            with open(log_file, "a", encoding="utf-8", errors="replace") as f:
                f.write(msg + "\n")
        except Exception:
            pass

# Configure root logger to write exceptions and logs to bot_output.log
logger = logging.getLogger()
logger.setLevel(logging.INFO)
file_handler = FileLogHandler()
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
logger.addHandler(file_handler)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

# Limit threads to optimize memory and prevent OOM crashes on Render's 512MB RAM limit
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import re
import shutil
import asyncio
import subprocess
import urllib.request
import socket
import hashlib
import json

# Prevent network sockets from hanging indefinitely in thread pools
socket.setdefaulttimeout(30)
import sqlite3
import time
import random
import string
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
import edge_tts
from pydub import AudioSegment

# Load environment variables
load_dotenv()
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN") or "8826256703:AAED8Z-iIMW9UJxc7YpSMOta8gKXtiMchHQ"
NISAY_API_KEY = os.getenv("NISAY_API_KEY") or "nisay-int-shop-a3eed6bbf1564ee2b2cdaff179f9178a"
DEFAULT_SYSTEM_API_KEY = os.getenv("DEFAULT_SYSTEM_API_KEY") or NISAY_API_KEY
NISAY_BASE_URL = "https://api.nisay.store/v1"
NISAY_TRANSLATE_MODELS = [
    "gpt-5.6-luna",
    "gemini-4-hydrogen-translate",
    "gemini-4-hydrogen-low",
    "gpt-5.6-sol",
]
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or "AQ.Ab8RN6Lcl-La34BgWMa7TLioRxTECP5E5WKSgZslgqZsWmctXw"
BACKUP_GEMINI_API_KEY = os.getenv("BACKUP_GEMINI_API_KEY") or "AQ.Ab8RN6KdncHqv85Imwsi9TwWbXNHeUWvU4xCo8rWp1z9VoY_kg"
GEMINI_API_KEYS_POOL = [
    "AQ.Ab8RN6Lcl-La34BgWMa7TLioRxTECP5E5WKSgZslgqZsWmctXw",
    "AQ.Ab8RN6KdncHqv85Imwsi9TwWbXNHeUWvU4xCo8rWp1z9VoY_kg"
]

# Temporary directories configuration
DOWNLOAD_DIR = "temp_files"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# In-memory dictionary to track user sessions
# format: { user_id: { "video": str, "srt_text": str } }
user_data = {}

def srt_time_to_ms(time_str: str, max_duration_sec: float = 0) -> int:
    """Converts SRT/VTT timestamp to milliseconds supporting HH:MM:SS,mmm, MM:SS,mmm, and MM:SS:FF."""
    time_str = str(time_str).strip().replace(',', '.')
    parts = time_str.split(':')
    try:
        if len(parts) == 3:
            h = int(parts[0])
            m = int(parts[1])
            s_parts = parts[2].split('.')
            s = int(s_parts[0])
            ms_str = s_parts[1] if len(s_parts) > 1 else '0'
            ms_str = ms_str.ljust(3, '0')[:3]
            ms = int(ms_str)
            total_sec = h * 3600 + m * 60 + s + (ms / 1000.0)
            
            # If video duration is known and standard HH:MM:SS exceeds it, but MM:SS:FF / MM:SS.cs fits within duration:
            if max_duration_sec > 0 and total_sec > (max_duration_sec + 5):
                alt_sec = h * 60 + m + (s / 100.0)
                if alt_sec <= (max_duration_sec + 5):
                    return int(alt_sec * 1000)
            return int(total_sec * 1000)
        elif len(parts) == 2:
            m = int(parts[0])
            s_parts = parts[1].split('.')
            s = int(s_parts[0])
            ms_str = s_parts[1] if len(s_parts) > 1 else '0'
            ms_str = ms_str.ljust(3, '0')[:3]
            ms = int(ms_str)
            return (m * 60 + s) * 1000 + ms
        else:
            return int(float(time_str) * 1000)
    except Exception:
        return 0

def detect_voice_and_clean_text(text, default_voice="female"):
    """
    Detects if the text has [ប្រុស]/ប្រុស: or [ស្រី]/ស្រី: prefix markers.
    Also handles spacing variations, parentheses, brackets, English tags, and Khmer colons.
    Returns the selected voice and the cleaned text.
    """
    default_voice_name = "km-KH-PharithNeural" if default_voice == "male" else "km-KH-SreymomNeural"
    voice = default_voice_name
    
    # 1. Male voice patterns (matches [ប្រុស], (ប្រុស), [male], (male) with any spacing, e.g. "( ប្រុស )")
    male_patterns = [
        r'\[\s*ប្រុស\s*\]', r'\(\s*ប្រុស\s*\)',
        r'\[\s*សំឡេងប្រុស\s*\]', r'\(\s*សំឡេងប្រុស\s*\)',
        r'\[\s*male\s*\]', r'\(\s*male\s*\)',
        r'^\s*ប្រុស\s*[:៖\-]\s*', r'^\s*សំឡេងប្រុស\s*[:៖\-]\s*', r'^\s*male\s*[:៖\-]\s*',
        r'^\s*ប្រុស\s+', r'^\s*សំឡេងប្រុស\s+', r'^\s*male\s+'
    ]
    
    # 2. Female voice patterns
    female_patterns = [
        r'\[\s*ស្រី\s*\]', r'\(\s*ស្រី\s*\)',
        r'\[\s*សំឡេងស្រី\s*\]', r'\(\s*សំឡេងស្រី\s*\)',
        r'\[\s*female\s*\]', r'\(\s*female\s*\)',
        r'^\s*ស្រី\s*[:៖\-]\s*', r'^\s*សំឡេងស្រី\s*[:៖\-]\s*', r'^\s*female\s*[:៖\-]\s*',
        r'^\s*ស្រី\s+', r'^\s*សំឡេងស្រី\s+', r'^\s*female\s+'
    ]
    
    is_male = False
    is_female = False
    
    for pattern in male_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            is_male = True
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)
            
    for pattern in female_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            is_female = True
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)
            
    # Check for speaker IDs from Nisay diarization: [S0], [S1], S0:, S1:, etc.
    speaker_match = re.search(r'[\[\(]?\s*S(\d+)\s*[\]\)]?[:៖\-]?\s*', text, re.IGNORECASE)
    speaker_id = None
    if speaker_match:
        try:
            speaker_id = int(speaker_match.group(1))
        except Exception:
            pass
        text = re.sub(r'[\[\(]?\s*S\d+\s*[\]\)]?[:៖\-]?\s*', '', text, flags=re.IGNORECASE)
        
    if is_male:
        voice = "km-KH-PharithNeural"
    elif is_female:
        voice = "km-KH-SreymomNeural"
    elif speaker_id is not None:
        if default_voice == "male":
            voice = "km-KH-PharithNeural" if (speaker_id % 2 == 0) else "km-KH-SreymomNeural"
        else:
            voice = "km-KH-SreymomNeural" if (speaker_id % 2 == 0) else "km-KH-PharithNeural"
        
    text = re.sub(r'\s+', ' ', text).strip()
    return voice, text

def parse_srt_content(srt_content: str, max_duration_sec: float = 0):
    """
    Ultra-resilient universal SRT/VTT parser.
    Parses any subtitle format regardless of newline styles, single/double digit hours,
    arrows (--> or -> or em-dashes), full-width colons (：), bracketed timestamps [..],
    parentheses (..), text on the same line, code fences, or numbering.
    Clamps timestamps to max_duration_sec if provided.
    Includes ultimate fallback to guarantee dubbing never halts.
    """
    if not srt_content or not str(srt_content).strip():
        return []
        
    content = str(srt_content).strip()
    # Normalize escaped newlines and linebreaks
    content = content.replace('\\r\\n', '\n').replace('\\n', '\n').replace('\\t', ' ')
    content = content.replace('\r\n', '\n').replace('\r', '\n')
    
    # 1. Extract markdown code block if present
    code_match = re.search(r'```(?:[a-zA-Z0-9_-]*)\s*\n?(.*?)\n?```', content, re.DOTALL)
    if code_match and len(code_match.group(1).strip()) > 10:
        content = code_match.group(1).strip()
    else:
        content = re.sub(r'^```[a-zA-Z0-9_-]*\s*\n', '', content)
        content = re.sub(r'\n```\s*$', '', content)
        
    # 2. Normalize full-width characters and varied dashes/arrows
    content = content.replace('：', ':').replace('，', ',').replace('　', ' ')
    content = re.sub(r'[—–―─]{1,3}>?', '-->', content)
    content = re.sub(r'-{1,3}>', '-->', content)
    
    # 3. Timing line regex: handles standard, bracketed [..], parentheses (..), with or without text on same line
    time_rx = re.compile(
        r'[\[\(]?\s*(\d{1,2}:\d{2}(?::\d{2})?(?:[,\.]\d{1,3})?)\s*(?:-->|->|to|~|-)\s*(\d{1,2}:\d{2}(?::\d{2})?(?:[,\.]\d{1,3})?)\s*[\]\)]?'
    )
    
    subtitles = []
    lines = content.split('\n')
    current_sub = None
    
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            if current_sub and current_sub.get('text'):
                subtitles.append(current_sub)
                current_sub = None
            continue
            
        m = time_rx.search(line_clean)
        if m:
            if current_sub and current_sub.get('text'):
                words = current_sub['text'].split()
                if words and words[-1].isdigit():
                    current_sub['text'] = ' '.join(words[:-1]).strip()
                if current_sub['text']:
                    subtitles.append(current_sub)
                    
            start_str, end_str = m.group(1), m.group(2)
            start_ms = srt_time_to_ms(start_str, max_duration_sec=max_duration_sec)
            end_ms = srt_time_to_ms(end_str, max_duration_sec=max_duration_sec)
            if end_ms <= start_ms:
                end_ms = start_ms + 2000
                
            rest_of_line = line_clean[m.end():].strip().lstrip(':]- \t')
            current_sub = {
                'start_ms': start_ms,
                'end_ms': end_ms,
                'text': rest_of_line
            }
        elif current_sub is not None:
            if line_clean.isdigit():
                continue
            if current_sub['text']:
                current_sub['text'] += ' ' + line_clean
            else:
                current_sub['text'] = line_clean
                
    if current_sub and current_sub.get('text'):
        words = current_sub['text'].split()
        if words and words[-1].isdigit():
            current_sub['text'] = ' '.join(words[:-1]).strip()
        if current_sub['text']:
            subtitles.append(current_sub)

    # 4. Fallback for single timestamp per line (e.g. "[00:01:23] Text" or "00:01:23 Text")
    if not subtitles:
        single_rx = re.compile(r'^[\[\(]?\s*(\d{1,2}:\d{2}(?::\d{2})?(?:[,\.]\d{1,3})?)\s*[\]\)]?\s*[:\-]?\s*(.+)$')
        raw_lines = [l.strip() for l in content.split('\n') if l.strip() and not l.strip().isdigit()]
        for l in raw_lines:
            sm = single_rx.match(l)
            if sm:
                t_str, txt = sm.group(1), sm.group(2).strip()
                t_ms = srt_time_to_ms(t_str, max_duration_sec=max_duration_sec)
                subtitles.append({
                    'start_ms': t_ms,
                    'end_ms': t_ms + 2500,
                    'text': txt
                })

    # 5. Ultimate Fallback: If no timestamps found at all, split by sentences/lines so dubbing NEVER halts
    if not subtitles:
        raw_lines = [l.strip() for l in content.split('\n') if l.strip() and not l.strip().isdigit()]
        t = 0
        for l in raw_lines:
            clean_l = l.strip().strip('`"\' ')
            if len(clean_l) > 0 and not clean_l.startswith('```'):
                dur = max(2000, min(8000, len(clean_l) * 110))
                subtitles.append({
                    'start_ms': t,
                    'end_ms': t + dur,
                    'text': clean_l
                })
                t += dur + 400

    # Sort subtitles by chronological order
    subtitles = sorted(subtitles, key=lambda s: s['start_ms'])
    return subtitles

async def generate_voice_file(text, voice, output_path, rate="+0%"):
    """Generates audio file using edge-tts, converts to WAV with strict timeouts and robust fallbacks."""
    if not text.strip():
        return False
        
    # Map requested Azure voice "km-KH-PharithNeural" to working Edge voice "km-KH-PisethNeural"
    if voice == "km-KH-PharithNeural":
        voice = "km-KH-PisethNeural"

    # Handle residual Chinese characters if any are present:
    # edge-tts Khmer voice throws NoAudioReceived on Chinese characters.
    if re.search(r'[\u4e00-\u9fff]', text) and voice.startswith("km-KH-"):
        cleaned_khmer = re.sub(r'[\u4e00-\u9fff]+', '', text).strip()
        if len(cleaned_khmer) > 1:
            text = cleaned_khmer
        else:
            # Absolute last resort fallback only if line has solely Chinese characters
            if "Piseth" in voice:
                voice = "zh-CN-YunxiNeural"
            else:
                voice = "zh-CN-XiaoxiaoNeural"

    # Save to a temporary mp3 file first
    temp_mp3 = output_path.replace(".wav", ".mp3")

    max_attempts = 4
    for attempt in range(1, max_attempts + 1):
        try:
            communicate = edge_tts.Communicate(text, voice, rate=rate)
            await asyncio.wait_for(communicate.save(temp_mp3), timeout=18.0)
            
            # Verify temporary MP3 file exists and has non-zero size
            if os.path.exists(temp_mp3) and os.path.getsize(temp_mp3) > 0:
                # Convert temp MP3 to output WAV using FFmpeg subprocess directly
                cmd = [
                    "ffmpeg", "-y",
                    "-threads", "0",
                    "-i", temp_mp3,
                    "-acodec", "pcm_s16le",
                    "-ac", "1",
                    "-ar", "24000",
                    output_path
                ]
                await asyncio.to_thread(subprocess.run, cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                
                # Cleanup temporary MP3
                if os.path.exists(temp_mp3):
                    try: os.remove(temp_mp3)
                    except Exception: pass
                    
                if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                    return True
        except Exception as e:
            print(f"Attempt {attempt}/{max_attempts} failed to generate voice for '{text[:40]}...': {e}")
            if os.path.exists(temp_mp3):
                try: os.remove(temp_mp3)
                except Exception: pass
            if attempt < max_attempts:
                await asyncio.sleep(0.8 * attempt)
                
    # If all attempts failed, generate a short silent audio file to prevent crashing the entire dubbing session
    try:
        print(f"Generating silence fallback for clip '{text}' to prevent dubbing failure.")
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", "anullsrc=r=24000:cl=mono",
            "-t", "0.5",
            "-acodec", "pcm_s16le",
            "-ac", "1",
            "-ar", "24000",
            output_path
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            return False  # Generated silence fallback, mark as False (not real voice)
    except Exception as silent_err:
        print(f"Failed to generate silence fallback: {silent_err}")

    return False

async def sync_clip_to_duration(wav_path: str, target_dur_ms: int):
    """
    Fine-tunes the audio clip duration using FFmpeg atempo filter
    to match the character's mouth movement duration and strictly prevent voice overlap.
    Preserves pitch and natural timbre.
    """
    if not os.path.exists(wav_path) or target_dur_ms < 300:
        return
    try:
        import wave
        with wave.open(wav_path, 'rb') as wf:
            n_frames = wf.getnframes()
            framerate = wf.getframerate()
            if n_frames == 0 or framerate == 0:
                return
            actual_dur_ms = (n_frames / framerate) * 1000.0
            
        tempo = actual_dur_ms / float(target_dur_ms)
        # Safe tempo limit: 0.80x (slight stretch) to 1.50x (speedup to strictly avoid overlap)
        clamped_tempo = min(1.50, max(0.80, tempo))
        
        # Only adjust if difference is at least 3% (e.g. >30ms)
        if abs(clamped_tempo - 1.0) >= 0.03:
            temp_sync_path = wav_path.replace(".wav", "_synced.wav")
            cmd = [
                "ffmpeg", "-y", "-threads", "0",
                "-i", wav_path,
                "-filter:a", f"atempo={clamped_tempo:.3f}",
                temp_sync_path
            ]
            res = await asyncio.to_thread(subprocess.run, cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if res.returncode == 0 and os.path.exists(temp_sync_path) and os.path.getsize(temp_sync_path) > 44:
                os.replace(temp_sync_path, wav_path)
    except Exception as e:
        print(f"Lip-sync duration adjustment error for {wav_path}: {e}")

def get_video_duration(video_path):
    """Gets duration of video in seconds using ffprobe."""
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", video_path
    ]
    try:
        output = subprocess.check_output(cmd, stderr=subprocess.STDOUT, timeout=15).decode().strip()
        return float(output)
    except Exception as e:
        print(f"Error getting video duration: {e}")
        return 0.0

def ensure_telegram_audio_size_limit(file_path: str, max_size_bytes: int = 45 * 1024 * 1024) -> str:
    """
    Guarantees that an audio file never exceeds Telegram's 50 MB hard limit.
    If the file exceeds max_size_bytes (~45 MB), it dynamically recompresses to mono 64k or 32k.
    Returns the path to the compliant file.
    """
    if not file_path or not os.path.exists(file_path):
        return file_path
        
    try:
        file_size = os.path.getsize(file_path)
        if file_size <= max_size_bytes:
            return file_path
            
        print(f"File {file_path} size ({file_size / (1024*1024):.2f} MB) exceeds Telegram safety threshold (45 MB). Recompressing...")
        base, _ = os.path.splitext(file_path)
        
        # Tier 1: Recompress to 64k mono MP3 (reduces size by 60-70%)
        compressed_path = f"{base}_tg_compressed.mp3"
        cmd_64k = [
            "ffmpeg", "-y", "-threads", "0",
            "-i", file_path,
            "-vn",
            "-ac", "1",
            "-codec:a", "libmp3lame",
            "-b:a", "64k",
            compressed_path
        ]
        subprocess.run(cmd_64k, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        if os.path.exists(compressed_path) and os.path.getsize(compressed_path) > 0:
            new_size = os.path.getsize(compressed_path)
            print(f"Recompression Tier 1 (64k mono) succeeded: {new_size / (1024*1024):.2f} MB")
            if new_size <= max_size_bytes:
                return compressed_path
                
        # Tier 2: Ultra compression to 32k mono MP3 (for long 20-30m files)
        ultra_path = f"{base}_tg_ultra.mp3"
        cmd_32k = [
            "ffmpeg", "-y", "-threads", "0",
            "-i", file_path,
            "-vn",
            "-ac", "1",
            "-codec:a", "libmp3lame",
            "-b:a", "32k",
            ultra_path
        ]
        subprocess.run(cmd_32k, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        if os.path.exists(ultra_path) and os.path.getsize(ultra_path) > 0:
            new_size = os.path.getsize(ultra_path)
            print(f"Recompression Tier 2 (32k mono) succeeded: {new_size / (1024*1024):.2f} MB")
            return ultra_path
    except Exception as e_comp:
        print(f"Audio size safeguard error: {e_comp}")
        
    return file_path

def mix_audio_timeline(subtitles, video_path, video_duration, output_audio_path, user_id, keep_bgm=True):
    """
    Ultra high-performance audio timeline mixer using NumPy and Wave.
    Processes 300+ clips across an 8-10 minute video in < 0.5s with zero memory bloat (prevents 80% hang)!
    """
    try:
        import numpy as np
    except ImportError:
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy"])
        import numpy as np
        
    import wave
    
    # Sort subtitles chronologically
    subtitles = sorted(subtitles, key=lambda s: s['start_ms'])
    
    sample_rate = 24000  # Native output rate from edge-tts
    
    if video_duration > 0:
        # Strictly clamp timeline to video duration (+ 3.0s generous cushion for trailing speech)
        duration_ms = int((video_duration + 3.0) * 1000)
    elif subtitles:
        max_end = max(sub.get('end_ms', 0) for sub in subtitles)
        # Cap at max video tolerance (21 minutes = 1260s) with 5.0s cushion
        duration_ms = min(int(max_end + 5000), 1260 * 1000)
    else:
        duration_ms = 10000  # Fallback
        
    total_samples = int((duration_ms / 1000.0) * sample_rate)
    # Fast buffer
    dubbed_timeline = np.zeros(total_samples, dtype=np.int16)
    
    last_end_sample = 0
    min_gap_samples = int(0.04 * sample_rate)  # 40ms breathing gap to guarantee ZERO voice overlap
    
    # Fast overlay of all synthesized clips with ZERO voice overlap
    for idx, sub in enumerate(subtitles):
        audio_path = sub.get('audio_path')
        if audio_path and os.path.exists(audio_path) and os.path.getsize(audio_path) > 44:
            try:
                with wave.open(audio_path, 'rb') as wf:
                    n_frames = wf.getnframes()
                    raw_bytes = wf.readframes(n_frames)
                    if not raw_bytes:
                        continue
                    clip_data = np.frombuffer(raw_bytes, dtype=np.int16)
                    
                desired_start_ms = max(0, sub['start_ms'])
                desired_start_sample = int((desired_start_ms / 1000.0) * sample_rate)
                
                # Anti-Collision: If previous speaker hasn't finished, start 40ms right after previous speaker!
                actual_start_sample = max(desired_start_sample, last_end_sample + min_gap_samples)
                
                required_samples = actual_start_sample + len(clip_data)
                if required_samples > len(dubbed_timeline):
                    pad_size = required_samples - len(dubbed_timeline)
                    dubbed_timeline = np.pad(dubbed_timeline, (0, pad_size), mode='constant')
                    total_samples = len(dubbed_timeline)
                    
                # Cleanly place clip on timeline with ZERO overlap
                dubbed_timeline[actual_start_sample:required_samples] = clip_data
                last_end_sample = required_samples
                
                sub['actual_start_sample'] = actual_start_sample
                sub['actual_end_sample'] = required_samples
            except Exception as e:
                print(f"Error mixing clip at {sub.get('start_ms')} ms: {e}")

    total_samples = len(dubbed_timeline)
    original_audio_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_orig_24k.wav")
    
    if not keep_bgm:
        print("Muting original audio completely (fast mode).")
        final_timeline = dubbed_timeline
    else:
        try:
            print("Extracting original audio track from video for BGM...")
            cmd = [
                "ffmpeg", "-y",
                "-threads", "0",
                "-i", video_path,
                "-vn",
                "-acodec", "pcm_s16le",
                "-ac", "1",
                "-ar", str(sample_rate),
                original_audio_path
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            if os.path.exists(original_audio_path):
                with wave.open(original_audio_path, 'rb') as wf:
                    n_frames = wf.getnframes()
                    bg_bytes = wf.readframes(n_frames)
                    bg_audio = np.frombuffer(bg_bytes, dtype=np.int16).copy()
                    
                # Pad or truncate to total_samples
                if len(bg_audio) < total_samples:
                    bg_audio = np.pad(bg_audio, (0, total_samples - len(bg_audio)), mode='constant')
                else:
                    bg_audio = bg_audio[:total_samples]
                    
                # Duck original background audio completely during subtitle speech with safe margins
                for sub in subtitles:
                    s_sample = max(0, sub.get('actual_start_sample', int((sub['start_ms'] / 1000.0) * sample_rate)) - int(0.05 * sample_rate))
                    e_sample = min(total_samples, sub.get('actual_end_sample', int((sub['end_ms'] / 1000.0) * sample_rate)) + int(0.08 * sample_rate))
                    if s_sample < e_sample:
                        bg_audio[s_sample:e_sample] = 0  # Complete mute of original voice during speech
                        
                final_timeline = np.clip(
                    bg_audio.astype(np.int32) + dubbed_timeline.astype(np.int32),
                    -32768, 32767
                ).astype(np.int16)
            else:
                final_timeline = dubbed_timeline
        except Exception as e:
            print(f"Error during audio ducking: {e}. Using dubbed voice only.")
            final_timeline = dubbed_timeline
        finally:
            if os.path.exists(original_audio_path):
                try: os.remove(original_audio_path)
                except Exception: pass
                
    # Export directly to WAV using native wave module (instantaneous!)
    with wave.open(output_audio_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(final_timeline.tobytes())

def compress_video(input_path, output_path):
    """Compresses a video to make its file size extremely small (1-2MB) for fast upload."""
    cmd = [
        "ffmpeg", "-y",
        "-threads", "0",
        "-i", input_path,
        "-vf", "scale=320:-2",   # Scale down resolution to 320px width (makes encoding 90% faster!)
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "32",            # Lower quality to compress heavily
        "-c:a", "aac",
        "-b:a", "64k",           # Lower audio bitrate to save space
        output_path
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print(f"Video compression failed: {e}")
        return False

def merge_video_audio(video_path, audio_path, output_path):
    """Replaces original video audio with the new audio track using FFmpeg."""
    cmd = [
        "ffmpeg", "-y",
        "-threads", "0",
        "-i", video_path,
        "-i", audio_path,
        "-map", "0:v",        # Map video stream from input 0
        "-map", "1:a",        # Map audio stream from input 1
        "-c:v", "copy",       # Copy video stream directly without re-encoding (instantaneous, 0 RAM, 0% OOM crash!)
        "-c:a", "aac",        # Encode audio to AAC
        "-shortest",          # Match the shortest input's duration
        output_path
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except subprocess.CalledProcessError as e:
        stderr_str = e.stderr.decode('utf-8', errors='replace').encode('ascii', errors='replace').decode('ascii') if e.stderr else str(e)
        print(f"FFmpeg Merge Error: {stderr_str}")
        return False

# Database and Payment configurations
DB_FILE = "/data/users_premium.db" if os.path.exists("/data") else "users_premium.db"
PREMIUM_PRICE_USD = 1.0
active_payments = {}
verifying_transactions = set()
txn_locks = {}

# ABA PayWay (JLA Payway API) & Bakong KHQR configurations
PAYWAY_LINK = "https://link.payway.com.kh/ABAPAYkW535153e"
JLA_PAYWAY_BASE_URL = "https://payway.jlastore.com"
PAYMENT_SYSTEM_API_TOKEN = os.getenv("PAYMENT_SYSTEM_API_TOKEN", "1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU")
BAKONG_ACCOUNT_ID = "tola_chenda@bkrt"
BAKONG_ACCOUNT_NAME = "Tola chenda"
BAKONG_CITY = "Phnom Penh"
BAKONG_API_TOKEN = os.getenv("BAKONG_API_TOKEN", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJkYXRhIjp7ImlkIjoiMTE3YTYxZGFiZGI4NDI2ZCJ9LCJpYXQiOjE3ODQ4MjQwNjIsImV4cCI6MTc5MjYwMDA2Mn0._0fe-7upa9j-HM5BcxR29qd5eZwjPLVVA1hq34trJ_k")

def is_jla_transaction_approved(res_json: dict) -> bool:
    """Checks strictly whether a JLA Payway response proves actual payment approval."""
    if not isinstance(res_json, dict):
        return False

    data = res_json.get("data")
    if isinstance(data, dict):
        action = str(data.get("action", "")).lower().strip()
        receipt = str(data.get("download_receipt", "")).strip()

        # Unpaid, pending, or error actions MUST strictly return False
        if action in ["request_qr", "pending", "create", "unpaid", "waiting", "expired", "timeout", "timed_out", "failed", "cancelled", "declined", "error"]:
            return False

        # Explicit approved/paid actions
        if action in ["approved", "paid", "completed", "payment"]:
            return True

        # Non-empty PayWay receipt URL proves payment cleared
        if receipt.startswith("http://") or receipt.startswith("https://"):
            return True

        # Nested status inside data.message ONLY if actual tran_id is non-empty
        status_sub = data.get("message")
        if isinstance(status_sub, dict):
            sub_code = str(status_sub.get("code", "")).strip()
            sub_tran = str(status_sub.get("tran_id", "")).strip()
            sub_msg = str(status_sub.get("message", "")).lower().strip()
            if sub_tran != "" and (sub_code in ["00", "200"] or sub_msg in ["approved", "paid", "success"]):
                return True

    # Explicit ALREADY_PAID gateway codes
    code_top = str(res_json.get("code", "")).upper().strip()
    if code_top in ["ALREADY_PAID", "PAYMENT_ALREADY_PAID", "TRANSACTION_ALREADY_PAID", "PAID", "APPROVED"]:
        return True

    # Top-level status field (webhooks send {'status': 'approved'})
    status_field = res_json.get("status")
    if isinstance(status_field, str):
        if status_field.lower().strip() in ["approved", "paid", "completed"]:
            return True
    elif isinstance(status_field, dict):
        # NOTE: JLA Payway check-payment-status returns status={"code":"00","message":"Success","tran_id":""}
        # EVEN FOR UNPAID "request_qr" transactions! Require non-empty tran_id here.
        code_val = str(status_field.get("code", "")).strip()
        tran_id_val = str(status_field.get("tran_id", "")).strip()
        msg_val = str(status_field.get("message", "")).lower().strip()
        if tran_id_val != "" and (code_val in ["00", "200"] or msg_val in ["approved", "paid", "success"]):
            return True

    return False

def create_khqr_card_bytes(qr_payload: str, merchant_name: str = "TOLA CHENDA") -> bytes:
    """Generates the authentic full-width ABA' QR card optimized for Telegram without blurred sidebars."""
    import io
    import os
    import math
    import qrcode
    from PIL import Image, ImageDraw, ImageFont

    canvas_w, canvas_h = 580, 680

    # 1. Generate high quality QR code
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=1,
    )
    qr.add_data(qr_payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    qr_size = 410
    qr_img = qr_img.resize((qr_size, qr_size), Image.Resampling.LANCZOS)

    # 2. Draw official Bakong Red Star Emblem in center of QR
    center = qr_size // 2
    r_outer = 34
    r_inner = 30
    qr_draw = ImageDraw.Draw(qr_img)
    # White background circle
    qr_draw.ellipse([center - r_outer, center - r_outer, center + r_outer, center + r_outer], fill="white")
    # Red background circle
    qr_draw.ellipse([center - r_inner, center - r_inner, center + r_inner, center + r_inner], fill="#E11B22")
    
    # 8-pointed star in white
    star_pts = []
    for i in range(16):
        angle = i * (math.pi / 8) - (math.pi / 2)
        r = 20 if i % 2 == 0 else 12
        star_pts.append((center + r * math.cos(angle), center + r * math.sin(angle)))
    qr_draw.polygon(star_pts, fill="#E11B22", outline="white", width=2)
    # Inner small red circle with white border
    qr_draw.ellipse([center - 7, center - 7, center + 7, center + 7], fill="#E11B22", outline="white", width=2)

    # 3. Canvas setup (Pure clean white background, perfectly proportioned)
    img = Image.new("RGB", (canvas_w, canvas_h), "white")
    draw = ImageDraw.Draw(img)

    def load_font(size: int, bold: bool = True):
        font_paths = [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "bold_font.ttf"),
            "fonts/bold_font.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf" if bold else "C:\\Windows\\Fonts\\arial.ttf",
            "C:\\Windows\\Fonts\\segoeuib.ttf" if bold else "C:\\Windows\\Fonts\\segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
        ]
        for p in font_paths:
            try:
                if os.path.exists(p) or not os.path.isabs(p):
                    return ImageFont.truetype(p, size)
            except Exception:
                pass
        return ImageFont.load_default()

    # Top Title: ABA' QR
    title_y = 20
    font_aba = load_font(42, bold=True)
    font_quote = load_font(46, bold=True)
    
    w_aba = draw.textbbox((0, 0), "ABA", font=font_aba)[2] - draw.textbbox((0, 0), "ABA", font=font_aba)[0]
    w_q = draw.textbbox((0, 0), "'", font=font_quote)[2] - draw.textbbox((0, 0), "'", font=font_quote)[0]
    w_qr = draw.textbbox((0, 0), " QR", font=font_aba)[2] - draw.textbbox((0, 0), " QR", font=font_aba)[0]
    total_title_w = w_aba + w_q + w_qr
    title_start_x = (canvas_w - total_title_w) // 2

    aba_color = "#004B6E" # ABA Signature Teal/Blue
    draw.text((title_start_x, title_y), "ABA", fill=aba_color, font=font_aba)
    draw.text((title_start_x + w_aba + 2, title_y - 4), "'", fill="#E11B22", font=font_quote)
    draw.text((title_start_x + w_aba + w_q + 4, title_y), " QR", fill=aba_color, font=font_aba)

    # 4. White Card Body
    card_x = 18
    card_y = 75
    card_w = canvas_w - (card_x * 2)
    card_h = canvas_h - card_y - 16
    card_r = 24
    
    # Draw card body outline
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=card_r, fill="white", outline="#CBD5E1", width=2)

    # Top Red Banner inside card
    banner_h = 66
    banner = Image.new("RGBA", (card_w, banner_h + 15), (0, 0, 0, 0))
    banner_draw = ImageDraw.Draw(banner)
    banner_draw.rounded_rectangle([0, 0, card_w, banner_h + 15], radius=card_r, fill="#E11B22")
    # Slanted cut on the bottom right of red banner
    banner_draw.polygon([(card_w - 45, banner_h), (card_w, banner_h - 26), (card_w, banner_h + 15), (card_w - 45, banner_h + 15)], fill="white")
    img.paste(banner, (card_x, card_y), banner)

    # Re-draw card outline top corners cleanly
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=card_r, outline="#CBD5E1", width=1)

    # KHQR Text in Banner
    font_khqr = load_font(32, bold=True)
    bbox_k = draw.textbbox((0, 0), "KHQR", font=font_khqr)
    kw = bbox_k[2] - bbox_k[0]
    draw.text((card_x + (card_w - kw) // 2, card_y + 16), "KHQR", fill="white", font=font_khqr)

    # Merchant Name
    name_y = card_y + banner_h + 18
    font_name = load_font(23, bold=True)
    draw.text((card_x + 24, name_y), merchant_name.upper(), fill="#0F172A", font=font_name)

    # Dashed Line Separator
    dash_y = name_y + 36
    for x in range(card_x + 15, card_x + card_w - 15, 10):
        draw.line([(x, dash_y), (x + 5, dash_y)], fill="#E2E8F0", width=2)

    # Paste QR Code (Centered)
    qr_x = (canvas_w - qr_size) // 2
    qr_y = dash_y + 12
    img.paste(qr_img, (qr_x, qr_y), qr_img)

    buf = io.BytesIO()
    img.save(buf, format="PNG", quality=95)
    return buf.getvalue()

def crc16_ccitt(data: str) -> str:
    """Calculates EMVCo standard CRC16-CCITT checksum (initial value 0xFFFF)."""
    crc = 0xFFFF
    for char in data.encode('utf-8'):
        crc ^= (char << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return f"{crc:04X}"

def generate_khqr_string(account_id: str, name: str, city: str, amount: float, txn_id: str) -> str:
    """Generates the user's exact working static P2P KHQR payload string to guarantee 100% scan success."""
    return "00020101021115311974011600520446BONG1000231208129200016tola_chenda@bkrt5204599953031165802KH5911Tola Chenda6010Phnom Penh63040E3E"

SUPABASE_DATABASE_URL = "postgresql://postgres.wngtbltapihzsrqdmxbq:22331995Aaaaaa@aws-0-eu-west-1.pooler.supabase.com:5432/postgres"
SUPABASE_POOLER_URL = "postgresql://postgres.wngtbltapihzsrqdmxbq:22331995Aaaaaa@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL or "dpg-daviedm7bikc73e6gufg-a" in DATABASE_URL or "wngtpltapihzsqdmxbq" in DATABASE_URL:
    DATABASE_URL = SUPABASE_POOLER_URL

if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

_pg_warned = False
_active_db_url = None
USERS_CACHE = {}

def _ensure_local_sqlite_schema():
    """Always ensures the local SQLite fallback DB has valid tables so fallback never fails with 'no such table'."""
    try:
        s_conn = sqlite3.connect(DB_FILE)
        s_cur = s_conn.cursor()
        s_cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                is_premium INTEGER DEFAULT 0,
                premium_until INTEGER DEFAULT 0,
                custom_api_key TEXT DEFAULT '',
                usage_count INTEGER DEFAULT 0,
                last_use_date TEXT DEFAULT ''
            )
        """)
        s_cur.execute("""
            CREATE TABLE IF NOT EXISTS pending_payments (
                md5 TEXT PRIMARY KEY,
                telegram_id INTEGER,
                message_id INTEGER,
                days INTEGER,
                created_at INTEGER
            )
        """)
        s_cur.execute("""
            CREATE TABLE IF NOT EXISTS processed_payments (
                txn_id TEXT PRIMARY KEY,
                telegram_id INTEGER,
                days INTEGER,
                created_at INTEGER
            )
        """)
        for col in [
            "ALTER TABLE users ADD COLUMN premium_until INTEGER DEFAULT 0",
            "ALTER TABLE users ADD COLUMN usage_count INTEGER DEFAULT 0",
            "ALTER TABLE users ADD COLUMN last_use_date TEXT DEFAULT ''",
            "ALTER TABLE users ADD COLUMN custom_api_key TEXT DEFAULT ''"
        ]:
            try:
                s_cur.execute(col)
            except Exception:
                pass
        s_conn.commit()
        s_conn.close()
    except Exception as e:
        print(f"Notice initializing local SQLite schema: {e}")

def _sync_user_to_sqlite(user_dict: dict):
    """Mirrors a user record to local SQLite so local fallback is always 100% up-to-date."""
    if not user_dict or not user_dict.get("telegram_id"):
        return
    try:
        s_conn = sqlite3.connect(DB_FILE)
        s_cur = s_conn.cursor()
        s_cur.execute(
            """INSERT OR REPLACE INTO users (telegram_id, is_premium, premium_until, custom_api_key, usage_count, last_use_date)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                int(user_dict["telegram_id"]),
                int(user_dict.get("is_premium") or 0),
                int(user_dict.get("premium_until") or 0),
                str(user_dict.get("custom_api_key") or ""),
                int(user_dict.get("usage_count") or 0),
                str(user_dict.get("last_use_date") or "")
            )
        )
        s_conn.commit()
        s_conn.close()
    except Exception:
        pass

def is_cloud_db_connected() -> bool:
    """Checks whether PostgreSQL Cloud DB is actively connected."""
    if _active_db_url:
        return True
    try:
        conn, is_pg = get_db_connection()
        conn.close()
        return is_pg
    except Exception:
        return False

def get_db_connection():
    """Returns a connection object and a boolean (is_postgres)."""
    global _pg_warned, _active_db_url
    if DATABASE_URL:
        import psycopg2
        from psycopg2.extras import RealDictCursor
        candidate_urls = []
        if _active_db_url:
            candidate_urls.append(_active_db_url)
        for fallback_url in [SUPABASE_POOLER_URL, SUPABASE_DATABASE_URL, DATABASE_URL]:
            if fallback_url and fallback_url not in candidate_urls:
                candidate_urls.append(fallback_url)
        if "@dpg-" in DATABASE_URL and not ".render.com" in DATABASE_URL:
            ext_url = DATABASE_URL
            if "/movie_bot_bot" in ext_url:
                ext_url = ext_url.replace("/movie_bot_bot", ".oregon-postgres.render.com/movie_bot_bot")
                candidate_urls.append(ext_url)
        for url in candidate_urls:
            try:
                conn = psycopg2.connect(url, cursor_factory=RealDictCursor, connect_timeout=6)
                _active_db_url = url
                return conn, True
            except Exception as pg_err:
                print(f"Notice trying PostgreSQL host: {pg_err}")
        if not _pg_warned:
            print("PostgreSQL connection could not be established on candidate hosts. Using local SQLite + persistent JSON backup.")
            _pg_warned = True
    
    _ensure_local_sqlite_schema()
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn, False

def db_execute(sql: str, params: tuple = ()):
    """Executes a SQL command on PostgreSQL or SQLite with automatic parameter placeholder conversion."""
    conn, is_pg = get_db_connection()
    try:
        cursor = conn.cursor()
        if is_pg:
            pg_sql = sql.replace('?', '%s')
            cursor.execute(pg_sql, params)
        else:
            cursor.execute(sql, params)
        conn.commit()
    finally:
        conn.close()
    # Also mirror write to local SQLite if primary was PostgreSQL
    if is_pg:
        try:
            s_conn = sqlite3.connect(DB_FILE)
            s_cur = s_conn.cursor()
            s_cur.execute(sql, params)
            s_conn.commit()
            s_conn.close()
        except Exception:
            pass

def db_fetchone(sql: str, params: tuple = ()):
    """Fetches one record as dict from PostgreSQL or SQLite."""
    conn, is_pg = get_db_connection()
    try:
        cursor = conn.cursor()
        if is_pg:
            pg_sql = sql.replace('?', '%s')
            cursor.execute(pg_sql, params)
        else:
            cursor.execute(sql, params)
        row = cursor.fetchone()
        if row is not None:
            return dict(row)
        return None
    except Exception as e:
        print(f"db_fetchone notice: {e}")
        return None
    finally:
        conn.close()

def db_fetchall(sql: str, params: tuple = ()):
    """Fetches all records as a list of dicts from PostgreSQL or SQLite."""
    conn, is_pg = get_db_connection()
    try:
        cursor = conn.cursor()
        if is_pg:
            pg_sql = sql.replace('?', '%s')
            cursor.execute(pg_sql, params)
        else:
            cursor.execute(sql, params)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"db_fetchall notice: {e}")
        return []
    finally:
        conn.close()

processed_payments_set = set()
notified_payments_set = set()

def mark_payment_processed(txn_id: str, telegram_id: int, days: int) -> bool:
    """Returns True if freshly marked, False if already marked."""
    if not txn_id:
        return True
    s_id = str(txn_id).strip()
    if not s_id:
        return True
    if s_id in processed_payments_set:
        return False
    processed_payments_set.add(s_id)
    try:
        conn, is_pg = get_db_connection()
        try:
            cursor = conn.cursor()
            now_ts = int(time.time())
            if is_pg:
                cursor.execute(
                    "INSERT INTO processed_payments (txn_id, telegram_id, days, created_at) VALUES (%s, %s, %s, %s) ON CONFLICT (txn_id) DO NOTHING",
                    (s_id, telegram_id, days, now_ts)
                )
            else:
                cursor.execute(
                    "INSERT OR IGNORE INTO processed_payments (txn_id, telegram_id, days, created_at) VALUES (?, ?, ?, ?)",
                    (s_id, telegram_id, days, now_ts)
                )
            conn.commit()
            return True
        finally:
            conn.close()
    except Exception as e:
        print(f"Error marking payment processed {s_id}: {e}")
        return True

def get_payment_success_markup():
    keyboard = [
        [InlineKeyboardButton("🤖 Bot ទាញយកវីដេអូ", url="https://t.me/Downloadvideopro168_bot")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_payment_success_text(days: int = 30, expiry_str: str = "") -> str:
    expiry_info = f" (ផុតកំណត់៖ `{expiry_str}`)" if expiry_str else f" (រយៈពេល **{days} ថ្ងៃ**)"
    return (
        f"🎉 **ការទូទាត់ប្រាក់ទទួលបានជោគជ័យ!**\n\n"
        f"សូមអបអរសាទរ! គណនីរបស់អ្នកត្រូវបានដំឡើងជា **💎 Premium Member**{expiry_info} រួចរាល់ហើយបាទ។\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🎬 **លោកអ្នកអាចចាប់ផ្តើមប្រើប្រាស់ Bot បានភ្លាមៗ៖**\n"
        f"១. ផ្ញើលីងវីដេអូ (Kuaishou, TikTok, Facebook...) ឬ File វីដេអូ MP4\n"
        f"២. ចុច **✨ បង្កើត SRT ដោយស្វ័យប្រវត្ត (Auto-SRT)**\n"
        f"៣. ជ្រើសរើសសំឡេងដើម្បីបញ្ចូលសំឡេងជាភាសាខ្មែរភ្លាមៗ!\n\n"
        f"💡 **ជំនួយបន្ថែម**៖ ប្រសិនបើបងចង់ទាញយកវីដេអូរឿងជាមុន សូមចុចប៊ូតុង **«🤖 Bot ទាញយកវីដេអូ»** ខាងក្រោមបាទ!\n"
        f"━━━━━━━━━━━━━━━━━━━━"
    )

async def notify_payment_success(bot, telegram_id: int, days: int, qr_message_id: int = None, txn_id: str = None, force_notify: bool = False):
    """Deletes the QR code message and sends the interactive welcome / start dubbing menu."""
    qr_deleted = False
    if qr_message_id:
        try:
            await bot.delete_message(chat_id=telegram_id, message_id=qr_message_id)
            qr_deleted = True
            print(f"Deleted QR code message {qr_message_id} for user {telegram_id}")
        except Exception as e:
            print(f"Notice deleting QR message {qr_message_id}: {e}")

    notify_key = f"{telegram_id}:{qr_message_id}" if qr_message_id else (str(txn_id) if txn_id else None)
    if not force_notify and not qr_deleted:
        if notify_key and notify_key in notified_payments_set:
            return
        if txn_id and str(txn_id) in notified_payments_set:
            return
    if notify_key:
        notified_payments_set.add(notify_key)
    if txn_id:
        notified_payments_set.add(str(txn_id))

    # Fetch updated expiry
    user = get_user(telegram_id)
    expiry = (user.get("premium_until") or 0) if user else 0
    expiry_str = ""
    if expiry > 0:
        from datetime import datetime
        cambodia_expiry = expiry + 25200
        dt_object = datetime.utcfromtimestamp(cambodia_expiry)
        expiry_str = dt_object.strftime("%d/%m/%Y %H:%M:%S")

    success_msg = get_payment_success_text(days=days, expiry_str=expiry_str)
    markup = get_payment_success_markup()
    try:
        await bot.send_message(
            chat_id=telegram_id,
            text=success_msg,
            reply_markup=markup,
            parse_mode="Markdown"
        )
        print(f"Sent payment success message to User: {telegram_id}")
    except Exception as e:
        print(f"Failed to send payment success message: {e}")

def init_db():
    """Initializes database schema and ensures all user tables and startup users exist across PostgreSQL, SQLite, and USERS_CACHE."""
    _ensure_local_sqlite_schema()
    conn, is_pg = get_db_connection()
    try:
        cursor = conn.cursor()
        if is_pg:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    telegram_id BIGINT PRIMARY KEY,
                    is_premium INTEGER DEFAULT 0,
                    premium_until BIGINT DEFAULT 0,
                    custom_api_key TEXT DEFAULT '',
                    usage_count INTEGER DEFAULT 0,
                    last_use_date TEXT DEFAULT ''
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pending_payments (
                    md5 TEXT PRIMARY KEY,
                    telegram_id BIGINT,
                    message_id BIGINT,
                    days INTEGER,
                    created_at BIGINT
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS processed_payments (
                    txn_id TEXT PRIMARY KEY,
                    telegram_id BIGINT,
                    days INTEGER,
                    created_at BIGINT
                );
            """)
            conn.commit()
            print("PostgreSQL Cloud Database initialized successfully.")

        # Automatic Restoration / Seeding of Active Users on startup
        from datetime import datetime, timezone, timedelta
        tz = timezone(timedelta(hours=7))
        now = int(time.time())
        users_to_restore = [
            (860720256, '2026-10-01 15:46:00'),
            (461530924, '2026-10-02 20:46:00'),
            (5635670204, '2026-10-10 19:46:00'),
            (6714910409, '2026-10-10 21:46:00'),
            (8250089655, '2026-10-11 06:46:00'),
            (1210859941, '2026-10-11 23:46:00'),
            (1043240083, '2026-10-13 11:46:00'),  # Admin
            (6056606808, '2026-10-13 22:56:00'),
            (5751191500, '2026-10-10 15:10:00'),
            (1297893229, '2026-10-25 20:46:00'),
            (1237188612, '2026-10-26 13:46:00'),
            (6295271071, '2026-10-27 22:46:00'),
            (8014153230, '2026-10-28 09:46:00'),
            (2032555827, '2026-10-28 17:46:00'),
            (782109615, '2026-10-31 23:59:59'),
            (7937681909, '2026-10-17 23:59:59'),
            (6214896178, '2026-10-14 11:46:00'),  # 13 Days Premium
            (1076261221, '2026-12-27 17:46:00'),
            (7552264514, '2026-12-01 23:59:59')   # 30 Days Premium (Recovered)
        ]
        for uid, exp_str in users_to_restore:
            dt = datetime.strptime(exp_str, '%Y-%m-%d %H:%M:%S').replace(tzinfo=tz)
            ts = int(dt.timestamp())
            if ts > now:
                if is_pg:
                    cursor.execute("SELECT premium_until FROM users WHERE telegram_id = %s", (uid,))
                else:
                    cursor.execute("SELECT premium_until FROM users WHERE telegram_id = ?", (uid,))
                row = cursor.fetchone()
                if not row:
                    if is_pg:
                        cursor.execute("INSERT INTO users (telegram_id, is_premium, premium_until) VALUES (%s, 1, %s)", (uid, ts))
                    else:
                        cursor.execute("INSERT INTO users (telegram_id, is_premium, premium_until) VALUES (?, 1, ?)", (uid, ts))
                else:
                    prem_val = row["premium_until"] if isinstance(row, dict) else row[0]
                    if not prem_val or prem_val < ts:
                        if is_pg:
                            cursor.execute("UPDATE users SET is_premium = 1, premium_until = %s WHERE telegram_id = %s", (ts, uid))
                        else:
                            cursor.execute("UPDATE users SET is_premium = 1, premium_until = ? WHERE telegram_id = ?", (ts, uid))

        # Also restore active premium subscriptions from persistent JSON backup
        if os.path.exists("premium_users.json"):
            try:
                with open("premium_users.json", "r", encoding="utf-8") as bf:
                    b_items = json.load(bf)
                    for item in b_items:
                        b_uid = item.get("telegram_id")
                        b_ts = item.get("premium_until", 0)
                        if b_uid and b_ts > now:
                            if is_pg:
                                cursor.execute("SELECT premium_until FROM users WHERE telegram_id = %s", (b_uid,))
                            else:
                                cursor.execute("SELECT premium_until FROM users WHERE telegram_id = ?", (b_uid,))
                            b_row = cursor.fetchone()
                            if not b_row:
                                if is_pg:
                                    cursor.execute("INSERT INTO users (telegram_id, is_premium, premium_until) VALUES (%s, 1, %s)", (b_uid, b_ts))
                                else:
                                    cursor.execute("INSERT INTO users (telegram_id, is_premium, premium_until) VALUES (?, 1, ?)", (b_uid, b_ts))
                            else:
                                b_val = b_row["premium_until"] if isinstance(b_row, dict) else b_row[0]
                                if not b_val or b_val < b_ts:
                                    if is_pg:
                                        cursor.execute("UPDATE users SET is_premium = 1, premium_until = %s WHERE telegram_id = %s", (b_ts, b_uid))
                                    else:
                                        cursor.execute("UPDATE users SET is_premium = 1, premium_until = ? WHERE telegram_id = ?", (b_ts, b_uid))
            except Exception as b_err:
                print(f"Error restoring from premium_users.json: {b_err}")

        # Restore Custom API Keys for active users
        keys_to_restore = [
            (6214896178, 'AQ.Ab8RN6Jh9Uh7W8zgaow5SzCLG9AjeF-4NE3BarF2ulpwYMF43g')
        ]
        for uid, k in keys_to_restore:
            if is_pg:
                cursor.execute("UPDATE users SET custom_api_key = %s WHERE telegram_id = %s AND (custom_api_key IS NULL OR custom_api_key = '')", (k, uid))
            else:
                cursor.execute("UPDATE users SET custom_api_key = ? WHERE telegram_id = ? AND (custom_api_key IS NULL OR custom_api_key = '')", (k, uid))

        conn.commit()
        try:
            cursor.execute("SELECT txn_id FROM processed_payments")
            for r in cursor.fetchall():
                t_val = r["txn_id"] if isinstance(r, dict) else r[0]
                if t_val:
                    processed_payments_set.add(str(t_val))
        except Exception:
            pass

        # Load all users into USERS_CACHE and sync to local SQLite so lookups are 0ms and 100% outage-proof
        try:
            cursor.execute("SELECT * FROM users")
            for r in cursor.fetchall():
                d = dict(r)
                uid = int(d["telegram_id"])
                USERS_CACHE[uid] = d
                _sync_user_to_sqlite(d)
            print(f"Loaded {len(USERS_CACHE)} users into in-memory cache and local SQLite mirror.")
        except Exception as cache_err:
            print(f"Notice preloading USERS_CACHE: {cache_err}")
    except Exception as e:
        print(f"Error in init_db: {e}")
    finally:
        conn.close()

def add_user(telegram_id: int):
    """Adds a new user to the database (instantaneous if already cached)."""
    uid = int(telegram_id)
    if uid in USERS_CACHE:
        return
    USERS_CACHE[uid] = {
        "telegram_id": uid,
        "is_premium": 0,
        "premium_until": 0,
        "custom_api_key": "",
        "usage_count": 0,
        "last_use_date": ""
    }
    conn, is_pg = get_db_connection()
    try:
        cursor = conn.cursor()
        if is_pg:
            cursor.execute(
                "INSERT INTO users (telegram_id, is_premium, premium_until) VALUES (%s, 0, 0) ON CONFLICT (telegram_id) DO NOTHING",
                (uid,)
            )
        else:
            cursor.execute(
                "INSERT OR IGNORE INTO users (telegram_id, is_premium, premium_until) VALUES (?, 0, 0)",
                (uid,)
            )
        conn.commit()
    except Exception as e:
        print(f"Error adding user {uid}: {e}")
    finally:
        conn.close()
    _sync_user_to_sqlite(USERS_CACHE[uid])

def get_user(telegram_id: int):
    """Retrieves user details from in-memory cache first, then database/backup with lossless merging."""
    uid = int(telegram_id)
    cached = USERS_CACHE.get(uid)
    now = int(time.time())
    if cached and ((cached.get("premium_until") or 0) > now or cached.get("is_premium") == 1):
        return dict(cached)

    row = db_fetchone("SELECT * FROM users WHERE telegram_id = ?", (uid,))
    if row:
        # Merge with cached or backup if any has higher premium_until
        best_until = max(int(row.get("premium_until") or 0), int((cached or {}).get("premium_until") or 0))
        if best_until > now:
            row["premium_until"] = best_until
            row["is_premium"] = 1
        if not row.get("custom_api_key") and (cached or {}).get("custom_api_key"):
            row["custom_api_key"] = cached["custom_api_key"]
        USERS_CACHE[uid] = dict(row)
        _sync_user_to_sqlite(USERS_CACHE[uid])
        return dict(USERS_CACHE[uid])

    # Fallback check against premium_users.json in case of transient DB outage
    if os.path.exists("premium_users.json"):
        try:
            with open("premium_users.json", "r", encoding="utf-8") as bf:
                for item in json.load(bf):
                    if int(item.get("telegram_id") or 0) == uid:
                        b_ts = int(item.get("premium_until") or 0)
                        if b_ts > now:
                            recovered = {
                                "telegram_id": uid,
                                "is_premium": 1,
                                "premium_until": b_ts,
                                "custom_api_key": (cached or {}).get("custom_api_key", ""),
                                "usage_count": (cached or {}).get("usage_count", 0),
                                "last_use_date": (cached or {}).get("last_use_date", "")
                            }
                            USERS_CACHE[uid] = recovered
                            _sync_user_to_sqlite(recovered)
                            return dict(recovered)
        except Exception:
            pass

    if cached:
        return dict(cached)
    return None

def update_user_custom_api_key(telegram_id: int, api_key: str):
    """Updates the custom API key for a user."""
    uid = int(telegram_id)
    add_user(uid)
    if uid in USERS_CACHE:
        USERS_CACHE[uid]["custom_api_key"] = api_key
        _sync_user_to_sqlite(USERS_CACHE[uid])
    db_execute("UPDATE users SET custom_api_key = ? WHERE telegram_id = ?", (api_key, uid))

def update_user_quota(telegram_id: int, usage_count: int, last_date: str):
    """Updates the daily usage count and date for a user."""
    uid = int(telegram_id)
    add_user(uid)
    if uid in USERS_CACHE:
        USERS_CACHE[uid]["usage_count"] = usage_count
        USERS_CACHE[uid]["last_use_date"] = last_date
        _sync_user_to_sqlite(USERS_CACHE[uid])
    db_execute("UPDATE users SET usage_count = ?, last_use_date = ? WHERE telegram_id = ?", (usage_count, last_date, uid))

def save_premium_backup():
    """Saves active premium users to premium_users.json for permanent offline/restart recovery with lossless merging."""
    try:
        now = int(time.time())
        active_map = {}
        # 1. First preserve any existing users in backup file so transient DB outages never wipe users
        if os.path.exists("premium_users.json"):
            try:
                with open("premium_users.json", "r", encoding="utf-8") as bf:
                    b_items = json.load(bf)
                    for item in b_items:
                        b_uid = item.get("telegram_id")
                        b_ts = item.get("premium_until", 0)
                        if b_uid and (b_ts > now or b_ts == 0):
                            active_map[int(b_uid)] = int(b_ts)
            except Exception as bf_e:
                print(f"Notice loading premium_users.json: {bf_e}")

        # 2. Merge with USERS_CACHE
        for uid, u_dict in list(USERS_CACHE.items()):
            if u_dict.get("is_premium") == 1:
                until = int(u_dict.get("premium_until") or 0)
                if until > now or until == 0:
                    active_map[int(uid)] = max(active_map.get(int(uid), 0), until)
                    _sync_user_to_sqlite(u_dict)
                
        # 3. Merge with current database active users (keep whichever expiry is further in future)
        try:
            rows = db_fetchall("SELECT telegram_id, is_premium, premium_until, custom_api_key, usage_count, last_use_date FROM users WHERE is_premium = 1")
            for r in rows:
                uid = r.get("telegram_id")
                until = r.get("premium_until") or 0
                if uid and (until > now or until == 0):
                    existing = active_map.get(int(uid), 0)
                    best = max(existing, int(until))
                    active_map[int(uid)] = best
                    r["premium_until"] = best
                    USERS_CACHE[int(uid)] = dict(r)
                    _sync_user_to_sqlite(r)
        except Exception as db_e:
            print(f"Notice querying database in save_premium_backup: {db_e}")

        active = [{"telegram_id": k, "premium_until": v} for k, v in active_map.items()]
        with open("premium_users.json", "w", encoding="utf-8") as f:
            json.dump(active, f, indent=2)
        print(f"Saved {len(active)} active premium users to premium_users.json backup.")
    except Exception as e:
        print(f"Error saving premium backup: {e}")

def activate_user_premium(telegram_id: int, days: int = 1):
    """Activates premium status for a user starting from now or extends existing subscription."""
    uid = int(telegram_id)
    now = int(time.time())
    add_user(uid)
    user = get_user(uid)
    existing_until = (user.get("premium_until") or 0) if user else 0
    base_time = max(now, existing_until)
    new_expiry = base_time + (days * 86400)
    if uid not in USERS_CACHE:
        USERS_CACHE[uid] = {"telegram_id": uid, "custom_api_key": "", "usage_count": 0, "last_use_date": ""}
    USERS_CACHE[uid]["is_premium"] = 1
    USERS_CACHE[uid]["premium_until"] = new_expiry
    _sync_user_to_sqlite(USERS_CACHE[uid])
    db_execute("UPDATE users SET is_premium = 1, premium_until = ? WHERE telegram_id = ?", (new_expiry, uid))
    print(f"Premium activated until {new_expiry} for User ID: {uid}")
    save_premium_backup()

def deactivate_user_premium(telegram_id: int):
    """Deactivates premium status for a user."""
    uid = int(telegram_id)
    if uid in USERS_CACHE:
        USERS_CACHE[uid]["is_premium"] = 0
        USERS_CACHE[uid]["premium_until"] = 0
        _sync_user_to_sqlite(USERS_CACHE[uid])
    # Also remove from premium_users.json before saving backup
    if os.path.exists("premium_users.json"):
        try:
            with open("premium_users.json", "r", encoding="utf-8") as bf:
                b_items = [it for it in json.load(bf) if int(it.get("telegram_id") or 0) != uid]
            with open("premium_users.json", "w", encoding="utf-8") as wf:
                json.dump(b_items, wf, indent=2)
        except Exception:
            pass
    db_execute("UPDATE users SET is_premium = 0, premium_until = 0 WHERE telegram_id = ?", (uid,))
    save_premium_backup()

def is_user_premium(telegram_id: int) -> bool:
    uid = int(telegram_id)
    user = get_user(uid)
    if not user:
        add_user(uid)
        user = get_user(uid)
    
    if not user:
        return False
        
    now = int(time.time())
    expiry = user.get("premium_until", 0)
    if expiry is None:
        expiry = 0
        
    if expiry > 0:
        return expiry > now
    
    return user.get("is_premium", 0) == 1

def add_pending_payment(md5: str, telegram_id: int, message_id: int, days: int):
    """Stores a pending payment mapping of md5 -> telegram_id, message_id, days."""
    now_ts = int(time.time())
    conn, is_pg = get_db_connection()
    try:
        cursor = conn.cursor()
        if is_pg:
            cursor.execute(
                """INSERT INTO pending_payments (md5, telegram_id, message_id, days, created_at)
                   VALUES (%s, %s, %s, %s, %s)
                   ON CONFLICT (md5) DO UPDATE SET
                   telegram_id = EXCLUDED.telegram_id, message_id = EXCLUDED.message_id,
                   days = EXCLUDED.days, created_at = EXCLUDED.created_at""",
                (md5, telegram_id, message_id, days, now_ts)
            )
        else:
            cursor.execute(
                "INSERT OR REPLACE INTO pending_payments (md5, telegram_id, message_id, days, created_at) VALUES (?, ?, ?, ?, ?)",
                (md5, telegram_id, message_id, days, now_ts)
            )
        conn.commit()
    except Exception as e:
        print(f"Error adding pending payment {md5}: {e}")
    finally:
        conn.close()

def get_pending_payment(md5: str):
    """Retrieves a pending payment by md5."""
    return db_fetchone("SELECT * FROM pending_payments WHERE md5 = ?", (md5,))

def get_latest_pending_payment(telegram_id: int):
    """Retrieves the latest pending payment for a telegram_id."""
    return db_fetchone("SELECT md5, message_id, days FROM pending_payments WHERE telegram_id = ? ORDER BY created_at DESC LIMIT 1", (telegram_id,))

def delete_pending_payment(md5: str):
    """Deletes a pending payment from the database."""
    db_execute("DELETE FROM pending_payments WHERE md5 = ?", (md5,))

def get_premium_status_text(telegram_id: int) -> str:
    user = get_user(telegram_id)
    if not user:
        return "❌ **Normal User** (មិនទាន់មាន Premium)"
        
    from datetime import datetime
    now = int(time.time())
    expiry = user.get("premium_until", 0)
    if expiry is None:
        expiry = 0
    
    if expiry > 0:
        if expiry > now:
            # Convert to Cambodia local time (UTC+7)
            cambodia_expiry = expiry + 25200
            dt_object = datetime.utcfromtimestamp(cambodia_expiry)
            expiry_str = dt_object.strftime("%d/%m/%Y %H:%M:%S")
            return f"💎 **Premium Member** (ប្រើប្រាស់បានរហូតដល់៖ `{expiry_str}`)"
        else:
            return "❌ **Normal User** (មិនទាន់មាន Premium - គម្រោងមុនបានផុតកំណត់)"
            
    if user.get("is_premium", 0) == 1:
        return "💎 **Premium Member** (ពេញជីវិត)"
    return "❌ **Normal User** (មិនទាន់មាន Premium)"

# Track check counts per transaction for testing simulation
test_check_counts = {}

async def call_bakong_api(khqr_string: str, txn_id: str) -> str:
    """Calls the real NBC Bakong Open API check transaction endpoint using MD5 hash of the KHQR string."""
    import hashlib
    md5_hash = hashlib.md5(khqr_string.encode('utf-8')).hexdigest()
    return await call_bakong_api_by_md5(md5_hash)

async def call_bakong_api_by_md5(md5_hash: str) -> str:
    """Calls the real NBC Bakong Open API check transaction endpoint directly by MD5 hash."""
    url = "https://api-bakong.nbc.gov.kh/v1/check_transaction_by_md5"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {BAKONG_API_TOKEN}"
    }
    payload = {"md5": md5_hash}
    try:
        import httpx
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            if response.status_code == 200:
                res_data = response.json()
                code = res_data.get("responseCode")
                data = res_data.get("data")
                if (code == 0 or code == "0") and data:
                    print(f"NBC Bakong API confirmed transaction MD5 {md5_hash}: SUCCESS")
                    return "SUCCESS"
    except Exception as e:
        print(f"Error calling NBC Bakong API by MD5 {md5_hash}: {e}")
    return "PENDING"

async def check_payment_and_update(telegram_id: int, transaction_id: str, message_id: int, bot, days: int = 1, force_notify: bool = False) -> str:
    """Calls API and updates the bot UI if status changes from PENDING."""
    if not transaction_id:
        if is_user_premium(telegram_id):
            if force_notify:
                await notify_payment_success(bot, telegram_id, days, message_id, force_notify=True)
            return "SUCCESS"
        return "PENDING"

    if transaction_id in processed_payments_set:
        await notify_payment_success(bot, telegram_id, days, message_id, txn_id=transaction_id, force_notify=force_notify)
        return "SUCCESS"

    lock = txn_locks.setdefault(transaction_id, asyncio.Lock())
    async with lock:
        if transaction_id in processed_payments_set:
            await notify_payment_success(bot, telegram_id, days, message_id, txn_id=transaction_id, force_notify=force_notify)
            return "SUCCESS"

        is_md5 = len(transaction_id) == 32
        status = "PENDING"
        
        try:
            # 1. First priority: Check JLA Payway check-payment-status
            try:
                from curl_cffi.requests import AsyncSession
                async with AsyncSession() as session:
                    jla_resp = await session.post(
                        f"{JLA_PAYWAY_BASE_URL}/api/check-payment-status",
                        json={"tran_id": transaction_id},
                        impersonate="chrome",
                        timeout=12
                    )
                    if jla_resp.status_code == 200:
                        jla_json = jla_resp.json()
                        if is_jla_transaction_approved(jla_json):
                            print(f"JLA Payway API confirmed transaction {transaction_id}: SUCCESS")
                            status = "SUCCESS"
            except Exception as jla_err:
                print(f"Error checking JLA Payway API for {transaction_id}: {jla_err}")

            # 2. Second priority: Check payment-system.dev check_md5 API if not yet confirmed
            if status != "SUCCESS":
                try:
                    from curl_cffi.requests import AsyncSession
                    async with AsyncSession() as session:
                        ps_url = f"https://www.payment-system.dev/api/v1/?type=check_md5&api_token={PAYMENT_SYSTEM_API_TOKEN}&md5={transaction_id}"
                        ps_resp = await session.get(ps_url, impersonate="chrome", timeout=10)
                        if ps_resp.status_code == 200:
                            ps_json = ps_resp.json()
                            if ps_json.get("status") in ["success", "paid", "SUCCESS", "PAID"]:
                                print(f"payment-system.dev confirmed transaction {transaction_id}: SUCCESS")
                                status = "SUCCESS"
                except Exception as ps_err:
                    pass

            # 3. Third priority: Check NBC Bakong Open API if applicable
            if status != "SUCCESS" and len(transaction_id) == 32:
                try:
                    bakong_status = await call_bakong_api_by_md5(transaction_id)
                    if bakong_status == "SUCCESS":
                        status = "SUCCESS"
                except Exception as b_err:
                    pass

            # 4. Fallback: Bakong check by generating original khqr string if legacy
            if status != "SUCCESS" and not is_md5 and not transaction_id.startswith("TL"):
                price_map = {15: 3.99, 30: 5.00, 90: 9.99}
                price = price_map.get(days, 3.99)
                khqr_string = generate_khqr_string(
                    account_id=BAKONG_ACCOUNT_ID,
                    name=BAKONG_ACCOUNT_NAME,
                    city=BAKONG_CITY,
                    amount=price,
                    txn_id=transaction_id
                )
                status = await call_bakong_api(khqr_string, transaction_id)
                
            if status == "SUCCESS":
                is_fresh = mark_payment_processed(transaction_id, telegram_id, days)
                if is_fresh:
                    activate_user_premium(telegram_id, days=days)
                delete_pending_payment(transaction_id)
                if message_id:
                    try:
                        db_execute("DELETE FROM pending_payments WHERE telegram_id = ? AND message_id = ?", (telegram_id, message_id))
                    except Exception:
                        pass
                active_payments.pop(telegram_id, None)
                await notify_payment_success(bot, telegram_id, days, message_id, txn_id=transaction_id, force_notify=force_notify)
        except Exception as general_err:
            print(f"General error in check_payment_and_update: {general_err}")
                
    return status

async def payment_polling_task(telegram_id: int, transaction_id: str, message_id: int, bot, days: int = 1):
    """Smart polling job with dynamic interval delays."""
    start_time = time.time()
    user_pay = active_payments.get(telegram_id)
    if not user_pay:
        return
    manual_event = user_pay.get("manual_event")
    
    try:
        while True:
            elapsed = time.time() - start_time
            if elapsed >= 1200:
                try:
                    if message_id:
                        await bot.delete_message(chat_id=telegram_id, message_id=message_id)
                except Exception:
                    pass
                try:
                    if transaction_id:
                        delete_pending_payment(transaction_id)
                except Exception:
                    pass
                try:
                    await bot.send_message(
                        chat_id=telegram_id,
                        text="⏳ **ការទូទាត់ប្រាក់បានហួសកំណត់ (Expired)!**\n\nរយៈពេល ២០ នាទីសម្រាប់ការបង់ប្រាក់បានបញ្ចប់។ ប្រសិនបើចង់ទិញគម្រោង Premium ម្តងទៀត សូមប្រើប្រាស់ Command /start ឡើងវិញបាទ។",
                        parse_mode="Markdown"
                    )
                except Exception as e:
                    print(f"Auto-delete failed to send expired notice: {e}")
                break
                
            if elapsed < 60:
                interval = 6
            elif elapsed < 180:
                interval = 10
            elif elapsed < 600:
                interval = 15
            else:
                interval = 30
                
            status = await check_payment_and_update(telegram_id, transaction_id, message_id, bot, days=days)
            if status in ["SUCCESS", "FAILED", "EXPIRED"]:
                break
                
            if manual_event:
                try:
                    await asyncio.wait_for(manual_event.wait(), timeout=interval)
                    manual_event.clear()
                except asyncio.TimeoutError:
                    pass
            else:
                await asyncio.sleep(interval)
    except asyncio.CancelledError:
        pass
    finally:
        if telegram_id in active_payments and active_payments[telegram_id].get("txn_id") == transaction_id:
            del active_payments[telegram_id]

def start_payment_polling(telegram_id: int, transaction_id: str, message_id: int, bot, days: int = 1):
    """Launches the payment polling job in the background."""
    cancel_active_payment(telegram_id, delete_db=False)
    manual_event = asyncio.Event()
    task = asyncio.create_task(payment_polling_task(telegram_id, transaction_id, message_id, bot, days=days))
    active_payments[telegram_id] = {
        "txn_id": transaction_id,
        "message_id": message_id,
        "days": days,
        "task": task,
        "manual_event": manual_event,
        "cancelled": False
    }

def cancel_active_payment(telegram_id: int, delete_db: bool = True):
    """Cancels any background polling tasks for the user."""
    if telegram_id in active_payments:
        payment = active_payments[telegram_id]
        if isinstance(payment, dict):
            if "task" in payment:
                try:
                    payment["task"].cancel()
                except Exception:
                    pass
            if delete_db:
                txn_id = payment.get("txn_id")
                if txn_id:
                    try:
                        delete_pending_payment(txn_id)
                    except Exception:
                        pass
        active_payments.pop(telegram_id, None)

async def trigger_manual_check(telegram_id: int, transaction_id: str, message_id: int, bot, days: int = 1) -> bool:
    """Wakes up the sleeping background task to run check immediately."""
    if telegram_id not in active_payments:
        return False
    status = await check_payment_and_update(telegram_id, transaction_id, message_id, bot, days=days)
    if status == "PENDING" and telegram_id in active_payments:
        active_payments[telegram_id]["manual_event"].set()
    return True

# Bot handlers
def get_welcome_text(user_id, status_override=None):
    status_text = status_override if status_override else get_premium_status_text(user_id)
    return (
        f"សួស្តី! ខ្ញុំជា Bot បញ្ចូលសំឡេងខ្មែរ (Dubbing) 🎥🤖\n\n"
        f"📋 ស្ថានភាព៖ {status_text}\n\n"
        "**របៀបប្រើប្រាស់៖**\n"
        "១. ផ្ញើលីង Kuaishou (ឬ File វីដេអូ)\n"
        "២. ចុច បង្កើត SRT ដោយស្វ័យប្រវត្ត\n\n"
        "💡 **គន្លឹះសំខាន់**៖ ប្រព័ន្ធប្តូរសំឡេង ប្រុស-ស្រី ដោយស្វ័យប្រវត្តិ (Auto-Switch) ទៅតាម Tag `[ប្រុស]` ឬ `[ស្រី]` នៅក្នុងអត្ថបទ SRT របស់បងបាទ!"
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for /start command."""
    user_id = update.message.from_user.id
    user_data[user_id] = {"video": None, "srt_text": None, "messages_to_delete": []}
    
    # Check if user has any pending payment to verify automatically
    try:
        row = get_latest_pending_payment(user_id)
        if row:
            p_md5 = row.get("md5") if isinstance(row, dict) else row[0]
            p_msg_id = row.get("message_id") if isinstance(row, dict) else row[1]
            p_days = row.get("days") if isinstance(row, dict) else row[2]
            await check_payment_and_update(user_id, p_md5, p_msg_id, context.bot, days=p_days)
    except Exception as e:
        print(f"Error checking pending payment on /start: {e}")
    
    # Check premium status
    premium = is_user_premium(user_id)
    welcome_text = get_welcome_text(user_id)
    
    if not premium:
        keyboard = [
            [InlineKeyboardButton("💎 ទិញគម្រោង Premium", callback_data="buy_premium")],
            [InlineKeyboardButton("🤖 Bot ទាញយកវីដេអូ", url="https://t.me/Downloadvideopro168_bot")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        keyboard = [
            [InlineKeyboardButton("🤖 Bot ទាញយកវីដេអូ", url="https://t.me/Downloadvideopro168_bot")]
        ]
        # Only show reset button for Admin (for testing purposes)
        if user_id == 1043240083:
            keyboard.append([InlineKeyboardButton(text="🔄 Reset Status ទៅជា Normal វិញ (Admin Only)", callback_data="reset_test_status")])
        await update.message.reply_text(welcome_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def process_dubbing(user_id):
    """Main pipeline for processing video dubbing."""
    video_path = user_data[user_id]["video"]
    srt_content = user_data[user_id].get("srt_text") or ""
    output_video_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_output.mp4")
    
    # Auto-detect if SRT contains Chinese characters and translate to Khmer
    if srt_content and re.search(r'[\u4e00-\u9fff]', srt_content):
        print(f"Chinese characters found in SRT for user {user_id}. Auto-translating to Khmer...")
        db_user = get_user(user_id)
        user_key = db_user.get("custom_api_key") if db_user else None
        if not (user_key and user_key.strip()):
            user_key = DEFAULT_SYSTEM_API_KEY
        if user_key and user_key.strip():
            try:
                translated_srt = await translate_srt_to_khmer(srt_content, user_key.strip(), False)
                if translated_srt and len(translated_srt.strip()) > 0 and parse_srt_content(translated_srt):
                    srt_content = translated_srt
                    user_data[user_id]["srt_text"] = srt_content
                    print("Auto-translation in process_dubbing succeeded.")
            except Exception as trans_err:
                print(f"Auto-translation in process_dubbing failed: {trans_err}")
                
    # 1. Parse SRT
    video_duration = get_video_duration(video_path) if video_path else 0.0
    subtitles = parse_srt_content(srt_content, max_duration_sec=video_duration)
    if not subtitles:
        # Safety fallback: Try reading auto_srt_disk if present
        auto_srt_disk = user_data[user_id].get("srt_path") or os.path.join(DOWNLOAD_DIR, f"{user_id}_auto_generated.srt")
        if os.path.exists(auto_srt_disk):
            try:
                with open(auto_srt_disk, "r", encoding="utf-8", errors="replace") as f_disk:
                    subtitles = parse_srt_content(f_disk.read(), max_duration_sec=video_duration)
            except Exception:
                pass
    if not subtitles:
        raise Exception("មិនអាចស្វែងរក timing ឬ text ក្នុង File/Text SRT បានទេ។")
        
    # Create a directory to store temporary audio clips
    user_clips_dir = os.path.join(DOWNLOAD_DIR, f"{user_id}_clips")
    os.makedirs(user_clips_dir, exist_ok=True)
    
    # Double safety net: Ensure every subtitle has acoustic gender tag if missing
    has_any_tag = any(re.search(r'[\(\[]\s*(ប្រុស|ស្រី|male|female)\s*[\)\]]', sub.get('text', ''), re.IGNORECASE) for sub in subtitles)
    if not has_any_tag:
        orig_audio = os.path.join(DOWNLOAD_DIR, f"{user_id}_original_bgm.mp3")
        if not os.path.exists(orig_audio):
            orig_audio = video_path
        if orig_audio and os.path.exists(orig_audio):
            print(f"Subtitles have no gender tags. Auto-detecting character gender via acoustic pitch...")
            subtitles = await asyncio.to_thread(tag_subtitles_list_with_acoustic_pitch, orig_audio, subtitles)
    
    try:
        # 2. Generate voices for each subtitle concurrently (skip empty lines)
        default_voice = user_data[user_id].get("default_voice", "female")
        sem = asyncio.Semaphore(4)
        
        successful_clips = 0
        total_clips = 0
        
        async def generate_voice_worker(clean_text, voice, clip_path, rate, target_dur_ms):
            nonlocal successful_clips, total_clips
            async with sem:
                await asyncio.sleep(0.02)
                res = await generate_voice_file(clean_text, voice, clip_path, rate)
                total_clips += 1
                if res:
                    successful_clips += 1
                    # Fine-tune duration using atempo to match the character's mouth movement!
                    await sync_clip_to_duration(clip_path, target_dur_ms)
                return res
                
        tasks = []
        for i, sub in enumerate(subtitles):
            voice, clean_text = detect_voice_and_clean_text(sub['text'], default_voice=default_voice)
            if clean_text.strip() and re.search(r'[\u4e00-\u9fff]', clean_text):
                clean_text = await inline_translate_text_to_khmer(clean_text)
            if clean_text.strip():
                char_count = len(clean_text)
                mouth_dur_ms = max(400, sub['end_ms'] - sub['start_ms'])
                if i < len(subtitles) - 1:
                    next_start = subtitles[i + 1]['start_ms']
                    gap_ms = next_start - sub['start_ms']
                    if gap_ms > 0:
                        target_dur_ms = min(mouth_dur_ms, gap_ms - 50)
                        target_dur_ms = max(350, target_dur_ms)
                    else:
                        target_dur_ms = mouth_dur_ms
                else:
                    target_dur_ms = mouth_dur_ms
                
                # Natural Edge-TTS Khmer rate is ~11.0 characters per second
                estimated_natural_dur_ms = (char_count / 11.0) * 1000
                
                rate = "+0%"
                if target_dur_ms > 0 and estimated_natural_dur_ms > target_dur_ms:
                    ratio = estimated_natural_dur_ms / target_dur_ms
                    speedup_pct = int((ratio - 1.0) * 100)
                    speedup_pct = min(35, max(0, speedup_pct))  # Cap at +35% for clear, natural speech
                    if speedup_pct > 0:
                        rate = f"+{speedup_pct}%"
                elif target_dur_ms > 0 and estimated_natural_dur_ms < target_dur_ms * 0.75:
                    ratio = estimated_natural_dur_ms / target_dur_ms
                    slowdown_pct = int((1.0 - ratio) * 100)
                    slowdown_pct = min(15, max(0, slowdown_pct))
                    if slowdown_pct > 0:
                        rate = f"-{slowdown_pct}%"
                        
                clip_path = os.path.join(user_clips_dir, f"clip_{i}.wav")
                sub['audio_path'] = clip_path
                tasks.append(generate_voice_worker(clean_text, voice, clip_path, rate, target_dur_ms))
            else:
                sub['audio_path'] = None
            
        if tasks:
            await asyncio.gather(*tasks)
            if total_clips > 0 and successful_clips == 0:
                raise Exception("❌ មិនអាចបង្កើតសំឡេងបានទេ (សេវាសំឡេង AI មិនឆ្លើយតប)។ សូមព្យាយាមម្តងទៀត!")
        
        # 3. Mix timeline using Pydub
        video_duration = get_video_duration(video_path)
        mixed_audio_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_dubbed.wav")
        keep_bgm = user_data[user_id].get("keep_bgm", True)
        await asyncio.to_thread(mix_audio_timeline, subtitles, video_path, video_duration, mixed_audio_path, user_id, keep_bgm)
        
        # 4. Merge audio into video using FFmpeg
        merge_success = await asyncio.to_thread(merge_video_audio, video_path, mixed_audio_path, output_video_path)
        
        # Cleanup intermediate files
        if os.path.exists(mixed_audio_path):
            os.remove(mixed_audio_path)
            
        if not merge_success or not os.path.exists(output_video_path):
            raise Exception("FFmpeg merge execution failed.")
            
        return output_video_path
        
    finally:
        if os.path.exists(user_clips_dir):
            shutil.rmtree(user_clips_dir, ignore_errors=True)

async def process_dubbing_audio(user_id, keep_bgm=True, query=None, context=None, voice_label=""):
    """Main pipeline for generating dubbed audio track only with progress updates."""
    video_path = user_data[user_id]["video"]
    srt_content = user_data[user_id].get("srt_text") or ""
    import time
    output_audio_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_dubbed_final_{int(time.time())}.mp3")
    
    # Auto-detect if SRT contains Chinese characters and translate to Khmer
    if srt_content and re.search(r'[\u4e00-\u9fff]', srt_content):
        print(f"Chinese characters found in SRT for user {user_id}. Auto-translating to Khmer before dubbing...")
        db_user = get_user(user_id)
        user_key = db_user.get("custom_api_key") if db_user else None
        if not (user_key and user_key.strip()):
            user_key = DEFAULT_SYSTEM_API_KEY
        if user_key and user_key.strip():
            try:
                if query and voice_label:
                    try:
                        await query.edit_message_text(
                            f"✅ បានជ្រើសរើស៖ {voice_label}\n"
                            "🔄 កំពុងបកប្រែ Subtitle ពីភាសាចិនទៅខ្មែរដោយស្វ័យប្រវត្ត..."
                        )
                    except Exception:
                        pass
                translated_srt = await translate_srt_to_khmer(srt_content, user_key.strip(), False)
                if translated_srt and len(translated_srt.strip()) > 0 and parse_srt_content(translated_srt):
                    srt_content = translated_srt
                    user_data[user_id]["srt_text"] = srt_content
                    print("Auto-translation in process_dubbing_audio succeeded.")
            except Exception as trans_err:
                print(f"Auto-translation in process_dubbing_audio failed: {trans_err}")

    # 1. Parse SRT
    video_duration = get_video_duration(video_path) if video_path else 0.0
    subtitles = parse_srt_content(srt_content, max_duration_sec=video_duration)
    if not subtitles:
        # Safety fallback: Try reading auto_srt_disk if present
        auto_srt_disk = user_data[user_id].get("srt_path") or os.path.join(DOWNLOAD_DIR, f"{user_id}_auto_generated.srt")
        if os.path.exists(auto_srt_disk):
            try:
                with open(auto_srt_disk, "r", encoding="utf-8", errors="replace") as f_disk:
                    subtitles = parse_srt_content(f_disk.read(), max_duration_sec=video_duration)
            except Exception:
                pass
    if not subtitles:
        raise Exception("មិនអាចស្វែងរក timing ឬ text ក្នុង File/Text SRT បានទេ។")
    
    # Sort subtitles chronologically to guarantee correct lookahead indexing
    subtitles = sorted(subtitles, key=lambda s: s['start_ms'])
        
    user_clips_dir = os.path.join(DOWNLOAD_DIR, f"{user_id}_clips")
    os.makedirs(user_clips_dir, exist_ok=True)
    
    # Double safety net: Ensure every subtitle has acoustic gender tag if missing
    has_any_tag = any(re.search(r'[\(\[]\s*(ប្រុស|ស្រី|male|female)\s*[\)\]]', sub.get('text', ''), re.IGNORECASE) for sub in subtitles)
    if not has_any_tag:
        orig_audio = os.path.join(DOWNLOAD_DIR, f"{user_id}_original_bgm.mp3")
        if not os.path.exists(orig_audio):
            orig_audio = user_data[user_id].get("video")
        if orig_audio and os.path.exists(orig_audio):
            print(f"Subtitles have no gender tags in audio mode. Auto-detecting character gender via acoustic pitch...")
            subtitles = await asyncio.to_thread(tag_subtitles_list_with_acoustic_pitch, orig_audio, subtitles)
    
    try:
        # 2. Generate voices concurrently
        default_voice = user_data[user_id].get("default_voice", "female")
        tasks = []
        
        # Filter subtitles to only those with actual text for TTS generation
        subtitles_to_generate = []
        for i, sub in enumerate(subtitles):
            voice, clean_text = detect_voice_and_clean_text(sub['text'], default_voice=default_voice)
            if clean_text.strip() and re.search(r'[\u4e00-\u9fff]', clean_text):
                clean_text = await inline_translate_text_to_khmer(clean_text)
            sub['voice'] = voice
            sub['clean_text'] = clean_text
            if clean_text.strip():
                subtitles_to_generate.append((i, sub))
            else:
                sub['audio_path'] = None

        # Progress tracking variables
        completed_tts = 0
        successful_tts = 0
        total_tts = len(subtitles_to_generate)
        last_percent = 0
        
        # Limit concurrent TTS connection requests to 4 with slight staggering
        sem = asyncio.Semaphore(4)
        
        async def generate_voice_with_progress(text, voice, path, rate="+0%", target_dur_ms=0):
            nonlocal completed_tts, last_percent, successful_tts
            async with sem:
                await asyncio.sleep(0.02)
                success = await generate_voice_file(text, voice, path, rate=rate)
                if success:
                    successful_tts += 1
                    # Fine-tune audio duration using FFmpeg atempo to synchronize with character mouth movements!
                    if target_dur_ms > 0:
                        await sync_clip_to_duration(path, target_dur_ms)
                else:
                    # If silence fallback was successfully written to path, allow it to continue
                    if not (os.path.exists(path) and os.path.getsize(path) > 0):
                        raise Exception(f"ជំនាន់សំឡេងបរាជ័យលើអត្ថបទ៖ '{text}' (សូមព្យាយាមម្តងទៀត)")
                    
            completed_tts += 1
            if query and voice_label:
                # Calculate progress from 5% to 75%
                percent = 5 + int((completed_tts / max(1, total_tts)) * 70)
                # Only update Telegram message every 10% change to avoid rate limits
                if percent >= last_percent + 10 or completed_tts == total_tts:
                    last_percent = percent
                    try:
                        await query.edit_message_text(
                            f"✅ បានជ្រើសរើស៖ {voice_label}\n"
                            f"⏳ កំពុងដំណើរការបង្កើត File សំឡេងខ្មែរ... {percent}%"
                        )
                    except Exception:
                        pass
                        
        for idx, (i, sub) in enumerate(subtitles_to_generate):
            char_count = len(sub['clean_text'])
            mouth_dur_ms = max(400, sub['end_ms'] - sub['start_ms'])
            
            # Determine maximum allowed duration so speech strictly fits character mouth movement
            if i < len(subtitles) - 1:
                next_start = subtitles[i + 1]['start_ms']
                gap_ms = next_start - sub['start_ms']
                if gap_ms > 0:
                    target_dur_ms = min(mouth_dur_ms, gap_ms - 50)
                    target_dur_ms = max(350, target_dur_ms)
                else:
                    target_dur_ms = mouth_dur_ms
            else:
                target_dur_ms = mouth_dur_ms
                
            # Natural Edge-TTS Khmer rate is ~11.0 characters per second
            estimated_natural_dur_ms = (char_count / 11.0) * 1000
            
            rate = "+0%"
            if target_dur_ms > 0 and estimated_natural_dur_ms > target_dur_ms:
                ratio = estimated_natural_dur_ms / target_dur_ms
                speedup_pct = int((ratio - 1.0) * 100)
                speedup_pct = min(35, max(0, speedup_pct))  # Cap at +35% for clear, natural speech
                if speedup_pct > 0:
                    rate = f"+{speedup_pct}%"
            elif target_dur_ms > 0 and estimated_natural_dur_ms < target_dur_ms * 0.75:
                ratio = estimated_natural_dur_ms / target_dur_ms
                slowdown_pct = int((1.0 - ratio) * 100)
                slowdown_pct = min(15, max(0, slowdown_pct))
                if slowdown_pct > 0:
                    rate = f"-{slowdown_pct}%"
                    
            clip_path = os.path.join(user_clips_dir, f"clip_{i}.wav")
            sub['audio_path'] = clip_path
            tasks.append(generate_voice_with_progress(sub['clean_text'], sub['voice'], clip_path, rate=rate, target_dur_ms=target_dur_ms))
            
        if tasks:
            await asyncio.gather(*tasks)
            if total_tts > 0 and successful_tts == 0:
                raise Exception("❌ មិនអាចបង្កើតសំឡេងបានទេ (សេវាសំឡេង AI មិនឆ្លើយតប)។ សូមព្យាយាមម្តងទៀតនៅពេលបន្តិចក្រោយ!")
        
        # Update progress to 80% for Mixing timeline stage
        if query and voice_label:
            try:
                await query.edit_message_text(
                    f"✅ បានជ្រើសរើស៖ {voice_label}\n"
                    f"⏳ កំពុងលាយសំឡេងខ្មែរ ជាមួយភ្លេងដើម (BGM)... 80%"
                )
            except Exception:
                pass
        
        # 3. Mix timeline
        video_duration = get_video_duration(video_path)
        mixed_audio_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_temp_mixed.wav")
        # Run pydub mixing in a thread to keep the event loop non-blocking
        await asyncio.to_thread(mix_audio_timeline, subtitles, video_path, video_duration, mixed_audio_path, user_id, keep_bgm)
        
        # Update progress to 95% for MP3 compression stage
        if query and voice_label:
            try:
                await query.edit_message_text(
                    f"✅ បានជ្រើសរើស៖ {voice_label}\n"
                    f"⏳ កំពុងបង្រួមឯកសារសំឡេងជា MP3... 95%"
                )
            except Exception:
                pass
        
        # Convert WAV to MP3 using FFmpeg (highly compressed, 1-2MB size!)
        cmd = [
            "ffmpeg", "-y",
            "-threads", "0",
            "-i", mixed_audio_path,
            "-codec:a", "libmp3lame",
            "-b:a", "128k",
            output_audio_path
        ]
        await asyncio.to_thread(subprocess.run, cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        
        if os.path.exists(mixed_audio_path):
            os.remove(mixed_audio_path)
            
        if not os.path.exists(output_audio_path):
            raise Exception("Failed to generate dubbed MP3 file.")
            
        output_audio_path = ensure_telegram_audio_size_limit(output_audio_path)
            
        return output_audio_path
        
    finally:
        if os.path.exists(user_clips_dir):
            shutil.rmtree(user_clips_dir, ignore_errors=True)

def cleanup_user_files(user_id):
    """Deletes temporary input and output files for a user."""
    if user_id in user_data:
        # Remove input video
        if user_data[user_id]["video"] and os.path.exists(user_data[user_id]["video"]):
            try:
                os.remove(user_data[user_id]["video"])
            except Exception as e:
                print(f"Error removing input video: {e}")
                
        # Remove any user-specific files in DOWNLOAD_DIR
        for filename in os.listdir(DOWNLOAD_DIR):
            if filename.startswith(f"{user_id}_"):
                file_path = os.path.join(DOWNLOAD_DIR, filename)
                try:
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                except Exception as e:
                    print(f"Error removing temp file {filename}: {e}")
                
        user_data[user_id] = {"video": None, "srt_text": None}

def extract_subtitles_from_video(video_path, srt_path):
    """Attempts to extract the first subtitle stream from the video to a .srt file."""
    cmd = [
        "ffmpeg", "-y",
        "-threads", "0",
        "-i", video_path,
        "-map", "0:s:0",
        srt_path
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        if os.path.exists(srt_path) and os.path.getsize(srt_path) > 0:
            return True
        return False
    except Exception as e:
        print(f"Subtitles extraction skipped/failed: {e}")
        return False

def scrape_kuaishou_direct_url(url):
    """Scrapes the Kuaishou webpage to find direct MP4 CDN links."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
            
            # Find all potential MP4 URLs
            all_urls = re.findall(r'(https?://[^\s"\'\\]+?\.mp4[^\s"\'\\]*)', html)
            
            direct_mp4s = []
            for u in all_urls:
                clean_u = u.replace('\\', '')
                if 'hls-ts' not in clean_u and '.m3u8' not in clean_u and '.ts' not in clean_u:
                    if clean_u not in direct_mp4s:
                        direct_mp4s.append(clean_u)
            
            if direct_mp4s:
                return direct_mp4s[0]
    except Exception as e:
        print(f"Failed to scrape direct Kuaishou URL: {e}")
    return None

def download_tiktok_via_tikwm(url, output_path):
    """Downloads a TikTok video using the TikWM API."""
    import urllib.request
    import urllib.parse
    import json
    import shutil
    
    print(f"Attempting to download TikTok video via TikWM API for: {url}")
    api_url = "https://www.tikwm.com/api/"
    try:
        data = urllib.parse.urlencode({"url": url}).encode("utf-8")
        req = urllib.request.Request(api_url, data=data, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            if res.get("code") == 0 and "data" in res and "play" in res["data"]:
                play_url = res["data"]["play"]
                print(f"TikWM API lookup successful! Downloading video from CDN...")
                
                # Download the direct video URL
                dl_req = urllib.request.Request(play_url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(dl_req, timeout=30) as dl_resp, open(output_path, 'wb') as out_file:
                    shutil.copyfileobj(dl_resp, out_file)
                
                if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                    print("TikTok TikWM download complete.")
                    return True
            else:
                print(f"TikWM API returned error: {res.get('msg')}")
    except Exception as e:
        print(f"TikWM API download failed: {e}")
    return False

def download_kuaishou_video(url, output_path):
    """Downloads a video from a Kuaishou or TikTok link by scraping or using yt-dlp."""
    # Step 1: Try scraping direct MP4 URL first only if it is a Kuaishou link
    is_kuaishou = "kuaishou.com" in url.lower() or "kwaixiaodian.com" in url.lower()
    is_tiktok = "tiktok.com" in url.lower()
    
    if is_kuaishou:
        print(f"Attempting to scrape direct video link for: {url}")
        direct_url = scrape_kuaishou_direct_url(url)
        if direct_url:
            max_retries = 3
            for attempt in range(1, max_retries + 1):
                try:
                    print(f"Scrape successful! Downloading direct MP4 (Attempt {attempt}/{max_retries}): {direct_url[:100]}...")
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1'
                    }
                    req = urllib.request.Request(direct_url, headers=headers)
                    with urllib.request.urlopen(req, timeout=60) as response, open(output_path, 'wb') as out_file:
                        shutil.copyfileobj(response, out_file)
                    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                        print("Direct download complete.")
                        return True
                except Exception as e:
                    print(f"Direct download attempt {attempt} failed: {e}")
                    if attempt < max_retries:
                        import time
                        time.sleep(2)
                    else:
                        print("All direct download attempts failed. Falling back to yt-dlp.")
                        
    elif is_tiktok:
        # Try TikWM API first
        if download_tiktok_via_tikwm(url, output_path):
            return True
            
    # Step 2: Fallback / Direct to yt-dlp with Chrome browser impersonation to bypass TikTok blocks
    import sys
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--impersonate", "chrome",
        "-o", output_path,
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best", # Download best HD quality MP4 video
        url
    ]
    try:
        # Filter non-ascii characters from print
        safe_url = url.encode('ascii', errors='replace').decode('ascii')
        print(f"Running yt-dlp to download video from: {safe_url}")
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        return os.path.exists(output_path) and os.path.getsize(output_path) > 0
    except subprocess.TimeoutExpired:
        print("yt-dlp download failed: Command timed out after 300 seconds.")
        return False
    except subprocess.CalledProcessError as e:
        stderr_str = e.stderr.decode('utf-8', errors='replace').encode('ascii', errors='replace').decode('ascii') if e.stderr else str(e)
        print(f"yt-dlp download failed with code {e.returncode}. Stderr: {stderr_str}")
        return False
    except Exception as e:
        safe_msg = str(e).encode('ascii', errors='replace').decode('ascii')
        print(f"yt-dlp download failed: {safe_msg}")
        return False

def clean_translated_dialogue(text: str) -> str:
    """Cleans slash artifacts and ensures gender-consistent spoken text without awkward slash reading."""
    if not text:
        return ""
    lines = text.splitlines()
    cleaned_lines = []
    for line in lines:
        line_upper = line.upper()
        if "(ប្រុស)" in line or "[ប្រុស]" in line or "[MALE]" in line_upper or "(MALE)" in line_upper:
            line = re.sub(r'បាទ[/\\]ចាស|ចាស[/\\]បាទ', 'បាទ', line)
            line = re.sub(r'ខ្ញុំ[/\\]នាង|នាង[/\\]ខ្ញុំ', 'ខ្ញុំ', line)
            line = re.sub(r'លោក[/\\]អ្នក|អ្នក[/\\]លោក', 'លោក', line)
            line = re.sub(r'គាត់[/\\]នាង|នាង[/\\]គាត់', 'គាត់', line)
        elif "(ស្រី)" in line or "[ស្រី]" in line or "[FEMALE]" in line_upper or "(FEMALE)" in line_upper:
            line = re.sub(r'បាទ[/\\]ចាស|ចាស[/\\]បាទ', 'ចាស', line)
            line = re.sub(r'ខ្ញុំ[/\\]នាង|នាង[/\\]ខ្ញុំ', 'នាង', line)
            line = re.sub(r'លោក[/\\]អ្នក|អ្នក[/\\]លោក', 'អ្នក', line)
            line = re.sub(r'គាត់[/\\]នាង|នាង[/\\]គាត់', 'នាង', line)
        else:
            line = re.sub(r'បាទ[/\\]ចាស|ចាស[/\\]បាទ', 'បាទ', line)
            line = re.sub(r'ខ្ញុំ[/\\]នាង|នាង[/\\]ខ្ញុំ', 'ខ្ញុំ', line)
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)

def tag_srt_with_acoustic_genders(mp3_path: str, srt_text: str) -> str:
    """
    Analyzes the fundamental frequency (F0 pitch) of every single subtitle cue
    from the original audio file, and tags each line with (ប្រុស) or (ស្រី):
    - Pitch < 165Hz -> (ប្រុស) [Male character - PharithNeural]
    - Pitch >= 165Hz -> (ស្រី) [Female character - SreymomNeural]
    Ensures 100% accurate character gender detection and multi-voice dubbing.
    """
    import numpy as np
    from pydub import AudioSegment
    
    if not os.path.exists(mp3_path) or not srt_text or not srt_text.strip():
        return srt_text
        
    try:
        seg = AudioSegment.from_file(mp3_path).set_channels(1).set_frame_rate(16000)
        sr = 16000
        min_lag = int(sr / 320)  # Max 320 Hz
        max_lag = int(sr / 75)   # Min 75 Hz
        frame_size = int(0.04 * sr) # 40ms frames
        
        def get_clip_pitch(samples):
            if len(samples) < frame_size * 2:
                return None
            pitches = []
            for i in range(0, len(samples) - frame_size, frame_size // 2):
                frame = samples[i:i + frame_size].astype(np.float32)
                frame -= np.mean(frame)
                energy = np.sum(frame ** 2)
                if energy < 1e5:
                    continue
                corr = np.correlate(frame, frame, mode='full')
                corr = corr[len(frame) - 1:]
                if corr[0] <= 0:
                    continue
                peak_idx = min_lag + np.argmax(corr[min_lag:max_lag])
                if corr[peak_idx] > 0.30 * corr[0]:
                    pitches.append(sr / peak_idx)
            if pitches:
                return float(np.median(pitches))
            return None

        blocks = re.split(r'\n\s*\n', srt_text.strip())
        tagged_blocks = []
        last_gender = "(ប្រុស)"
        
        for idx, block in enumerate(blocks):
            lines = [l.strip() for l in block.splitlines() if l.strip()]
            if len(lines) < 2:
                tagged_blocks.append(block)
                continue
                
            time_line_idx = 1 if len(lines) > 1 and "-->" in lines[1] else (0 if "-->" in lines[0] else -1)
            if time_line_idx == -1:
                tagged_blocks.append(block)
                continue
                
            time_match = re.search(r'(\d+):(\d+):(\d+)[,\.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,\.](\d+)', lines[time_line_idx])
            if not time_match:
                tagged_blocks.append(block)
                continue
                
            h1, m1, s1, ms1, h2, m2, s2, ms2 = map(int, time_match.groups())
            start_ms = (h1 * 3600 + m1 * 60 + s1) * 1000 + ms1
            end_ms = (h2 * 3600 + m2 * 60 + s2) * 1000 + ms2
            
            text_lines = lines[time_line_idx + 1:]
            content = " ".join(text_lines)
            
            # Check if already tagged with (ប្រុស) or (ស្រី)
            if re.search(r'[\(\[]\s*(ប្រុស|ស្រី|male|female)\s*[\)\]]', content, re.IGNORECASE):
                tagged_blocks.append(block)
                continue
                
            clip = seg[start_ms:end_ms]
            samples = np.array(clip.get_array_of_samples(), dtype=np.float32)
            f0 = get_clip_pitch(samples)
            
            if f0 and f0 >= 165.0:
                gender_tag = "(ស្រី)"
                last_gender = "(ស្រី)"
            elif f0 and f0 < 165.0:
                gender_tag = "(ប្រុស)"
                last_gender = "(ប្រុស)"
            else:
                gender_tag = last_gender
                
            new_content = f"{gender_tag} {content}".strip()
            prefix_lines = lines[:time_line_idx + 1]
            tagged_block = "\n".join(prefix_lines + [new_content])
            tagged_blocks.append(tagged_block)
            
        print(f"[Acoustic Diarization] Successfully tagged all {len(tagged_blocks)} subtitle cues with male/female character voice tags!")
        return "\n\n".join(tagged_blocks).strip()
    except Exception as e:
        print(f"Error in tag_srt_with_acoustic_genders: {e}")
        return srt_text

def tag_subtitles_list_with_acoustic_pitch(audio_path: str, subtitles: list) -> list:
    """
    Directly tags parsed subtitles with acoustic F0 pitch from original audio.
    Sets sub['text'] to '(ស្រី) ...' or '(ប្រុស) ...' so detect_voice_and_clean_text
    assigns the exact male or female voice to each character!
    """
    import numpy as np
    from pydub import AudioSegment
    if not os.path.exists(audio_path) or not subtitles:
        return subtitles
    try:
        seg = AudioSegment.from_file(audio_path).set_channels(1).set_frame_rate(16000)
        sr = 16000
        min_lag = int(sr / 320)
        max_lag = int(sr / 75)
        frame_size = int(0.04 * sr)
        
        last_gender = "(ប្រុស)"
        for sub in subtitles:
            text = sub.get('text', '')
            if re.search(r'[\(\[]\s*(ប្រុស|ស្រី|male|female)\s*[\)\]]', text, re.IGNORECASE):
                continue
            start_ms = max(0, sub.get('start_ms', 0))
            end_ms = max(start_ms + 100, sub.get('end_ms', start_ms + 1000))
            clip = seg[start_ms:end_ms]
            samples = np.array(clip.get_array_of_samples(), dtype=np.float32)
            if len(samples) < frame_size * 2:
                sub['text'] = f"{last_gender} {text}"
                continue
            pitches = []
            for i in range(0, len(samples) - frame_size, frame_size // 2):
                frame = samples[i:i + frame_size]
                frame -= np.mean(frame)
                if np.sum(frame ** 2) < 1e5:
                    continue
                corr = np.correlate(frame, frame, mode='full')[len(frame) - 1:]
                if corr[0] <= 0:
                    continue
                peak_idx = min_lag + np.argmax(corr[min_lag:max_lag])
                if corr[peak_idx] > 0.30 * corr[0]:
                    pitches.append(sr / peak_idx)
            if pitches:
                median_f0 = float(np.median(pitches))
                gender_tag = "(ស្រី)" if median_f0 >= 165.0 else "(ប្រុស)"
                last_gender = gender_tag
            else:
                gender_tag = last_gender
            sub['text'] = f"{gender_tag} {text}"
    except Exception as e:
        print(f"Error in tag_subtitles_list_with_acoustic_pitch: {e}")
    return subtitles

async def transcribe_with_nisay(mp3_path: str, api_key: str = None) -> str:
    """
    Transcribes audio into verbatim SRT with millisecond timestamps and neutral speaker IDs ([S0], [S1]...)
    using Nisay AI Gateway /audio/transcriptions (model: nisay-transcribe).
    """
    import aiohttp
    
    key = (api_key or NISAY_API_KEY).strip()
    url = f"{NISAY_BASE_URL}/audio/transcriptions"
    headers = {
        "Authorization": f"Bearer {key}",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    
    file_size = os.path.getsize(mp3_path)
    print(f"[Nisay Transcribe] Uploading {mp3_path} ({file_size} bytes) with model nisay-transcribe...")
    
    with open(mp3_path, "rb") as f:
        file_bytes = f.read()
        
    data = aiohttp.FormData()
    data.add_field("file", file_bytes, filename=os.path.basename(mp3_path), content_type="audio/mpeg")
    data.add_field("model", "nisay-transcribe")
    data.add_field("language", "auto")
    data.add_field("response_format", "srt")
    data.add_field("prompt", "Transcribe verbatim with millisecond timestamps and neutral speaker IDs.")
    
    timeout = aiohttp.ClientTimeout(total=360)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, headers=headers, data=data) as resp:
            resp_text = await resp.text()
            if resp.status == 403:
                raise Exception("403 Forbidden from Nisay AI Gateway. Please check API Key at https://api.nisay.store")
            if resp.status != 200:
                raise Exception(f"Nisay Transcribe failed ({resp.status}): {resp_text[:200]}")
            srt_output = resp_text.strip()
            print(f"[Nisay Transcribe] Completed successfully! Received {len(srt_output)} chars.")
            return srt_output

async def _post_nisay_translate(session, url: str, headers: dict, text_value, log_label: str = "Translate"):
    """
    Posts a /translate request to Nisay AI Gateway, rotating through NISAY_TRANSLATE_MODELS
    and honoring any 'suggested_model' returned when a model is deprecated/removed.
    Returns (response_json, is_permanent_failure).
    """
    import json
    models_to_try = list(NISAY_TRANSLATE_MODELS)
    idx = 0
    while idx < len(models_to_try):
        model_name = models_to_try[idx]
        idx += 1
        payload = {
            "text": text_value,
            "source_lang": "auto",
            "target_lang": "km",
            "model": model_name,
            "category": "chinese_general"
        }
        try:
            async with session.post(url, headers=headers, json=payload) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    return data, False
                err_text = await resp.text()
                print(f"[Nisay {log_label}] Model '{model_name}' returned status {resp.status}: {err_text[:180]}")
                if resp.status in (400, 404):
                    try:
                        err_json = json.loads(err_text)
                        suggested = (err_json.get("error") or {}).get("suggested_model")
                        if suggested and suggested not in models_to_try:
                            models_to_try.insert(idx, suggested)
                    except Exception:
                        pass
                    continue
                if resp.status in (401, 402, 403):
                    return None, True
                if resp.status in (502, 503, 504):
                    # Try next model once before tripping circuit breaker
                    continue
        except Exception as req_err:
            print(f"[Nisay {log_label}] Model '{model_name}' request error: {req_err}")
            await asyncio.sleep(0.5)
    return None, True

async def inline_translate_text_to_khmer(text: str) -> str:
    """Translates a single short dialogue snippet to Khmer if Chinese characters are detected."""
    if not text or not re.search(r'[\u4e00-\u9fff]', text):
        return text
    try:
        import aiohttp
        url = f"{NISAY_BASE_URL}/translate"
        headers = {
            "Authorization": f"Bearer {NISAY_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as session:
            data, _ = await _post_nisay_translate(session, url, headers, [text], log_label="Inline")
            if data:
                translations = data.get("translations", [])
                if translations and translations[0].get("text"):
                    res_str = clean_translated_dialogue(translations[0]["text"].strip())
                    if res_str and not re.search(r'[\u4e00-\u9fff]', res_str):
                        return res_str
    except Exception as e:
        print(f"Inline Nisay translation notice: {e}")
    return text

async def translate_with_nisay(srt_text: str, api_key: str = None) -> str:
    """
    Translates SubRip SRT text into natural, fluent Khmer using Nisay AI Gateway /translate.
    Automatically rotates through NISAY_TRANSLATE_MODELS (primary: gpt-5.6-luna, category: chinese_general).
    Uses high-speed batch list translation ("text": [lines]) to achieve ultra-fast translation
    with 100% preservation of timestamps and (ប្រុស)/(ស្រី)/[MALE]/[FEMALE] gender tags.
    """
    import aiohttp
    import json
    
    if not srt_text or not srt_text.strip():
        return ""
        
    key = (api_key or NISAY_API_KEY).strip()
    url = f"{NISAY_BASE_URL}/translate"
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    
    # 1. Parse SRT into structured cues
    time_rx = re.compile(
        r'(\d{1,2}:\d{2}(?::\d{2})?(?:[,\.]\d{1,3})?)\s*(?:-->|->|to|~|-)\s*(\d{1,2}:\d{2}(?::\d{2})?(?:[,\.]\d{1,3})?)'
    )
    blocks = re.split(r'\n\s*\n', srt_text.strip())
    cues = []
    has_timing = False
    
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        if not lines:
            continue
        timing_line = None
        for l in lines:
            if time_rx.search(l):
                timing_line = l
                has_timing = True
                break
        if timing_line:
            text_lines = [l for l in lines if not l.isdigit() and not time_rx.search(l)]
            cues.append({
                "timing": timing_line,
                "text": " ".join(text_lines).strip()
            })
        else:
            cues.append({
                "timing": None,
                "text": " ".join(lines).strip()
            })
            
    if not cues:
        return ""
        
    # If no timing cues found, translate as plain text string
    if not has_timing:
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90)) as session:
                data, _ = await _post_nisay_translate(session, url, headers, srt_text, log_label="Plaintext")
                if data:
                    trans = data.get("translated_text") or data.get("text")
                    if trans and trans.strip():
                        return clean_translated_dialogue(trans.strip())
        except Exception as e:
            print(f"[Nisay Translate] Plaintext translation error: {e}")
        return srt_text
        
    non_empty_indices = [i for i, c in enumerate(cues) if c["text"]]
    if not non_empty_indices:
        return srt_text

    texts_to_translate = [cues[i]["text"] for i in non_empty_indices]
    batch_size = 15
    translated_texts = []
    
    print(f"[Nisay Translate] Translating {len(texts_to_translate)} cues in batches of {batch_size} via {NISAY_TRANSLATE_MODELS[0]}...")
    
    nisay_circuit_open = False
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90)) as session:
        for b_idx in range(0, len(texts_to_translate), batch_size):
            batch = texts_to_translate[b_idx:b_idx+batch_size]
            batch_success = False
            if not nisay_circuit_open:
                data, permanent_fail = await _post_nisay_translate(
                    session, url, headers, batch, log_label=f"Batch {b_idx//batch_size + 1}"
                )
                if data:
                    items = data.get("translations", [])
                    if items and len(items) == len(batch):
                        for item in items:
                            translated_texts.append(item.get("text", ""))
                        batch_success = True
                    elif items:
                        for item in items:
                            translated_texts.append(item.get("text", ""))
                        while len(translated_texts) < (b_idx + len(batch)):
                            translated_texts.append("")
                        batch_success = True
                if not batch_success and permanent_fail:
                    nisay_circuit_open = True
                
            if not batch_success:
                # If Nisay batch failed, fallback to chunk translator using active key
                print(f"[Nisay Translate] Falling back to chat/Gemini for batch {b_idx//batch_size + 1}...")
                chunk_srt_lines = []
                for sub_i, line_text in enumerate(batch):
                    chunk_srt_lines.append(f"{sub_i+1}\n00:00:00,000 --> 00:00:02,000\n{line_text}")
                chunk_srt = "\n\n".join(chunk_srt_lines)
                try:
                    fallback_key = key if key.startswith("nisay-") else BACKUP_GEMINI_API_KEY
                    gemini_srt = await _translate_single_srt_chunk(chunk_srt, fallback_key, False)
                    if gemini_srt and len(gemini_srt.strip()) > 0:
                        parsed_gemini = parse_srt_content(gemini_srt)
                        if parsed_gemini:
                            for p_sub in parsed_gemini:
                                translated_texts.append(p_sub.get("text", ""))
                            while len(translated_texts) < (b_idx + len(batch)):
                                translated_texts.append("")
                            batch_success = True
                except Exception as fb_e:
                    print(f"[Nisay Translate] Fallback failed for batch {b_idx//batch_size + 1}: {fb_e}")
                    
            if not batch_success:
                # As absolute last resort, append the original text
                for t in batch:
                    translated_texts.append(t)

    # Reconstruct cues with translated texts
    for idx, orig_idx in enumerate(non_empty_indices):
        if idx < len(translated_texts) and translated_texts[idx].strip():
            cues[orig_idx]["text"] = clean_translated_dialogue(translated_texts[idx].strip())

    # Format into standard valid SRT
    srt_out = []
    counter = 1
    for c in cues:
        if c.get("timing"):
            srt_out.append(f"{counter}\n{c['timing']}\n{c['text']}")
            counter += 1
        elif c.get("text"):
            srt_out.append(c["text"])
            
    final_srt = "\n\n".join(srt_out).strip()
    print(f"[Nisay Translate] Full translation complete! Reconstructed {counter-1} subtitle cues ({len(final_srt)} chars).")
    return final_srt

async def transcribe_audio_to_srt(mp3_path: str, api_key: str, is_admin: bool = False) -> str:
    """Uploads the MP3 to Google Gemini API using direct REST API to bypass Discovery Service incompatibilities."""
    import aiohttp
    import json
    import asyncio
    import subprocess
    
    # Optimize audio to 16kHz Mono 32k for ultra-fast upload & 5x lower memory on Gemini servers
    upload_path = mp3_path
    temp_opt_path = mp3_path.replace(".mp3", "_gemini_speech_opt.mp3")
    try:
        cmd = [
            "ffmpeg", "-y", "-threads", "0",
            "-i", mp3_path,
            "-ac", "1",
            "-ar", "16000",
            "-b:a", "32k",
            temp_opt_path
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        if res.returncode == 0 and os.path.exists(temp_opt_path) and os.path.getsize(temp_opt_path) > 0:
            upload_path = temp_opt_path
            print(f"Speech audio optimization complete: {os.path.getsize(mp3_path)} -> {os.path.getsize(temp_opt_path)} bytes")
    except Exception as opt_e:
        print(f"Audio optimization warning: {opt_e}")
    
    file_size = os.path.getsize(upload_path)
    clean_key = api_key.strip().strip('"').strip("' ")
    
    prompt = (
        "You are an expert audio translator, Khmer subtitle generator, and voice gender classifier.\n"
        "Listen to the attached audio file (which contains Chinese/foreign dialogue) and produce a fully translated Khmer SubRip (.srt) subtitle file.\n\n"
        "CRITICAL MANDATORY INSTRUCTIONS - COMPLETE AUDIO COVERAGE (ZERO OMISSIONS):\n"
        "1. TRANSLATE FULL AUDIO FROM START TO END:\n"
        "   - You MUST translate ALL spoken dialogue from the very beginning (00:00:00) until the VERY LAST SECOND of the audio.\n"
        "   - DO NOT stop halfway. DO NOT summarize. DO NOT skip any character speech or conversation.\n"
        "   - Your subtitle blocks must continue until the audio ends.\n"
        "2. 100% KHMER TRANSLATION ONLY (NO FOREIGN SCRIPT):\n"
        "   - Every single line of spoken dialogue MUST be translated into natural, conversational, and fluent Khmer language (ភាសាខ្មែរ / អក្សរខ្មែរ).\n"
        "   - ABSOLUTELY DO NOT output any Chinese characters (中文 / 汉字), Pinyin, English, or foreign scripts in the subtitle dialogue!\n"
        "   - DO NOT transcribe in original Chinese. You MUST translate everything into Khmer script.\n"
        "3. GENDER TAGGING PER LINE:\n"
        "   - Analyze the speaker's voice pitch and tone for each dialogue block.\n"
        "   - If the speaker is Male, start the text with '(ប្រុស) '.\n"
        "   - If the speaker is Female, start the text with '(ស្រី) '.\n"
        "   - Every subtitle line MUST start with '(ប្រុស) ' or '(ស្រី) '.\n"
        "4. ACCURATE TIMING:\n"
        "   - Subtitle timecodes must match the exact timestamps of the speech in the audio.\n"
        "5. FORMAT:\n"
        "   - Output strictly in valid SubRip (.srt) format starting immediately with index '1'.\n"
        "   - Do NOT wrap in markdown code fences.\n\n"
        "Example of expected output:\n"
        "1\n"
        "00:00:01,230 --> 00:00:03,500\n"
        "(ស្រី) សួស្តីលោកប្រុស តើអ្នកសុខសប្បាយជាទេ?\n\n"
        "2\n"
        "00:00:03,600 --> 00:00:05,800\n"
        "(ប្រុស) បាទ ខ្ញុំសុខសប្បាយធម្មតាទេ ចុះអ្នកវិញ?\n"
    )

    # --- Engine 1: CodeCraft API with input_audio ---
    if clean_key.startswith("cc_"):
        try:
            import base64
            with open(upload_path, 'rb') as f:
                audio_b64 = base64.b64encode(f.read()).decode()
                
            cc_url = "https://codecraftapi.com/v1/chat/completions"
            cc_headers = {
                "Authorization": f"Bearer {clean_key}",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Content-Type": "application/json"
            }
            cc_models = ["gemini-3.7-flash", "gemini-3.6-flash"]
            timeout_cc = aiohttp.ClientTimeout(total=300, sock_read=300)
            
            async with aiohttp.ClientSession() as session:
                for model_name in cc_models:
                    cc_payload = {
                        "model": model_name,
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {"type": "input_audio", "input_audio": {"data": audio_b64, "format": "mp3"}}
                                ]
                            }
                        ],
                        "max_tokens": 16384
                    }
                    print(f"Requesting CodeCraft audio transcription with model {model_name}...")
                    try:
                        async with session.post(cc_url, headers=cc_headers, json=cc_payload, timeout=timeout_cc) as resp:
                            if resp.status == 200:
                                gen_json = await resp.json()
                                srt_text = gen_json["choices"][0]["message"]["content"]
                                if srt_text and len(srt_text.strip()) > 0:
                                    print(f"CodeCraft audio transcription SUCCESS with model {model_name}")
                                    srt_text = srt_text.strip()
                                    if srt_text.startswith("```"):
                                        lines = srt_text.splitlines()
                                        if lines[0].startswith("```"):
                                            lines = lines[1:]
                                        if lines and lines[-1].strip() == "```":
                                            lines = lines[:-1]
                                        srt_text = "\n".join(lines).strip()
                                    return srt_text
                            else:
                                err_body = await resp.text()
                                print(f"CodeCraft model {model_name} returned status {resp.status}: {err_body[:150]}")
                    except Exception as cc_e:
                        print(f"CodeCraft model {model_name} error: {cc_e}")
                        continue
            print("CodeCraft audio transcription unavailable across all models. Falling back to Google Gemini REST API...")
        except Exception as cc_all_e:
            print(f"CodeCraft audio transcription exception: {cc_all_e}. Falling back to Google Gemini REST API...")
            
        clean_key = BACKUP_GEMINI_API_KEY

    # --- Engine 2: Google Gemini REST API ---
    # 1. Start Resumable Upload with standard X-goog-api-key header
    start_url = "https://generativelanguage.googleapis.com/upload/v1beta/files"
    start_headers = {
        "X-goog-api-key": clean_key,
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(file_size),
        "X-Goog-Upload-Header-Content-Type": "audio/mp3",
        "Content-Type": "application/json"
    }
    metadata = {"file": {"display_name": "audio_dialogue"}}
    
    # Configure connection and read timeouts for long audio files (up to 20 minutes)
    timeout_start = aiohttp.ClientTimeout(total=60)
    timeout_upload = aiohttp.ClientTimeout(total=240)
    
    file_name = None
    try:
        async with aiohttp.ClientSession() as session:
            print(f"Starting REST upload for {upload_path}...")
            async with session.post(start_url, headers=start_headers, json=metadata, timeout=timeout_start) as resp:
                if resp.status != 200:
                    err_text = await resp.text()
                    raise Exception(f"Failed to start upload (Status {resp.status}): {err_text}")
                upload_url = resp.headers.get("x-goog-upload-url")
                
            # 2. Upload File Bytes
            with open(upload_path, 'rb') as f:
                file_bytes = f.read()
                
            upload_headers = {
                "X-goog-api-key": clean_key,
                "Content-Length": str(file_size),
                "X-Goog-Upload-Offset": "0",
                "X-Goog-Upload-Command": "upload, finalize"
            }
            print("Uploading bytes via REST...")
            async with session.post(upload_url, headers=upload_headers, data=file_bytes, timeout=timeout_upload) as resp:
                if resp.status not in (200, 201):
                    err_text = await resp.text()
                    raise Exception(f"Failed to upload bytes (Status {resp.status}): {err_text}")
                res_json = json.loads(await resp.text())
                file_uri = res_json["file"]["uri"]
                file_name = res_json["file"]["name"]
                
            # 3. Poll File State until ACTIVE
            get_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}"
            print("Waiting for audio processing to become ACTIVE...")
            timeout_poll = aiohttp.ClientTimeout(total=30)
            for attempt in range(60):
                async with session.get(get_url, headers={"X-goog-api-key": clean_key}, timeout=timeout_poll) as resp:
                    if resp.status == 200:
                        status_json = json.loads(await resp.text())
                        state = status_json.get("state")
                        if state == "ACTIVE":
                            break
                        elif state == "FAILED":
                            raise Exception("Gemini file processing failed on server.")
                    else:
                        err_text = await resp.text()
                        raise Exception(f"Failed to check file status (Status {resp.status}): {err_text}")
                await asyncio.sleep(2)
                
            # 4. Generate Content (transcribe and translate to Khmer SRT)
            prompt = (
                "You are an expert audio translator, Khmer subtitle generator, and voice gender classifier.\n"
                "Listen to the attached audio file (which contains Chinese/foreign dialogue) and produce a fully translated Khmer SubRip (.srt) subtitle file.\n\n"
                "CRITICAL MANDATORY INSTRUCTIONS - COMPLETE AUDIO COVERAGE (ZERO OMISSIONS):\n"
                "1. TRANSLATE FULL AUDIO FROM START TO END:\n"
                "   - You MUST translate ALL spoken dialogue from the very beginning (00:00:00) until the VERY LAST SECOND of the audio.\n"
                "   - DO NOT stop halfway. DO NOT summarize. DO NOT skip any character speech or conversation.\n"
                "   - The subtitles MUST cover all conversation up to the final seconds of the audio.\n"
                "2. 100% KHMER TRANSLATION ONLY (NO FOREIGN SCRIPT):\n"
                "   - Every single line of spoken dialogue MUST be translated into natural, conversational, and fluent Khmer language (ភាសាខ្មែរ / អក្សរខ្មែរ).\n"
                "   - ABSOLUTELY DO NOT output any Chinese characters (中文 / 汉字), Pinyin, English, or foreign scripts in the subtitle dialogue!\n"
                "   - DO NOT transcribe in original Chinese. You MUST translate everything into Khmer script.\n"
                "3. GENDER TAGGING PER LINE:\n"
                "   - Analyze the speaker's voice pitch and tone for each dialogue block.\n"
                "   - If the speaker is Male, start the text with '(ប្រុស) '.\n"
                "   - If the speaker is Female, start the text with '(ស្រី) '.\n"
                "   - Every subtitle line MUST start with '(ប្រុស) ' or '(ស្រី) '.\n"
                "4. ACCURATE TIMING:\n"
                "   - Subtitle timecodes must match the exact timestamps of the speech in the audio.\n"
                "5. FORMAT:\n"
                "   - Output strictly in valid SubRip (.srt) format starting immediately with index '1'.\n"
                "   - Do NOT wrap in markdown code fences.\n\n"
                "Example of expected output:\n"
                "1\n"
                "00:00:01,230 --> 00:00:03,500\n"
                "(ស្រី) សួស្តីលោកប្រុស តើអ្នកសុខសប្បាយជាទេ?\n\n"
                "2\n"
                "00:00:03,600 --> 00:00:05,800\n"
                "(ប្រុស) បាទ ខ្ញុំសុខសប្បាយធម្មតាទេ ចុះអ្នកវិញ?\n"
            )
            
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "fileData": {
                                    "mimeType": "audio/mp3",
                                    "fileUri": file_uri
                                }
                            },
                            {
                                "text": prompt
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "maxOutputTokens": 16384
                }
            }
            
            headers = {
                "X-goog-api-key": clean_key,
                "Content-Type": "application/json"
            }
            print("Requesting transcription & translation via REST...")
            
            timeout_gen = aiohttp.ClientTimeout(total=240, sock_read=240)
            
            # Resilient models list: prioritize ultra-reliable, high-quota flash-lite models
            models_to_try = [
                "gemini-2.5-flash",
                "gemini-3.5-flash",
                "gemini-3.5-flash-lite",
                "gemini-3.6-flash",
                "gemini-3.7-flash",
                "gemini-flash-latest"
            ]
            
            gen_text = ""
            success = False
            for model_name in models_to_try:
                generate_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
                print(f"Requesting transcription via REST with model {model_name}...")
                try:
                    async with session.post(generate_url, headers=headers, json=payload, timeout=timeout_gen) as resp:
                        gen_text = await resp.text()
                        if resp.status == 200:
                            success = True
                            print(f"Transcription SUCCESS with model {model_name}")
                            break
                        elif resp.status in [503, 429, 404]:
                            print(f"Model {model_name} returned status {resp.status}. Trying next available model...")
                            continue
                except Exception as post_err:
                    print(f"Model {model_name} request error: {post_err}")
                    continue
                            
            if not success:
                raise Exception(f"Content generation failed after retries: {gen_text}")
                
            gen_json = json.loads(gen_text)
            srt_text = gen_json["candidates"][0]["content"]["parts"][0]["text"]
            
            # Clean markdown code blocks if any
            if srt_text.strip().startswith("```"):
                lines = srt_text.strip().split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines[-1].startswith("```"):
                    lines = lines[:-1]
                srt_text = "\n".join(lines)
            return srt_text.strip()
                
    finally:
        # Delete file from Gemini API storage to clean up
        if file_name:
            delete_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}"
            try:
                print("Cleaning up file from Gemini API storage via REST...")
                async with aiohttp.ClientSession() as del_session:
                    async with del_session.delete(delete_url, headers={"X-goog-api-key": clean_key}, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                        pass
            except Exception as e:
                print(f"Failed to delete file from Gemini storage: {e}")
        # Delete local temporary speech-optimized audio
        if temp_opt_path and os.path.exists(temp_opt_path):
            try:
                os.remove(temp_opt_path)
            except Exception:
                pass

async def transcribe_audio_to_srt_with_fallback(mp3_path: str, keys_to_try: list) -> tuple:
    """
    Tries transcription using a list of keys. Returns (srt_text, used_key, is_admin_used).
    Each entry in keys_to_try is a tuple: (api_key, is_admin_key)
    """
    last_error = None
    for api_key, is_admin in keys_to_try:
        try:
            key_end = api_key[-6:] if len(api_key) > 6 else ""
            clean_k = api_key.strip()
            
            # 1. Primary Engine: Nisay AI Gateway (nisay-transcribe + NISAY_TRANSLATE_MODELS)
            if clean_k.startswith("nisay-") or clean_k == NISAY_API_KEY:
                print(f"Attempting Nisay Transcribe + Translate using API key ending in ...{key_end}, is_admin={is_admin}")
                raw_srt = await transcribe_with_nisay(mp3_path, clean_k)
                if raw_srt and len(raw_srt.strip()) > 0:
                    # 1. Analyze acoustic pitch from original audio for every subtitle cue to tag (ប្រុស) or (ស្រី)
                    tagged_srt = await asyncio.to_thread(tag_srt_with_acoustic_genders, mp3_path, raw_srt)
                        
                    # 2. Translate with Nisay AI Gateway with trusted gender tags
                    khmer_srt = await translate_with_nisay(tagged_srt, clean_k)
                    if khmer_srt and len(khmer_srt.strip()) > 0:
                        # Safety check: if any Chinese characters remain, auto-translate via Nisay chat / Gemini fallback
                        if re.search(r'[\u4e00-\u9fff]', khmer_srt):
                            print("Chinese characters remaining in Nisay translation output. Translating via chat fallback...")
                            try:
                                translated_fb = await _translate_single_srt_chunk(khmer_srt, clean_k, False)
                                if translated_fb and len(translated_fb.strip()) > 0 and not re.search(r'[\u4e00-\u9fff]', translated_fb):
                                    khmer_srt = translated_fb
                            except Exception as fb_e:
                                print(f"Fallback translation error: {fb_e}")
                        print(f"Nisay Transcribe + Translate pipeline successful using key ending in ...{key_end}")
                        return khmer_srt, api_key, is_admin
                    elif tagged_srt and len(tagged_srt.strip()) > 0:
                        print("Nisay translation failed to return output. Translating tagged SRT via chat fallback...")
                        try:
                            translated_fb = await _translate_single_srt_chunk(tagged_srt, clean_k, False)
                            if translated_fb and len(translated_fb.strip()) > 0:
                                return translated_fb, api_key, is_admin
                        except Exception as fb_e:
                            print(f"Fallback translation error: {fb_e}")
            
            # 2. Secondary Engine: Google Gemini REST
            print(f"Attempting transcription using API key ending in ...{key_end}, is_admin={is_admin}")
            srt_text = await transcribe_audio_to_srt(mp3_path, api_key, is_admin)
            if srt_text and len(srt_text.strip()) > 0:
                # Check if output contains Chinese or foreign non-Khmer text (CJK Unified Ideographs: \u4e00-\u9fff)
                if re.search(r'[\u4e00-\u9fff]', srt_text):
                    print(f"Chinese characters detected in transcribed SRT. Auto-translating to Khmer...")
                    try:
                        translated_srt = await translate_srt_to_khmer(srt_text, api_key, is_admin)
                        if translated_srt and len(translated_srt.strip()) > 0:
                            srt_text = translated_srt
                            print("Auto-translation of Chinese SRT to Khmer successful.")
                    except Exception as trans_err:
                        print(f"Auto-translation fallback error: {trans_err}")
                print(f"Transcription successful using API key ending in ...{key_end}")
                return srt_text, api_key, is_admin
        except Exception as e:
            last_error = e
            key_end = api_key[-6:] if len(api_key) > 6 else ""
            print(f"Transcription failed with key ending in ...{key_end}: {e}")
            # Continue to next key in pool
            continue
            
    # If all keys failed, raise the last exception
    if last_error:
        raise last_error
    else:
        raise Exception("No Gemini API keys available for transcription.")

async def _translate_single_srt_chunk(srt_text: str, api_key: str, is_admin: bool = False) -> str:
    """Translates a single chunk of SRT content into natural Khmer using gemini models."""
    import aiohttp
    import json
    import asyncio
    
    clean_key = api_key.strip().strip('"').strip("' ")
    
    prompt = (
        "You are an expert subtitle translator.\n"
        "Please translate the following SubRip (.srt) subtitle content into natural, fluent Khmer (អក្សរខ្មែរ).\n"
        "CRITICAL INSTRUCTIONS:\n"
        "1. You MUST preserve the exact numbering and timecodes of all subtitle blocks. Do NOT modify any timecodes (e.g. 00:00:01,230 --> 00:00:03,500).\n"
        "2. If a subtitle block has a speaker gender tag at the beginning of the text, such as '(ប្រុស)', '(ស្រី)', '[ប្រុស]', '[ស្រី]', '[Male]', '[Female]', you MUST preserve it exactly (translate any English tags to Khmer counterparts like '(ប្រុស)' or '(ស្រី)') and prepend it to the translated text.\n"
        "3. Every single dialogue line MUST be translated into 100% Khmer script. DO NOT leave any Chinese characters or English in the text.\n"
        "4. Return ONLY the translated SubRip (.srt) content. Do NOT include any introductory or concluding comments, no markdown formatting (like ```srt), just raw SRT text.\n\n"
        f"Here is the SRT content to translate:\n\n{srt_text}"
    )
    
    if clean_key.startswith("nisay-") or clean_key == NISAY_API_KEY:
        # Nisay AI Gateway /chat/completions translation fallback
        nisay_chat_url = f"{NISAY_BASE_URL}/chat/completions"
        nisay_headers = {
            "Authorization": f"Bearer {clean_key}",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Content-Type": "application/json"
        }
        nisay_chat_models = list(NISAY_TRANSLATE_MODELS) + ["gemini-2.5-flash"]
        async with aiohttp.ClientSession() as session:
            for model_name in nisay_chat_models:
                nisay_payload = {
                    "model": model_name,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 16384
                }
                print(f"Requesting Nisay chat translation with model {model_name}...")
                try:
                    async with session.post(nisay_chat_url, headers=nisay_headers, json=nisay_payload, timeout=aiohttp.ClientTimeout(total=180, sock_read=180)) as resp:
                        if resp.status == 200:
                            gen_json = await resp.json(content_type=None)
                            translated_text = (gen_json.get("choices") or [{}])[0].get("message", {}).get("content", "")
                            if translated_text and translated_text.strip():
                                print(f"Nisay chat translation SUCCESS with model {model_name}")
                                t_clean = translated_text.strip()
                                if t_clean.startswith("```"):
                                    t_lines = t_clean.split("\n")
                                    if t_lines[0].startswith("```"):
                                        t_lines = t_lines[1:]
                                    if t_lines and t_lines[-1].startswith("```"):
                                        t_lines = t_lines[:-1]
                                    t_clean = "\n".join(t_lines)
                                return t_clean.strip()
                        else:
                            err_body = await resp.text()
                            print(f"Nisay chat model {model_name} returned status {resp.status}: {err_body[:120]}")
                except Exception as n_err:
                    print(f"Nisay chat model {model_name} error: {n_err}")
                    continue
        print("Nisay chat translation unavailable, falling back to Google Gemini REST API...")
        clean_key = GEMINI_API_KEY

    if clean_key.startswith("cc_"):
        # CodeCraft API translation engine (OpenAI-compatible)
        cc_url = "https://codecraftapi.com/v1/chat/completions"
        cc_headers = {
            "Authorization": f"Bearer {clean_key}",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Content-Type": "application/json"
        }
        cc_models = [
            "gemini-3.7-flash",
            "deepseek-v4-flash-0731",
            "gpt-5.5",
            "gemini-3.6-flash"
        ]
        translated_text = ""
        success = False
        async with aiohttp.ClientSession() as session:
            for model_name in cc_models:
                cc_payload = {
                    "model": model_name,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 16384
                }
                print(f"Requesting CodeCraft translation via REST with model {model_name}...")
                try:
                    async with session.post(cc_url, headers=cc_headers, json=cc_payload, timeout=aiohttp.ClientTimeout(total=180, sock_read=180)) as resp:
                        if resp.status == 200:
                            gen_json = await resp.json()
                            translated_text = gen_json["choices"][0]["message"]["content"]
                            success = True
                            print(f"CodeCraft translation SUCCESS with model {model_name}")
                            break
                        else:
                            err_body = await resp.text()
                            print(f"CodeCraft model {model_name} returned status {resp.status}: {err_body[:120]}")
                except Exception as cc_err:
                    print(f"CodeCraft model {model_name} error: {cc_err}")
                    continue
        if success and translated_text:
            if translated_text.strip().startswith("```"):
                lines = translated_text.strip().split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines[-1].startswith("```"):
                    lines = lines[:-1]
                translated_text = "\n".join(lines)
            return translated_text.strip()
        else:
            print("CodeCraft translation unavailable, falling back to Google Gemini REST API...")
            clean_key = GEMINI_API_KEY
            
    # Gemini translation fallback engine
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "maxOutputTokens": 16384
        }
    }
    
    timeout_gen = aiohttp.ClientTimeout(total=180, sock_read=180)
    
    models_to_try = [
        "gemini-2.5-flash",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.6-flash",
        "gemini-3.7-flash",
        "gemini-flash-latest"
    ]
    
    gen_text = ""
    success = False
    
    # Build candidate Gemini keys pool
    candidate_keys = []
    if clean_key and not clean_key.startswith("cc_"):
        candidate_keys.append(clean_key)
    for k_pool in [GEMINI_API_KEY, BACKUP_GEMINI_API_KEY] + GEMINI_API_KEYS_POOL:
        if k_pool and k_pool not in candidate_keys:
            candidate_keys.append(k_pool)
            
    async with aiohttp.ClientSession() as session:
        for g_key in candidate_keys:
            headers = {
                "X-goog-api-key": g_key,
                "Content-Type": "application/json"
            }
            for model_name in models_to_try:
                generate_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
                try:
                    async with session.post(generate_url, headers=headers, json=payload, timeout=timeout_gen) as resp:
                        gen_text = await resp.text()
                        if resp.status == 200:
                            success = True
                            print(f"Translation SUCCESS with model {model_name} (key ending in ...{g_key[-6:]})")
                            break
                        elif resp.status in [503, 429, 404, 400, 402]:
                            print(f"Model {model_name} with key ...{g_key[-6:]} returned status {resp.status}. Trying next...")
                            continue
                except Exception as post_err:
                    print(f"Model {model_name} request error: {post_err}")
                    continue
            if success:
                break
                        
    if not success or not gen_text:
        print("Gemini translation API failed on all keys/models. Returning original text.")
        return srt_text
        
    try:
        gen_json = json.loads(gen_text)
        translated_text = gen_json["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as parse_e:
        print(f"Error parsing Gemini response JSON: {parse_e}. Returning original text.")
        return srt_text

    # Clean markdown formatting if any
    if translated_text.strip().startswith("```"):
        lines = translated_text.strip().split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines[-1].startswith("```"):
            lines = lines[:-1]
        translated_text = "\n".join(lines)
        
    return translated_text.strip()

async def translate_srt_to_khmer(srt_text: str, api_key: str, is_admin: bool = False) -> str:
    """Translates SRT content into natural Khmer using Nisay AI Gateway (or Gemini fallback) with auto-chunking."""
    if not srt_text or not srt_text.strip():
        return ""
        
    clean_k = api_key.strip()
    if clean_k.startswith("nisay-") or clean_k == NISAY_API_KEY:
        try:
            print(f"Translating SRT directly via Nisay AI Gateway...")
            nisay_trans = await translate_with_nisay(srt_text, clean_k)
            if nisay_trans and len(nisay_trans.strip()) > 0 and not re.search(r'[\u4e00-\u9fff]', nisay_trans):
                return nisay_trans
            elif nisay_trans and len(nisay_trans.strip()) > 0:
                print("Nisay returned text with Chinese remaining. Passing to Gemini fallback...")
        except Exception as ne:
            print(f"Nisay translation failed, falling back to Gemini: {ne}")
        
    # Split SRT by double newlines into blocks
    blocks = re.split(r'\n\s*\n', srt_text.strip())
    valid_blocks = [b.strip() for b in blocks if b.strip()]
    
    # If the SRT has more than 30 blocks, chunk it into batches of 25 blocks to guarantee 100% complete translation without omission!
    if len(valid_blocks) > 30:
        chunk_size = 25
        chunks = []
        for i in range(0, len(valid_blocks), chunk_size):
            chunks.append("\n\n".join(valid_blocks[i:i+chunk_size]))
            
        print(f"SRT has {len(valid_blocks)} blocks. Auto-chunking into {len(chunks)} batches to prevent partial/truncated translation...")
        translated_parts = []
        for idx, chunk in enumerate(chunks):
            print(f"Translating SRT chunk {idx+1}/{len(chunks)} ({len(chunk.splitlines())} lines)...")
            try:
                part = await _translate_single_srt_chunk(chunk, api_key, is_admin)
                if part and part.strip():
                    translated_parts.append(part.strip())
                else:
                    translated_parts.append(chunk)
            except Exception as chunk_err:
                print(f"Error translating chunk {idx+1}: {chunk_err}")
                translated_parts.append(chunk)
                
        return "\n\n".join(translated_parts)
    else:
        return await _translate_single_srt_chunk(srt_text, api_key, is_admin)

async def translate_srt_with_fallback(srt_text: str, keys_to_try: list) -> tuple:
    last_error = None
    for api_key, is_admin in keys_to_try:
        try:
            key_end = api_key[-6:] if len(api_key) > 6 else ""
            print(f"Attempting Gemini translation using API key ending in ...{key_end}, is_admin={is_admin}")
            translated_text = await translate_srt_to_khmer(srt_text, api_key, is_admin)
            if translated_text and len(translated_text.strip()) > 0:
                print(f"Gemini translation successful using API key ending in ...{key_end}")
                return translated_text, api_key, is_admin
        except Exception as e:
            last_error = e
            key_end = api_key[-6:] if len(api_key) > 6 else ""
            print(f"Gemini translation failed with key ending in ...{key_end}: {e}")
            continue
    if last_error:
        raise last_error
    else:
        raise Exception("No Gemini API keys available for translation.")

# FFMPEG_SEMAPHORE and USER_VIDEO_LOCKS are initialized lazily inside async context
# to avoid "no running event loop" crash on Python 3.10+ at module import time
FFMPEG_SEMAPHORE = None
USER_VIDEO_LOCKS = {}

def _get_ffmpeg_semaphore():
    """Lazily create asyncio.Semaphore(2) on first call (must be called from async context)."""
    global FFMPEG_SEMAPHORE
    if FFMPEG_SEMAPHORE is None:
        FFMPEG_SEMAPHORE = asyncio.Semaphore(2)
    return FFMPEG_SEMAPHORE

async def extract_and_send_original_audio(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id, video_path, send_prompt_button=True):
    """Extracts original audio track from video as MP3, sends it to the user, and optionally shows the Auto-SRT button."""
    status_msg = await update.message.reply_text("🎵 កំពុងទាញយកសំឡេង BGM ដើមចេញពីវីដេអូ ដើម្បីផ្ញើជូនបង...")
    original_mp3_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_original_bgm.mp3")
    extracted_successfully = False
    try:
        async with _get_ffmpeg_semaphore():
            # Tier 1: Ultra-fast Mono 24kHz 64k CBR MP3 encoding (6x faster on Render CPU, zero timeouts)
            print(f"Extracting original audio for User {user_id} using FFmpeg Fast Mono 64k...")
            try:
                cmd = [
                    "ffmpeg", "-y",
                    "-threads", "1",
                    "-i", video_path,
                    "-vn",
                    "-ac", "1",
                    "-ar", "24000",
                    "-acodec", "libmp3lame",
                    "-b:a", "64k",
                    original_mp3_path
                ]
                await asyncio.to_thread(subprocess.run, cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
                if os.path.exists(original_mp3_path) and os.path.getsize(original_mp3_path) > 0:
                    extracted_successfully = True
            except Exception as e1:
                print(f"Tier 1 extraction failed: {e1}, attempting Tier 2 (16kHz 32k)...")
                
            # Tier 2: Ultra-light 16kHz 32k Mono MP3
            if not extracted_successfully:
                try:
                    mono_cmd = ["ffmpeg", "-y", "-threads", "1", "-i", video_path, "-vn", "-ac", "1", "-ar", "16000", "-acodec", "libmp3lame", "-b:a", "32k", original_mp3_path]
                    await asyncio.to_thread(subprocess.run, mono_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
                    if os.path.exists(original_mp3_path) and os.path.getsize(original_mp3_path) > 0:
                        extracted_successfully = True
                except Exception as e2:
                    print(f"Tier 2 extraction failed: {e2}")

        if extracted_successfully and os.path.exists(original_mp3_path) and os.path.getsize(original_mp3_path) > 0:
            await status_msg.delete()
            from datetime import timezone, timedelta
            cambodia_now = datetime.now(timezone(timedelta(hours=7)))
            time_str = cambodia_now.strftime("%d-%m %H:%M")
            audio_title = f"Original Audio ({time_str})"
            
            keyboard_gemini = [
                [
                    InlineKeyboardButton("🤖 Bot ទាញយកវីដេអូ", url="https://t.me/Downloadvideopro168_bot")
                ]
            ]
            reply_markup_gemini = InlineKeyboardMarkup(keyboard_gemini)
            
            print(f"Sending original audio MP3 to User {user_id}...")
            original_mp3_path = ensure_telegram_audio_size_limit(original_mp3_path)
            with open(original_mp3_path, 'rb') as f:
                await context.bot.send_audio(
                    chat_id=update.message.chat_id,
                    audio=f,
                    title=audio_title,
                    performer="Original Video Audio",
                    caption=(
                        "🎵 **នេះជា File សំឡេងដើមនៃវីដេអូរបស់បង!**\n\n"
                        "👉 បងអាចយក File MP3 នេះទៅផ្ទុក (Upload) ចូលក្នុង **Google Gemini** រួចសរសេរសុំវាថា ៖\n"
                        "`បកប្រែជាអត្ថបទ Subtitle SRT ខ្មែរ ហើយដាក់ Tag (ប្រុស) ឬ (ស្រី) ឱ្យត្រូវតាមអ្នកនិយាយ`"
                    ),
                    reply_markup=reply_markup_gemini,
                    parse_mode="Markdown",
                    write_timeout=300,
                    read_timeout=300,
                    connect_timeout=60
                )
            print(f"Original audio sent successfully to User {user_id}.")
        else:
            print(f"Audio extraction was unable to produce MP3 for User {user_id}.")
            try:
                await status_msg.delete()
            except Exception:
                pass
                
        if send_prompt_button:
            keyboard = [
                [
                    InlineKeyboardButton("✨ បង្កើត SRT ដោយស្វ័យប្រវត្ត (Auto-SRT)", callback_data="auto_generate_srt")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await context.bot.send_message(
                chat_id=update.message.chat_id,
                text=(
                    "✅ **ទទួលបានវីដេអូរួចរាល់ហើយ!**\n\n"
                    "👉 បងអាចផ្ញើ File SRT មកដោយដៃ ឬចុចប៊ូតុងខាងក្រោមដើម្បីឱ្យប្រព័ន្ធ AI "
                    "បកប្រែ និងបង្កើត Subtitle SRT ខ្មែរ (ជាមួយ Tag ប្រុស/ស្រី) ដោយស្វ័យប្រវត្តិតែម្ដងបាទ៖"
                ),
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
    except Exception as e:
        print(f"Error in extract_and_send_original_audio: {e}")
        try:
            await status_msg.edit_text("✅ **ទទួលបានវីដេអូរួចរាល់!** សូមចុចប៊ូតុង Auto-SRT ខាងក្រោមដើម្បីបន្ត។")
            keyboard = [
                [
                    InlineKeyboardButton("✨ បង្កើត SRT ដោយស្វ័យប្រវត្ត (Auto-SRT)", callback_data="auto_generate_srt")
                ]
            ]
            await context.bot.send_message(chat_id=update.message.chat_id, text="ចុចទីនេះដើម្បីបកប្រែ SRT៖", reply_markup=InlineKeyboardMarkup(keyboard))
        except Exception:
            pass
    finally:
        pass

async def process_video_file(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id, video_file, video_path):
    if user_id not in USER_VIDEO_LOCKS:
        USER_VIDEO_LOCKS[user_id] = asyncio.Lock()
    user_lock = USER_VIDEO_LOCKS[user_id]
    async with user_lock:
        status_msg = await update.message.reply_text("📥 កំពុងទាញយកវីដេអូ... សូមរង់ចាំ")
        srt_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_extracted.srt")
        try:
            await video_file.download_to_drive(video_path)
            
            # Check video duration (increased to 20 minutes)
            video_duration = await asyncio.to_thread(get_video_duration, video_path)
            if video_duration > 1260:
                if os.path.exists(video_path):
                    os.remove(video_path)
                await status_msg.edit_text("⚠️ វីដេអូរបស់បងមានប្រវែងលើសពី ២០ នាទីហើយ! ប្រព័ន្ធមិនអាចទទួលយកវីដេអូដែលមានប្រវែងលើសពី ២០ នាទីបានទេ។ សូមផ្ញើវីដេអូខ្លីជាងនេះ។")
                return
                
            user_data[user_id]["video"] = video_path
            try:
                await status_msg.delete()
            except Exception:
                pass
            
            # Try to extract subtitles first (free and instant)
            has_subtitles = await asyncio.to_thread(extract_subtitles_from_video, video_path, srt_path)
            if has_subtitles:
                try:
                    with open(srt_path, 'r', encoding='utf-8') as f:
                        user_data[user_id]["srt_text"] = f.read()
                except UnicodeDecodeError:
                    try:
                        with open(srt_path, 'r', encoding='utf-8-sig') as f:
                            user_data[user_id]["srt_text"] = f.read()
                    except Exception:
                        with open(srt_path, 'r', encoding='latin1') as f:
                            user_data[user_id]["srt_text"] = f.read()
                if os.path.exists(srt_path):
                    os.remove(srt_path)
                    
            # Send original audio MP3 immediately
            await extract_and_send_original_audio(update, context, user_id, video_path, send_prompt_button=(not user_data[user_id]["srt_text"]))
                
        except Exception as e:
            if os.path.exists(srt_path):
                os.remove(srt_path)
            await status_msg.edit_text(f"❌ មិនអាចទាញយកវីដេអូបានទេ: {e}")
            return

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Processes incoming messages (videos, documents, SRT text) and deletes unrelated messages."""
    if not update.message:
        return
        
    # Exclude commands like /start
    if update.message.text and update.message.text.startswith('/'):
        return

    user_id = update.message.from_user.id
    add_user(user_id)
    db_user = get_user(user_id)
    
    is_prem = is_user_premium(user_id)
    
    # Check if user sent a payment keyword or receipt upload
    is_payment_keyword = False
    if update.message.text:
        text_lower = update.message.text.lower()
        payment_words = ["បង់", "លុយ", "រួច", "ហើយ", "ផ្ទេរ", "វេរ", "aba", "bakong", "paid", "done", "verify", "success", "ផ្ទៀងផ្ទាត់"]
        if any(word in text_lower for word in payment_words):
            is_payment_keyword = True
            
    is_receipt_upload = bool(update.message.photo or update.message.document)
    
    # Strictly allow ONLY Premium (paid) users to access the bot features
    if not is_prem:
        # Check if user has any pending payment and try to verify immediately regardless of message content
        try:
            row = get_latest_pending_payment(user_id)
            if row:
                p_md5 = row.get("md5") if isinstance(row, dict) else row[0]
                p_msg_id = row.get("message_id") if isinstance(row, dict) else row[1]
                p_days = row.get("days") if isinstance(row, dict) else row[2]
                status = await check_payment_and_update(user_id, p_md5, p_msg_id, context.bot, days=p_days)
                if status == "SUCCESS":
                    is_prem = True
                    # If the user just wrote a payment keyword or uploaded a receipt photo, we already sent the success menu, so stop here
                    is_video_doc = bool(update.message.document and (
                        (update.message.document.file_name or "").lower().endswith(('.mp4', '.mov', '.mkv', '.avi', '.srt')) or
                        "video" in (update.message.document.mime_type or "").lower()
                    ))
                    has_url = bool(update.message.text and ("http://" in update.message.text or "https://" in update.message.text))
                    if (is_payment_keyword or update.message.photo) and not has_url and not update.message.video and not is_video_doc:
                        return
        except Exception as e:
            print(f"Error auto-verifying on incoming message: {e}")

    if not is_prem:
        if is_payment_keyword or is_receipt_upload:
            await update.message.reply_text(
                "⚠️ **ប្រសិនបើលោកអ្នកបានផ្ទេរប្រាក់រួចរាល់ហើយ សូមប្រញាប់ចុចប៊ូតុង «✅ ផ្ទៀងផ្ទាត់ (Verify)» នៅខាងក្រោមរូបភាព QR កូដ ដែលលោកអ្នកទើបតែបង្កើតឡើង ដើម្បីឱ្យ Bot ដំណើរការបើកគម្រោងជូនបាទបង!**\n\n"
                "*(ចំណាំ៖ ប្រសិនបើផ្ទាំង QR កូដនោះបានហួសកំណត់ ២០ នាទី ឬបាត់ពីផ្ទាំងឆាតហើយ សូមចុច Command /start ឡើងវិញដើម្បីបង្កើត QR ថ្មី រួចទើបចុច ផ្ទៀងផ្ទាត់ ជាមួយលេខប្រតិបត្តិការចាស់របស់លោកអ្នកបាទបង)*",
                parse_mode="Markdown"
            )
        else:
            keyboard = [
                [InlineKeyboardButton("💎 ទិញគម្រោង Premium", callback_data="buy_premium")],
                [InlineKeyboardButton("🤖 Bot ទាញយកវីដេអូ", url="https://t.me/Downloadvideopro168_bot")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                "⚠️ **សូមទិញគម្រោង Premium ដើម្បីប្រើប្រាស់មុខងារនេះ!**\n\n"
                "មុខងារសម្រាយវីដេអូត្រូវបានចាក់សោសម្រាប់តែ Premium Member ប៉ុណ្ណោះ។ "
                "សូមចុចប៊ូតុងខាងក្រោមដើម្បីទូទាត់ប្រាក់ទិញគម្រោង Premium ៖",
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
        return

    if user_id not in user_data:
        user_data[user_id] = {"video": None, "srt_text": None, "messages_to_delete": []}

    matched = False

    # 1. Video upload
    if update.message.video:
        matched = True
        try:
            video_file = await update.message.video.get_file()
        except Exception as e:
            error_str = str(e).lower()
            if "file is too huge" in error_str or "file_stage_0_failed" in error_str or "too large" in error_str or "too big" in error_str:
                await update.message.reply_text(
                    "⚠️ **វីដេអូដែលបងផ្ញើមកមានទំហំធំពេក (លើសពី ២០MB)!**\n\n"
                    "ប្រព័ន្ធ Telegram មិនអនុញ្ញាតឱ្យ Bot ទាញយកឯកសារវីដេអូដែលមានទំហំលើសពី ២០MB ផ្ទាល់ឡើយបាទ។\n\n"
                    "💡 **ដំណោះស្រាយ**៖ សូមបងផ្ញើវីដេអូនោះជា **លីង Kuaishou** ជំនួសវិញ (ប្រព័ន្ធអាចទាញយកបានរហូតដល់ ៥នាទី ទោះជាទំហំ ៧០MB ក៏ដោយ ព្រោះវាទាញយកក្រៅ Telegram ផ្ទាល់)។",
                    parse_mode="Markdown"
                )
            else:
                await update.message.reply_text(f"❌ មិនអាចទាញយកវីដេអូបានទេ៖ {e}")
            return
            
        video_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_input.mp4")
        await process_video_file(update, context, user_id, video_file, video_path)

    # 2. Document upload (could be SRT or Video)
    elif update.message.document:
        doc = update.message.document
        file_name = doc.file_name.lower() if doc.file_name else ""
        mime_type = doc.mime_type.lower() if doc.mime_type else ""
        
        # If it is an SRT file
        if file_name.endswith('.srt') or mime_type == "application/x-subrip" or "srt" in mime_type:
            matched = True
            srt_file = await doc.get_file()
            srt_path = os.path.join(DOWNLOAD_DIR, f"{user_id}.srt")
            
            user_data[user_id]["srt_message_id"] = update.message.message_id
            status_msg = await update.message.reply_text("📥 កំពុងទាញយក File Subtitle SRT...")
            try:
                await srt_file.download_to_drive(srt_path)
                try:
                    with open(srt_path, 'r', encoding='utf-8') as f:
                        user_data[user_id]["srt_text"] = f.read()
                except UnicodeDecodeError:
                    try:
                        with open(srt_path, 'r', encoding='utf-8-sig') as f:
                            user_data[user_id]["srt_text"] = f.read()
                    except Exception:
                        with open(srt_path, 'r', encoding='latin1') as f:
                            user_data[user_id]["srt_text"] = f.read()
                
                if os.path.exists(srt_path):
                    os.remove(srt_path)
                await status_msg.delete()
                
                if not user_data[user_id]["video"]:
                    keyboard = [
                        [
                            InlineKeyboardButton("🌐 បកប្រែឯកសារ SRT នេះ (Translate SRT)", callback_data="srt_action:translate"),
                            InlineKeyboardButton("🎙️ ប្រើសម្រាប់បញ្ចូលសំឡេងវីដេអូ (Video Dub)", callback_data="srt_action:dub")
                        ]
                    ]
                    reply_markup = InlineKeyboardMarkup(keyboard)
                    await update.message.reply_text(
                        "📥 **ទទួលបាន File Subtitle SRT រួចរាល់ហើយ!**\n\n"
                        "សូមជ្រើសរើសជម្រើសដែលបងចង់ធ្វើខាងក្រោម ៖",
                        reply_markup=reply_markup,
                        parse_mode="Markdown"
                    )
                    return
            except Exception as e:
                if os.path.exists(srt_path):
                    os.remove(srt_path)
                await status_msg.edit_text(f"❌ មិនអាចទាញយក File SRT បានទេ: {e}")
                return
                
        # If it is a Video file sent as document
        elif file_name.endswith('.mp4') or mime_type.startswith('video/'):
            matched = True
            try:
                video_file = await doc.get_file()
            except Exception as e:
                error_str = str(e).lower()
                if "file is too huge" in error_str or "file_stage_0_failed" in error_str or "too large" in error_str or "too big" in error_str:
                    await update.message.reply_text(
                        "⚠️ **វីដេអូដែលបងផ្ញើមកមានទំហំធំពេក (លើសពី ២០MB)!**\n\n"
                        "ប្រព័ន្ធ Telegram មិនអនុញ្ញាតឱ្យ Bot ទាញយកឯកសារវីដេអូដែលមានទំហំលើសពី ២០MB ផ្ទាល់ឡើយបាទ។\n\n"
                        "💡 **ដំណោះស្រាយ**៖ សូមបងផ្ញើវីដេអូនោះជា **លីង Kuaishou** ជំនួសវិញ (ប្រព័ន្ធអាចទាញយកបានរហូតដល់ ៥នាទី ទោះជាទំហំ ៧០MB ក៏ដោយ ព្រោះវាទាញយកក្រៅ Telegram ផ្ទាល់)។",
                        parse_mode="Markdown"
                    )
                else:
                    await update.message.reply_text(f"❌ មិនអាចទាញយកវីដេអូបានទេ៖ {e}")
                return
                
            video_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_input.mp4")
            await process_video_file(update, context, user_id, video_file, video_path)

    # 3. Kuaishou or TikTok video URL
    elif update.message.text and ("kuaishou.com" in update.message.text.lower() or "kwaixiaodian.com" in update.message.text.lower() or "tiktok.com" in update.message.text.lower()):
        matched = True
        url_match = re.search(r'(https?://[^\s"]+)', update.message.text)
        url = url_match.group(1) if url_match else update.message.text.strip()
        video_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_input.mp4")
        
        service_name = "TikTok" if "tiktok.com" in url.lower() else "Kuaishou"
        if user_id not in USER_VIDEO_LOCKS:
            USER_VIDEO_LOCKS[user_id] = asyncio.Lock()
        user_lock = USER_VIDEO_LOCKS[user_id]
        async with user_lock:
            status_msg = await update.message.reply_text(f"📥 កំពុងទាញយកវីដេអូពី {service_name}... សូមរង់ចាំ")
            download_success = await asyncio.to_thread(download_kuaishou_video, url, video_path)
            
            if download_success:
                try:
                    # Check video duration (increased to 20 minutes / 1200 seconds with tolerance)
                    video_duration = await asyncio.to_thread(get_video_duration, video_path)
                    if video_duration > 1260:
                        if os.path.exists(video_path):
                            os.remove(video_path)
                        await status_msg.edit_text("⚠️ វីដេអូនៅក្នុង Link របស់បងមានប្រវែងលើសពី ២០ នាទីហើយ! ប្រព័ន្ធមិនអាចទទួលយកវីដេអូដែលមានប្រវែងលើសពី ២០ នាទីបានទេ។ សូមផ្ញើវីដេអូខ្លីជាងនេះ។")
                        return
                        
                    user_data[user_id]["video"] = video_path
                    try:
                        await status_msg.delete()
                    except Exception:
                        pass
                    
                    # Try to extract subtitles first (free and instant)
                    srt_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_extracted.srt")
                    has_subtitles = await asyncio.to_thread(extract_subtitles_from_video, video_path, srt_path)
                    if has_subtitles:
                        try:
                            with open(srt_path, 'r', encoding='utf-8') as f:
                                user_data[user_id]["srt_text"] = f.read()
                        except Exception:
                            pass
                        if os.path.exists(srt_path):
                            os.remove(srt_path)
                    
                    # Send original audio MP3 immediately
                    await extract_and_send_original_audio(update, context, user_id, video_path, send_prompt_button=(not user_data[user_id]["srt_text"]))
                except Exception as vid_err:
                    print(f"Error handling downloaded video for {user_id}: {vid_err}")
                    await update.message.reply_text(f"❌ មានបញ្ហាក្នុងការដំណើរការវីដេអូ៖ {vid_err}")
            else:
                download_bot_markup = InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 Bot ទាញយកវីដេអូ", url="https://t.me/Downloadvideopro168_bot")]
                ])
                try:
                    await status_msg.edit_text(f"❌ ការទាញយកវីដេអូពី {service_name} បរាជ័យ! សូមពិនិត្យលីងរបស់អ្នកឡើងវិញ ឬប្រើប្រាស់ Bot ខាងក្រោមដើម្បីទាញយកជា File MP4 រួចផ្ញើមកទីនេះបាទ៖", reply_markup=download_bot_markup)
                except Exception:
                    await update.message.reply_text(f"❌ ការទាញយកវីដេអូពី {service_name} បរាជ័យ! សូមពិនិត្យលីងរបស់អ្នកឡើងវិញ ឬប្រើប្រាស់ Bot ខាងក្រោមដើម្បីទាញយកជា File MP4 រួចផ្ញើមកទីនេះបាទ៖", reply_markup=download_bot_markup)
                return

    # Direct API Key paste auto-save (supports direct paste or key embedded anywhere in text)
    elif update.message.text and not update.message.text.startswith("/"):
        key_match = re.search(r'(AIza[0-9A-Za-z\-_]{20,50}|AQ\.[0-9A-Za-z\-_]{20,80}|cc_[0-9A-Za-z\-_]{20,80}|nisay-[0-9A-Za-z\-_]{20,80})', update.message.text)
        if key_match:
            matched = True
            raw_key = key_match.group(1).strip()
            update_user_custom_api_key(user_id, raw_key)
            await update.message.reply_text(
                "✅ **រក្សាទុក API Key ផ្ទាល់ខ្លួនជោគជ័យ!**\n\n"
                "ឥឡូវនេះ រាល់ពេលដែលបងបង្កើត File SRT ឬបកប្រែវីដេអូ ប្រព័ន្ធ AI នឹងដំណើរការដោយប្រើប្រាស់ API Key ផ្ទាល់ខ្លួនរបស់បងដោយស្វ័យប្រវត្តិតែម្តងបាទ។",
                parse_mode="Markdown"
            )
            return

    # 4. Direct SRT text copy-paste
    elif update.message.text and "-->" in update.message.text:
        matched = True
        user_data[user_id]["srt_text"] = update.message.text
        user_data[user_id]["srt_message_id"] = update.message.message_id
        
        # Check if the copy-pasted SRT text might be truncated due to Telegram's 4096 character limit
        subtitles = parse_srt_content(update.message.text)
        if subtitles:
            first_start_ms = subtitles[0]['start_ms']
            if first_start_ms > 15000 and len(update.message.text) > 3000:
                await update.message.reply_text(
                    "⚠️ **ប្រុងប្រយ័ត្ន៖ អត្ថបទ SRT របស់បងអាចនឹងត្រូវកាត់ដាច់!**\n\n"
                    f"ប្រព័ន្ធកត់សម្គាល់ឃើញថា អត្ថបទដែលបងផ្ញើមក ចាប់ផ្ដើមនិយាយយឺតខ្លាំង (នៅនាទីទី {int(first_start_ms/1000)} វិនាទី) "
                    "ដែលនេះច្រើនតែកើតឡើងដោយសារ Telegram កាត់ផ្ដាច់ផ្នែកដំបូងចោល (ដោយសារលើសកម្រិត 4096 អក្សរ)។\n\n"
                    "💡 **ដំណោះស្រាយល្អបំផុត**៖ សូមរក្សាទុកអត្ថបទ SRT នោះជា **File (.srt)** រួចផ្ញើជា File នោះមកកាន់ Bot វិញ ដើម្បីកុំឱ្យបាត់បង់ផ្នែកដំបូងៗបាទ។",
                    parse_mode="Markdown"
                )
                
        if not user_data[user_id]["video"]:
            await update.message.reply_text("✅ ទទួលបានអត្ថបទ SRT រួចរាល់! សូមផ្ញើ File វីដេអូ (.mp4) មកបន្តទៀត។")
            return

    # 5. Delete unrelated messages automatically
    if not matched:
        try:
            await update.message.delete()
        except Exception:
            pass
            
        try:
            warn_msg = await update.message.reply_text(
                "⚠️ **សូមផ្ញើតែលីងវីដេអូ ឬឯកសារ SRT ប៉ុណ្ណោះបាទ!**\n"
                "(សារដែលគ្មានប្រយោជន៍ត្រូវបានលុបចេញពីប្រអប់សារដោយស្វ័យប្រវត្ត)",
                parse_mode="Markdown"
            )
            async def delete_warning_after():
                await asyncio.sleep(4)
                try:
                    await warn_msg.delete()
                except Exception:
                    pass
            asyncio.create_task(delete_warning_after())
        except Exception:
            pass
        return

    # If both files/data are present, ask for default voice preference
    if user_data[user_id]["video"] and user_data[user_id]["srt_text"]:
        # Delete previous voice select keyboard if it exists to ensure only one is visible
        old_msg_id = user_data[user_id].get("voice_select_message_id")
        if old_msg_id:
            try:
                await context.bot.delete_message(chat_id=user_id, message_id=old_msg_id)
            except Exception:
                pass
                
        keyboard = [
            [
                InlineKeyboardButton("🎙️ បញ្ចូលសំឡេងដោយ Auto", callback_data="voice_pref:auto")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        msg = await update.message.reply_text(
            "🎭 **ទទួលបានអត្ថបទ Subtitle SRT រួចរាល់ហើយ!**\n\n"
            "👉 សូមចុចប៊ូតុងខាងក្រោមដើម្បីបង្កើត File សំឡេងខ្មែរ ដោយប្រព័ន្ធនឹង **Detect សំឡេងប្រុស ឬស្រីតាមតួអង្គដោយស្វ័យប្រវត្តិតែម្តង (Auto-Switch)** ៖",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
        user_data[user_id]["voice_select_message_id"] = msg.message_id

async def voice_selection_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles voice selection callback query."""
    query = update.callback_query
    try:
        await query.answer()
    except Exception as e:
        print(f"Failed to answer callback query: {e}")
    
    user_id = query.from_user.id
    data = query.data
    
    if data == "srt_action:dub":
        if user_id not in user_data or not user_data[user_id].get("srt_text"):
            await query.message.reply_text("❌ មិនអាចស្វែងរកទិន្នន័យ Subtitle ឡើយបាទ។ សូមផ្ញើឯកសារ SRT សារជាថ្មី។")
            return
        await query.message.edit_text(
            "🎙️ **បានកំណត់យក Subtitle SRT រួចរាល់សម្រាប់បញ្ចូលសំឡេង!**\n\n"
            "👉 សូមបងផ្ញើឯកសារវីដេអូ (.mp4) មកបន្តទៀតបាទ។",
            parse_mode="Markdown"
        )
        return

    if data == "srt_action:translate":
        if user_id not in user_data or not user_data[user_id].get("srt_text"):
            await query.message.reply_text("❌ មិនអាចស្វែងរកទិន្នន័យ Subtitle ឡើយបាទ។ សូមផ្ញើឯកសារ SRT សារជាថ្មី។")
            return
            
        original_srt = user_data[user_id]["srt_text"]
        await query.message.edit_text(
            "⏳ **កំពុងបកប្រែ Subtitle SRT ទៅជាភាសាខ្មែរ...**\n"
            "ប្រព័ន្ធ AI Google Gemini (gemini-2.5-flash) កំពុងដំណើរការបកប្រែ រក្សា Timecodes និង Speaker Tags រួចរាល់បាទ។\n\n"
            "*(សូមរង់ចាំពីរបីវិនាទី បន្ទាប់មក Bot នឹងផ្ញើ File SRT ដែលបកប្រែរួចជូនបង)*",
            parse_mode="Markdown"
        )
        
        # Load API keys
        add_user(user_id)
        db_user = get_user(user_id)
        usage_count = db_user.get("usage_count", 0) or 0
        
        # Check if new day reset is needed for quota
        from datetime import timezone, timedelta
        current_date = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")
        if db_user.get("last_use_date") != current_date:
            usage_count = 0
            update_user_quota(user_id, 0, current_date)
            
        custom_key = db_user.get("custom_api_key")
        if not (custom_key and custom_key.strip()):
            custom_key = DEFAULT_SYSTEM_API_KEY
            
        if not (custom_key and custom_key.strip()):
            await query.message.reply_text(
                "⚠️ **សូមកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បងជាមុនសិន!**\n\n"
                "ដើម្បីឱ្យប្រព័ន្ធ AI ដំណើរការបកប្រែ Subtitle SRT សូមបងកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បងតាមរយៈបញ្ជា ៖\n"
                "👉 `/setkey <API_KEY_របស់បង>`\n"
                "*(ឬគ្រាន់តែ Copy API Key នោះផ្ញើចូលក្នុង Chat នេះផ្ទាល់)*\n\n"
                "💡 **របៀបយក API Key ដោយឥតគិតថ្លៃ (Free ១០០%) ៖**\n"
                "1. ចូលទៅកាន់ 👉 [Google AI Studio](https://aistudio.google.com/)\n"
                "2. ចុច **«Get API key»** រួចចុច **«Create API key»**\n"
                "3. Copy Key នោះរួចផ្ញើមកកាន់ Bot នេះបាទ។",
                parse_mode="Markdown",
                disable_web_page_preview=True
            )
            return

        keys_to_try = [(custom_key.strip(), False)]
        if custom_key.strip() != DEFAULT_SYSTEM_API_KEY:
            keys_to_try.append((DEFAULT_SYSTEM_API_KEY, True))
        for k_pool in GEMINI_API_KEYS_POOL:
            if (k_pool, True) not in keys_to_try:
                keys_to_try.append((k_pool, True))
            
        try:
            # Perform translation
            translated_srt, used_key, is_admin_used = await translate_srt_with_fallback(original_srt, keys_to_try)
            
            # Increment quota if paid key was used successfully
            if is_admin_used:
                new_count = usage_count + 1
                update_user_quota(user_id, new_count, current_date)
                print(f"Incremented paid API usage count for User {user_id} to {new_count}")
                
            # Write to temporary file and send to user
            os.makedirs(DOWNLOAD_DIR, exist_ok=True)
            out_file_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_translated.srt")
            with open(out_file_path, 'w', encoding='utf-8') as f:
                f.write(translated_srt)
                
            await context.bot.send_document(
                chat_id=user_id,
                document=open(out_file_path, 'rb'),
                filename=f"translated_{user_id}.srt",
                caption=(
                    "🌐 **បកប្រែឯកសារ Subtitle SRT រួចរាល់ដោយជោគជ័យ!**\n\n"
                    "👉 នេះជា File SRT ជាភាសាខ្មែរ ដែលរក្សាទុក Timecodes និង Speaker Tags រួចជាស្រេចបាទបង។"
                ),
                parse_mode="Markdown"
            )
            
            # Cleanup
            if os.path.exists(out_file_path):
                os.remove(out_file_path)
                
            # Reassure user of cost context cleanup (REST requests are stateless)
            print(f"Stateless translation session finalized. No context retained for User {user_id}.")
            
        except Exception as err:
            import traceback
            print("SRT Translation failed:")
            print(traceback.format_exc())
            clean_err = str(err).strip()
            
            has_custom = bool(custom_key and custom_key.strip())
            
            if "RESOURCE_EXHAUSTED" in clean_err or "429" in clean_err or "QuotaFailure" in clean_err:
                if has_custom:
                    clean_err = (
                        "API Key ផ្ទាល់ខ្លួនរបស់បង ឬ Key របស់ Bot ជួបបញ្ហាកូតាជាមួយ Google (Quota Exceeded / 429)។\n\n"
                        "💡 *អនុសាសន៍៖* សូមពិនិត្យមើល API Key ផ្ទាល់ខ្លួនរបស់បងឡើងវិញ ឬបង្កើត API Key ថ្មីមួយផ្សេងទៀតជំនួសវិញបាទ។"
                    )
                else:
                    clean_err = (
                        "កូតា API Key ឥតគិតថ្លៃរួមរបស់ Bot ត្រូវបានប្រើប្រាស់អស់ហើយសម្រាប់ថ្ងៃនេះ (Quota Exceeded)។\n\n"
                        "💡 *អនុសាសន៍៖* សូមបងប្រើប្រាស់បញ្ជា `/setkey <API_KEY_របស់បង>` ដើម្បីកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បង (បង្កើតដោយឥតគិតថ្លៃ ១០០% ក្នុងរយៈពេល ១ នាទីតាម [Google AI Studio](https://aistudio.google.com/)) ដើម្បីទទួលបានល្បឿនលឿនបំផុត និងមានកូតាផ្ទាល់ខ្លួនប្រើប្រាស់មិនកំណត់បាទ។"
                    )
            elif "PERMISSION_DENIED" in clean_err or "403" in clean_err:
                if has_custom:
                    clean_err = (
                        "API Key ផ្ទាល់ខ្លួនរបស់បង ឬ Key របស់ Bot ត្រូវបានបដិសេធសិទ្ធិចូលប្រើប្រាស់ដោយ Google (Permission Denied / 403)។\n\n"
                        "💡 *អនុសាសន៍៖* សូមពិនិត្យមើល API Key ផ្ទាល់ខ្លួនរបស់បង ឬជំនួសដោយ API Key ថ្មីមួយផ្សេងទៀតបាទ។"
                    )
                else:
                    clean_err = (
                        "គម្រោង API Key នេះត្រូវបានបដិសេធសិទ្ធិចូលប្រើប្រាស់ដោយ Google (Permission Denied)។\n\n"
                        "💡 *អនុសាសន៍៖* សូមបងប្រើប្រាស់បញ្ជា `/setkey <API_KEY_របស់បង>` ដើម្បីកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បង (បង្កើតដោយឥតគិតថ្លៃ ១០០% ក្នុងរយៈពេល ១ នាទីតាម [Google AI Studio](https://aistudio.google.com/)) ដើម្បីចៀសវាងការប៉ះពាល់ពី Key រួមរបស់ Bot បាទ។"
                    )
            elif "503" in clean_err or "UNAVAILABLE" in clean_err:
                clean_err = (
                    "ម៉ាស៊ីនមេរបស់ Google Gemini កំពុងមានភាពកកស្ទះខ្លាំងជាបណ្ដោះអាសន្ន (Service Unavailable / 503)។\n\n"
                    "👉 ម៉ាស៊ីនមេរបស់ Google អាចនឹងបើកឱ្យដំណើរការឡើងវិញជាធម្មតាក្នុងរយៈពេលពីរបីនាទីទៀតបាទ។\n"
                    "សូមបងសាកល្បងចុចម្ដងទៀតនៅពេលបន្តិចទៀតនេះបាទ។\n\n"
                    "*(បញ្ជាក់៖ ហើយនេះជាបញ្ហារបស់ Google មិនមែនបញ្ហា Bot ឡើយបាទ)*"
                )
            elif not clean_err:
                clean_err = "ប្រព័ន្ធមិនអាចភ្ជាប់ទៅកាន់ Google Cloud បានទេ (Timeout)។ សូមព្យាយាមចុចម្ដងទៀត។"
                
            await query.message.reply_text(
                f"⚠️ **ការបកប្រែ SRT តាមរយៈ Gemini បរាជ័យ៖**\n\n"
                f"{clean_err}",
                parse_mode="Markdown"
            )
        return

    if data == "view_premium_list":
        if user_id != 1043240083:
            try:
                await query.answer("⚠️ គ្មានសិទ្ធិចូលប្រើប្រាស់ឡើយ។", show_alert=True)
            except Exception:
                pass
            return
            
        # Fetch premium users
        now = int(time.time())
        rows = db_fetchall("""
            SELECT telegram_id, premium_until FROM users 
            WHERE is_premium = 1 AND (premium_until > ? OR premium_until = 0 OR premium_until IS NULL)
            ORDER BY premium_until ASC
        """, (now,))
        
        if not rows:
            await query.message.reply_text("❌ គ្មានគណនី Premium សកម្មឡើយបាទ។")
            return
            
        # Format list
        lines = []
        for idx, r in enumerate(rows, 1):
            tg_id = r.get("telegram_id") if isinstance(r, dict) else r[0]
            expiry = r.get("premium_until") if isinstance(r, dict) else r[1]
            if expiry == 0 or expiry is None:
                rem_str = "ពេញជីវិត (Lifetime)"
            else:
                diff = expiry - now
                if diff <= 0:
                    continue
                d = diff // 86400
                h = (diff % 86400) // 3600
                m = (diff % 3600) // 60
                if d > 0:
                    rem_str = f"{d} ថ្ងៃ {h} ម៉ោង"
                elif h > 0:
                    rem_str = f"{h} ម៉ោង {m} នាទី"
                else:
                    rem_str = f"{m} នាទី"
            
            label = "Admin" if tg_id == 1043240083 else "User"
            lines.append(f"{idx}. [{label} {tg_id}](tg://user?id={tg_id}) ៖ នៅសល់ `{rem_str}`")
            
        full_text = "📋 **បញ្ជីគណនី Premium ដែលកំពុងមានសុពលភាព ៖**\n\n"
        message_chunk = ""
        chunks = []
        
        for line in lines:
            if len(full_text + message_chunk + line + "\n") > 4000:
                chunks.append(full_text + message_chunk)
                message_chunk = line + "\n"
                full_text = ""
            else:
                message_chunk += line + "\n"
        if message_chunk:
            chunks.append(full_text + message_chunk)
            
        for chunk in chunks:
            await query.message.reply_text(chunk, parse_mode="Markdown")
        return
        
    if user_id not in user_data:
        user_data[user_id] = {"video": None, "srt_text": None, "messages_to_delete": []}
        
    # Enforce premium check on video processing operations
    if data == "auto_generate_srt" or data.startswith("voice_pref:"):
        if not is_user_premium(user_id):
            # Try to verify latest pending payment first in case payment just cleared
            try:
                row = get_latest_pending_payment(user_id)
                if row:
                    p_md5 = row.get("md5") if isinstance(row, dict) else row[0]
                    p_msg_id = row.get("message_id") if isinstance(row, dict) else row[1]
                    p_days = row.get("days") if isinstance(row, dict) else row[2]
                    await check_payment_and_update(user_id, p_md5, p_msg_id, context.bot, days=p_days)
            except Exception as e:
                print(f"Error auto-verifying in callback: {e}")

        if not is_user_premium(user_id):
            keyboard = [[InlineKeyboardButton("💎 ទិញគម្រោង Premium", callback_data="buy_premium")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text(
                "⚠️ **សូមទិញគម្រោង Premium ដើម្បីប្រើប្រាស់មុខងារនេះ!**\n\n"
                "សិទ្ធិ Premium របស់បងបានអស់កំណត់ហើយបាទ។ "
                "សូមចុចប៊ូតុងខាងក្រោមដើម្បីទូទាត់ប្រាក់ទិញគម្រោង Premium ៖",
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
            return
        
    if data == "auto_generate_srt":
        # Ensure user is in database
        add_user(user_id)
        db_user = get_user(user_id)
        if not db_user:
            await query.message.reply_text("❌ រកមិនឃើញទិន្នន័យរបស់អ្នកនៅក្នុងប្រព័ន្ធឡើយបាទ។")
            return
            
        from datetime import timezone, timedelta
        current_date = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")
        
        # Check if new day reset is needed
        usage_count = db_user.get("usage_count", 0) or 0
        if db_user.get("last_use_date") != current_date:
            usage_count = 0
            update_user_quota(user_id, 0, current_date)
            
        custom_key = db_user.get("custom_api_key")
        if not (custom_key and custom_key.strip()):
            custom_key = DEFAULT_SYSTEM_API_KEY

        if not (custom_key and custom_key.strip()):
            await query.message.reply_text(
                "⚠️ **សូមកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បងជាមុនសិន!**\n\n"
                "ដើម្បីឱ្យប្រព័ន្ធ AI ដំណើរការស្តាប់សំឡេង បកប្រែ និងបង្កើត File SRT សូមបងកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បងតាមរយៈបញ្ជា ៖\n"
                "👉 `/setkey <API_KEY_របស់បង>`\n"
                "*(ឬគ្រាន់តែ Copy API Key នោះផ្ញើចូលក្នុង Chat នេះផ្ទាល់)*\n\n"
                "💡 **របៀបយក API Key ដោយឥតគិតថ្លៃ (Free ១០០%) ៖**\n"
                "1. ចូលទៅកាន់ 👉 [Google AI Studio](https://aistudio.google.com/)\n"
                "2. ចុច **«Get API key»** រួចចុច **«Create API key»**\n"
                "3. Copy Key នោះរួចផ្ញើមកកាន់ Bot នេះបាទ។",
                parse_mode="Markdown",
                disable_web_page_preview=True
            )
            return
            
        keys_to_try = [(custom_key.strip(), False)]
        if custom_key.strip() != DEFAULT_SYSTEM_API_KEY:
            keys_to_try.append((DEFAULT_SYSTEM_API_KEY, True))
        for k_pool in GEMINI_API_KEYS_POOL:
            if (k_pool, True) not in keys_to_try:
                keys_to_try.append((k_pool, True))
        if custom_key.strip() != DEFAULT_SYSTEM_API_KEY:
            keys_to_try.append((DEFAULT_SYSTEM_API_KEY, True))
                
        original_mp3_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_original_bgm.mp3")
        if not os.path.exists(original_mp3_path):
            if user_data[user_id]["video"] and os.path.exists(user_data[user_id]["video"]):
                extract_msg = await query.message.reply_text("🎵 កំពុងទាញយកសំឡេងដើមចេញពីវីដេអូ...")
                try:
                    cmd = [
                        "ffmpeg", "-y",
                        "-threads", "0",
                        "-i", user_data[user_id]["video"],
                        "-vn",
                        "-acodec", "libmp3lame",
                        "-b:a", "128k",
                        original_mp3_path
                    ]
                    await asyncio.to_thread(subprocess.run, cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
                    await extract_msg.delete()
                except Exception as extract_err:
                    await extract_msg.edit_text(f"❌ មិនអាចទាញយកសំឡេងដើមបានទេ៖ {extract_err}")
                    return
            else:
                await query.message.reply_text("❌ រកមិនឃើញឯកសារវីដេអូសម្រាប់បង្កើត SRT ឡើយបាទ។ សូមផ្ញើវីដេអូមកម្ដងទៀត។")
                return
                
        transcribe_msg = await query.message.reply_text(
            "🎙️ **កំពុងដំណើរការ Nisay AI Gateway (100M Plan)...**\n"
            "កំពុងស្ដាប់យល់ន័យ បកប្រែភាសាចិនមកខ្មែរ\n"
            "និងបែងចែកសំឡេងប្រុស/ស្រីដោយស្វ័យប្រវត្ត...\n\n"
            "▓▓▓ [░░░░░░░░░░] 0% រង់ចាំ...\n\n"
            "👉 អាចប្រើពេលប្រហែល ២០ ទៅ ៤០ វិនាទីបាទ",
            parse_mode="Markdown"
        )
        
        # Start the transcription task using fallback pool
        transcribe_task = asyncio.create_task(transcribe_audio_to_srt_with_fallback(original_mp3_path, keys_to_try))
        
        # Progress bar updater task
        async def update_progress():
            start_time = asyncio.get_event_loop().time()
            dur_sec = 0
            duration_info = ""
            try:
                from pydub.utils import mediainfo
                info = mediainfo(original_mp3_path)
                dur_sec = float(info.get("duration", 0))
                if dur_sec > 0:
                    duration_info = f"🎬 ប្រវែងវីដេអូ៖ {int(dur_sec // 60)} នាទី {int(dur_sec % 60)} វិនាទី\n"
            except Exception:
                pass
                
            # Estimated processing duration roughly 30% to 50% of video duration, minimum 35s
            estimated_total = max(35.0, dur_sec * 0.45)
            last_text = ""
            
            while not transcribe_task.done():
                elapsed = int(asyncio.get_event_loop().time() - start_time)
                # Calculate smooth progress percentage up to 98%
                pct = min(98, max(5, int((elapsed / estimated_total) * 90)))
                
                # Dynamic status explanation
                if pct < 35:
                    step_status = "📤 កំពុងបញ្ជូនទិន្នន័យសំឡេងទៅកាន់ Nisay AI Gateway..."
                elif pct < 75:
                    step_status = "🎙️ Nisay Transcribe កំពុងស្ដាប់ យល់ន័យ និងបែងចែកសំឡេង..."
                elif pct < 95:
                    step_status = "✍️ Nisay AI កំពុងបកប្រែជាភាសាខ្មែរ..."
                else:
                    step_status = "✨ ជិតរួរាល់ហើយ! កំពុងបញ្ចប់ការរៀបចំ Subtitle ចុងក្រោយ..."
                    
                filled = min(10, max(0, int(pct / 10)))
                bar = "█" * filled + "░" * (10 - filled)
                progress_text = (
                    "⚡ **កំពុងដំណើរការ Nisay AI Gateway (100M Tokens Plan)...**\n\n"
                    f"{duration_info}"
                    f"⏳ រយៈពេលដំណើរការ៖ {elapsed} វិនាទី\n"
                    f"📊 ស្ថានភាព៖ {step_status}\n\n"
                    f"▓▓▓ [{bar}] {pct}% រង់ចាំ...\n\n"
                    "👉 សូមកុំទាន់ចាកចេញពីផ្ទាំងនេះបាទ"
                )
                if progress_text != last_text:
                    try:
                        await transcribe_msg.edit_text(progress_text, parse_mode="Markdown")
                        last_text = progress_text
                    except Exception:
                        pass
                await asyncio.sleep(3)
                
        update_task = asyncio.create_task(update_progress())
        
        try:
            srt_text, used_key, is_admin_used = await transcribe_task
            update_task.cancel()  # Stop updater immediately
            if srt_text and len(srt_text.strip()) > 0:
                user_data[user_id]["srt_text"] = srt_text
                
                # Show 100% completed state briefly before delete
                final_bar = "█" * 10
                final_text = (
                    "🎙️ **កំពុងដំណើរការ Nisay AI Gateway (100M Plan)...**\n"
                    "កំពុងស្ដាប់យល់ន័យ បកប្រែភាសាចិនមកខ្មែរ\n"
                    "និងបែងចែកសំឡេងប្រុស/ស្រីដោយស្វ័យប្រវត្ត...\n\n"
                    f"▓▓▓ [{final_bar}] 100% ជោគជ័យ!"
                )
                try:
                    await transcribe_msg.edit_text(final_text, parse_mode="Markdown")
                    await asyncio.sleep(1.0)
                except Exception:
                    pass
                await transcribe_msg.delete()
                
                auto_srt_path = os.path.join(DOWNLOAD_DIR, f"{user_id}_auto_generated.srt")
                with open(auto_srt_path, "w", encoding="utf-8") as srt_file:
                    srt_file.write(srt_text)
                user_data[user_id]["srt_path"] = auto_srt_path
                    
                if is_admin_used or (custom_key and (custom_key.startswith("cc_") or custom_key.startswith("nisay-") or custom_key == DEFAULT_SYSTEM_API_KEY)):
                    caption_text = (
                        f"📄 **នេះជាឯកសារ Subtitle SRT ខ្មែរដែលប្រព័ន្ធ AI បង្កើតជូនដោយស្វ័យប្រវត្តបាទ!**\n"
                        f"*(ដំណើរការដោយ Nisay AI Gateway 100M Tokens Plan · Transcribe & Translate)*"
                    )
                else:
                    caption_text = (
                        f"📄 **នេះជាឯកសារ Subtitle SRT ខ្មែរដែលប្រព័ន្ធ AI បង្កើតជូនដោយស្វ័យប្រវត្តបាទ!**\n"
                        f"*(ដកចេញពី API Key ផ្ទាល់ខ្លួនរបស់បង)*"
                    )
                    
                with open(auto_srt_path, "rb") as srt_file:
                    await context.bot.send_document(
                        chat_id=query.message.chat_id,
                        document=srt_file,
                        filename=f"auto_subtitles_{user_id}.srt",
                        caption=caption_text
                    )
                # Keep auto_srt_path on disk as safety fallback until dubbing completes
                    
                old_msg_id = user_data[user_id].get("voice_select_message_id")
                if old_msg_id:
                    try: await context.bot.delete_message(chat_id=user_id, message_id=old_msg_id)
                    except Exception: pass
                    
                keyboard = [
                    [
                        InlineKeyboardButton("🎙️ បញ្ចូលសំឡេងដោយ Auto", callback_data="voice_pref:auto")
                    ]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                msg = await query.message.reply_text(
                    "🎭 **ទទួលបាន Subtitle SRT រួចរាល់ដោយស្វ័យប្រវត្ត!**\n\n"
                    "👉 សូមចុចប៊ូតុងខាងក្រោមដើម្បីបង្កើត File សំឡេងខ្មែរ ដោយប្រព័ន្ធនឹង **Detect សំឡេងប្រុស ឬស្រីតាមតួអង្គដោយស្វ័យប្រវត្តិតែម្តង (Auto-Switch)** ៖",
                    reply_markup=reply_markup,
                    parse_mode="Markdown"
                )
                user_data[user_id]["voice_select_message_id"] = msg.message_id
                return
            else:
                raise Exception("Empty SRT output from Gemini")
        except Exception as gemini_err:
            import traceback
            print("Gemini transcription failed:")
            print(traceback.format_exc())
            clean_err = str(gemini_err).strip()
            
            db_user_check = get_user(user_id)
            has_custom = bool(db_user_check and db_user_check.get("custom_api_key") and db_user_check.get("custom_api_key").strip())
            
            # Beautify common API errors for Cambodian users
            if "402" in clean_err or "prepayment" in clean_err.lower() or "billing" in clean_err.lower():
                clean_err = (
                    "💳 **Google API Key របស់បងបានជាប់គម្រោង Paid Billing តែគ្មាន Credit ($0.00) (Status 402)៖**\n\n"
                    "Google បានផ្អាកដំណើរការ Key នេះព្រោះវាត្រូវបានបង្កើតនៅលើ Project ដែលជាប់គម្រោងគិតលុយ (Pay-as-you-go) តែគ្មានសមតុល្យទឹកប្រាក់។\n\n"
                    "💡 **របៀបបង្កើត Key ឥតគិតថ្លៃ ១០០% (Free Tier) ៖**\n"
                    "1. ចូលទៅកាន់ 👉 [Google AI Studio](https://aistudio.google.com/)\n"
                    "2. ចុច **«Get API key»**\n"
                    "3. ចុច **«Create API key in new project»** (ជ្រើសរើស Project ថ្មីដែលជា Free មិនបាច់ដាក់កាតធនាគារ)\n"
                    "4. Copy Key ថ្មីនោះផ្ញើមកកាន់ Bot តាមបញ្ជា ៖ `/setkey <KEY_ថ្មី>`"
                )
            elif "RESOURCE_EXHAUSTED" in clean_err or "429" in clean_err or "QuotaFailure" in clean_err:
                if has_custom:
                    clean_err = (
                        "API Key ផ្ទាល់ខ្លួនរបស់បង ឬ Key របស់ Bot ជួបបញ្ហាកូតាជាមួយ Google (Quota Exceeded / 429)។\n\n"
                        "💡 *អនុសាសន៍៖* សូមពិនិត្យមើល API Key ផ្ទាល់ខ្លួនរបស់បងឡើងវិញ ឬបង្កើត API Key ថ្មីមួយផ្សេងទៀតជំនួសវិញបាទ។"
                    )
                else:
                    clean_err = (
                        "កូតា API Key ឥតគិតថ្លៃរួមរបស់ Bot ត្រូវបានប្រើប្រាស់អស់ហើយសម្រាប់ថ្ងៃនេះ (Quota Exceeded)។\n\n"
                        "💡 *អនុសាសន៍៖* សូមបងប្រើប្រាស់បញ្ជា `/setkey <API_KEY_របស់បង>` ដើម្បីកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បង (បង្កើតដោយឥតគិតថ្លៃ ១០០% ក្នុងរយៈពេល ១ នាទីតាម [Google AI Studio](https://aistudio.google.com/)) ដើម្បីទទួលបានល្បឿនលឿនបំផុត និងមានកូតាផ្ទាល់ខ្លួនប្រើប្រាស់មិនកំណត់បាទ។"
                    )
            elif "PERMISSION_DENIED" in clean_err or "403" in clean_err:
                if has_custom:
                    clean_err = (
                        "API Key ផ្ទាល់ខ្លួនរបស់បង ឬ Key របស់ Bot ត្រូវបានបដិសេធសិទ្ធិចូលប្រើប្រាស់ដោយ Google (Permission Denied / 403)។\n\n"
                        "💡 *អនុសាសន៍៖* សូមពិនិត្យមើល API Key ផ្ទាល់ខ្លួនរបស់បង ឬជំនួសដោយ API Key ថ្មីមួយផ្សេងទៀតបាទ។"
                    )
                else:
                    clean_err = (
                        "គម្រោង API Key នេះត្រូវបានបដិសេធសិទ្ធិចូលប្រើប្រាស់ដោយ Google (Permission Denied)។\n\n"
                        "💡 *អនុសាសន៍៖* សូមបងប្រើប្រាស់បញ្ជា `/setkey <API_KEY_របស់បង>` ដើម្បីកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បង (បង្កើតដោយឥតគិតថ្លៃ ១០០% ក្នុងរយៈពេល ១ នាទីតាម [Google AI Studio](https://aistudio.google.com/)) ដើម្បីចៀសវាងការប៉ះពាល់ពី Key រួមរបស់ Bot បាទ។"
                    )
            elif "503" in clean_err or "UNAVAILABLE" in clean_err:
                clean_err = (
                    "ម៉ាស៊ីនមេរបស់ Google Gemini កំពុងមានភាពកកស្ទះខ្លាំងជាបណ្ដោះអាសន្ន (Service Unavailable / 503)។\n\n"
                    "👉 ម៉ាស៊ីនមេរបស់ Google អាចនឹងបើកឱ្យដំណើរការឡើងវិញជាធម្មតាក្នុងរយៈពេលពីរបីនាទីទៀតបាទ។\n"
                    "សូមបងសាកល្បងចុចម្ដងទៀតនៅពេលបន្តិចទៀតនេះបាទ។\n\n"
                    "*(បញ្ជាក់៖ ហើយនេះជាបញ្ហារបស់ Google មិនមែនបញ្ហា Bot ឡើយបាទ)*"
                )
            elif not clean_err:
                clean_err = "ប្រព័ន្ធមិនអាចភ្ជាប់ទៅកាន់ Google Cloud បានទេ (Timeout)។ សូមព្យាយាមចុចម្ដងទៀត។"
                
            await transcribe_msg.edit_text(
                f"⚠️ **ការបង្កើត SRT ដោយស្វ័យប្រវត្តតាមរយៈ Gemini បរាជ័យ៖**\n\n"
                f"{clean_err}\n\n"
                f"👉 ឬបងអាចផ្ញើ File SRT មកដោយដៃវិញបាទ។",
                parse_mode="Markdown",
                disable_web_page_preview=True
            )
            return

    # PAYMENT HANDLERS
    if data == "buy_premium":
        checkout_text = (
            "📊 **សូមជ្រើសរើសកញ្ចប់គម្រោង Premium៖**\n\n"
            "សូមជ្រើសរើសរយៈពេលគម្រោងដែលលោកអ្នកចង់ទូទាត់ទិញខាងក្រោម៖"
        )
        keyboard = [
            [InlineKeyboardButton(text="📅 ១៥ ថ្ងៃ ($3.99)", callback_data="buy_pack:15:3.99")],
            [InlineKeyboardButton(text="📅 ១ ខែ ($5.00)", callback_data="buy_pack:30:5.00")],
            [InlineKeyboardButton(text="📅 ៣ ខែ ($9.99)", callback_data="buy_pack:90:9.99")],
            [InlineKeyboardButton(text="🔙 ត្រឡប់ក្រោយ", callback_data="back_to_start")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text(checkout_text, reply_markup=reply_markup, parse_mode="Markdown")
        return

    elif data.startswith("buy_pack:"):
        import urllib.parse
        parts = data.split(":")
        days = int(parts[1])
        price = float(parts[2])
        
        # Edit the message immediately to show progress and avoid Telegram button load freeze
        try:
            await query.edit_message_text(
                "⏳ **កំពុងបង្កើត QR Code សម្រាប់ទូទាត់ប្រាក់... សូមរង់ចាំមួយភ្លែតបាទ!**",
                parse_mode="Markdown"
            )
        except Exception:
            pass
        
        # 1. Generate dynamic transaction using JLA Payway API (primary)
        txn_id = f"TL{int(time.time())}{''.join(random.choices(string.digits, k=4))}"
        qr_payload = None
        merchant_name = "CHENDA TOLA"
        checkout_url = None
        deeplink_url = None
        qr_card_bytes = None
        
        try:
            from curl_cffi.requests import AsyncSession
            async with AsyncSession() as session:
                jla_payload = {
                    "amount": f"{price:.2f}",
                    "tran_id": txn_id,
                    "aba_data": PAYWAY_LINK,
                    "webhook": "https://subtitle-movie-bot-pnok.onrender.com/webhook/payment",
                    "user_id": str(user_id),
                    "remark": str(user_id)
                }
                response = await session.post(
                    f"{JLA_PAYWAY_BASE_URL}/api/create-tran",
                    json=jla_payload,
                    impersonate="chrome",
                    timeout=20
                )
                print(f"JLA Payway API response status: {response.status_code}")
                if response.status_code in [200, 201]:
                    res_json = response.json()
                    if res_json.get("success"):
                        checkout_url = res_json.get("checkout_url")
                        deeplink_url = res_json.get("deeplink")
                        data_obj = res_json.get("data") or {}
                        qr_payload = data_obj.get("qr_string")
                        if not qr_payload and deeplink_url and "qrcode=" in deeplink_url:
                            qr_payload = urllib.parse.unquote(deeplink_url.split("qrcode=")[1])
                        summary = data_obj.get("transaction_summary") or {}
                        merchant_info = summary.get("merchant") or {}
                        merchant_name = merchant_info.get("company") or merchant_info.get("outlet_name") or "CHENDA TOLA"
                        print(f"Generated dynamic JLA Payway transaction: {txn_id} (Merchant: {merchant_name})")
        except Exception as e:
            print(f"Failed to generate transaction from JLA Payway API: {e}")

        # Fallback to payment-system.dev if JLA Payway fails
        if not qr_payload:
            api_url2 = f"https://www.payment-system.dev/api/v1/?type=generate_qr&api_token={PAYMENT_SYSTEM_API_TOKEN}&amount={price:.2f}"
            try:
                from curl_cffi.requests import AsyncSession
                async with AsyncSession() as session:
                    resp2 = await session.get(api_url2, impersonate="chrome", timeout=15)
                    if resp2.status_code in [200, 201]:
                        res_json2 = resp2.json()
                        if res_json2.get("status") == "success" and res_json2.get("data"):
                            qr_data = res_json2["data"][0]
                            qr_payload = qr_data.get("qr")
                            txn_id = qr_data.get("md5")
                            merchant_name = qr_data.get("merchant_name") or "ចិន្តា​ តុលា"
                            checkout_url = qr_data.get("checkout")
                            deeplink_url = qr_data.get("deeplink_by_qr")
            except Exception as err:
                print(f"Fallback payment API failed: {err}")
                
        # Fallback to static QR payload if all APIs fail
        if not qr_payload:
            txn_id = "TXN" + "".join(random.choices(string.ascii_uppercase + string.digits, k=10))
            qr_payload = "00020101021115311974011600520446BONG1000231208129200016tola_chenda@bkrt5204599953031165802KH5911Tola Chenda6010Phnom Penh63040E3E"
            checkout_url = PAYWAY_LINK
        
        checkout_text = (
            f"💳 **ការទូទាត់ប្រាក់ទិញគម្រោង Premium ({days} ថ្ងៃ)**\n\n"
            f"👤 គណនីទទួល៖ **{merchant_name} (ABA PayWay)**\n"
            f"💵 តម្លៃ៖ **${price:.2f} USD** (ប្រើប្រាស់បាន {days} ថ្ងៃ)\n"
            f"🆔 លេខប្រតិបត្តិការ (Txn ID)៖\n`{txn_id}`\n\n"
            "👆 សូមស្កេនរូបភាព QR ខាងលើ ឬចុចប៊ូតុងខាងក្រោម ៖"
        )
        keyboard = []
        # Telegram Bot API strictly allows only http:// and https:// in InlineKeyboardButton url (rejects abamobilebank://)
        valid_deeplink = deeplink_url if (deeplink_url and (deeplink_url.startswith("http://") or deeplink_url.startswith("https://"))) else None
        
        if checkout_url and (checkout_url.startswith("http://") or checkout_url.startswith("https://")):
            keyboard.append([InlineKeyboardButton(text="📱 បង់តាម ABA Mobile / Web", url=checkout_url)])
        elif valid_deeplink:
            keyboard.append([InlineKeyboardButton(text="📱 បង់តាម ABA Mobile / Bakong", url=valid_deeplink)])
        elif PAYWAY_LINK:
            keyboard.append([InlineKeyboardButton(text="📱 បង់តាម ABA PayWay", url=PAYWAY_LINK)])
            
        keyboard.append([
            InlineKeyboardButton(text="✅ ផ្ទៀងផ្ទាត់ (Verify)", callback_data=f"verify_payment:{txn_id}:{days}:{price}"),
            InlineKeyboardButton(text="❌ បោះបង់ (Cancel)", callback_data="cancel_payment")
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Always generate the official styled ABA' QR card template
        if qr_payload:
            try:
                qr_card_bytes = create_khqr_card_bytes(qr_payload, merchant_name="CHENDA TOLA")
            except Exception as err:
                print(f"Failed to generate styled ABA QR card image: {err}")
            
        # Delete selection text message and send photo with checkout details
        try: await query.message.delete()
        except Exception: pass
        
        checkout_msg = None
        try:
            if qr_card_bytes:
                import io
                checkout_msg = await context.bot.send_photo(
                    chat_id=user_id,
                    photo=io.BytesIO(qr_card_bytes),
                    caption=checkout_text,
                    reply_markup=reply_markup,
                    parse_mode="Markdown"
                )
            else:
                fallback_url = f"https://api.qrserver.com/v1/create-qr-code/?size=400x400&data={urllib.parse.quote(qr_payload)}"
                checkout_msg = await context.bot.send_photo(
                    chat_id=user_id,
                    photo=fallback_url,
                    caption=checkout_text,
                    reply_markup=reply_markup,
                    parse_mode="Markdown"
                )
        except Exception as send_err:
            print(f"Failed to send checkout photo message: {send_err}")
            try:
                checkout_msg = await context.bot.send_message(
                    chat_id=user_id,
                    text=checkout_text,
                    reply_markup=reply_markup,
                    parse_mode="Markdown"
                )
            except Exception as e2:
                print(f"Failed to send fallback checkout message: {e2}")
            try:
                await query.edit_message_text(
                    f"⚠️ មិនអាចផ្ញើរូបភាព QR បានទេ៖ {send_err}\nសូមព្យាយាមចុចម្តងទៀត។",
                    parse_mode="Markdown"
                )
            except Exception:
                pass
            return
        
        # Save checkout metadata in active payments & start background auto-verification
        if checkout_msg:
            # Store in database pending_payments
            if txn_id:
                add_pending_payment(txn_id, user_id, checkout_msg.message_id, days)
                
            # Also store raw KHQR MD5 if different
            if qr_payload:
                try:
                    raw_khqr_md5 = hashlib.md5(qr_payload.encode('utf-8')).hexdigest()
                    if raw_khqr_md5 != txn_id:
                        add_pending_payment(raw_khqr_md5, user_id, checkout_msg.message_id, days)
                except Exception as md5_err:
                    print(f"Error computing raw KHQR md5: {md5_err}")
                
            # Start background auto-polling
            start_payment_polling(user_id, txn_id, checkout_msg.message_id, context.bot, days=days)
            return

    elif data.startswith("verify_payment:"):
        parts = data.split(":")
        txn_id = parts[1]
        days = int(parts[2])
        price = float(parts[3])
        
        # 1. Answer callback immediately with short toast so button is responsive
        try:
            await query.answer("⏳ កំពុងផ្ទៀងផ្ទាត់ការបង់ប្រាក់... សូមរង់ចាំមួយភ្លែតបាទ!", show_alert=False)
        except Exception:
            pass

        # 2. Check payment directly (Attempt 1)
        status = await check_payment_and_update(user_id, txn_id, query.message.message_id, context.bot, days=days)
        
        # 3. If still pending, wait 1.5s and check again (Attempt 2 - catches just-cleared bank transfers)
        if status != "SUCCESS":
            await asyncio.sleep(1.5)
            status = await check_payment_and_update(user_id, txn_id, query.message.message_id, context.bot, days=days)

        # 4. If still pending, check if any other recent pending payment for this user exists
        if status != "SUCCESS":
            try:
                other_rows = db_fetchall(
                    "SELECT md5, days FROM pending_payments WHERE telegram_id = ? AND md5 != ? ORDER BY created_at DESC LIMIT 4",
                    (user_id, txn_id)
                )
                for row in other_rows:
                    other_md5 = row.get("md5") if isinstance(row, dict) else row[0]
                    other_days = row.get("days") if isinstance(row, dict) else (row[1] if len(row) > 1 else days)
                    alt_status = await check_payment_and_update(user_id, other_md5, query.message.message_id, context.bot, days=other_days or days)
                    if alt_status == "SUCCESS":
                        status = "SUCCESS"
                        break
            except Exception as e:
                print(f"Error checking alternate MD5s: {e}")

        if status == "SUCCESS":
            print(f"User {user_id} verified successfully via button click.")
        else:
            try:
                await query.message.reply_text(
                    "⏳ **មិនទាន់ទទួលបានប្រាក់ទូទាត់នៅឡើយទេបាទ!**\n\n"
                    "សូមពិនិត្យមើលក្នុងកម្មវិធីធនាគារ (ABA Mobile / Bakong) ថាតើលោកអ្នកបានផ្ទេរប្រាក់ជោគជ័យរួចរាល់ហើយឬនៅ។\n"
                    "ប្រសិនបើទើបតែផ្ទេររួច សូមរង់ចាំ ៥-១០ វិនាទី រួចចុចប៊ូតុង **«✅ ផ្ទៀងផ្ទាត់ (Verify)»** ម្តងទៀតបាទ (ឬប្រព័ន្ធនឹងបើកសិទ្ធិដោយស្វ័យប្រវត្តិ)។",
                    parse_mode="Markdown"
                )
            except Exception:
                pass
        return

    elif data == "cancel_payment":
        cancel_active_payment(user_id, delete_db=True)
        try:
            await query.message.delete()
        except Exception as e:
            print(f"Failed to delete QR photo on cancel: {e}")
        keyboard = [[InlineKeyboardButton("💎 ទិញគម្រោង Premium ម្តងទៀត", callback_data="buy_premium")]]
        await context.bot.send_message(
            chat_id=user_id,
            text="❌ **ការទូទាត់ប្រាក់ត្រូវបានបោះបង់!**\n\nលោកអ្នកបានចុចបោះបង់ការបង់ប្រាក់នេះ។ ប្រសិនបើចង់បង់ប្រាក់ម្តងទៀត សូមចុចប៊ូតុងខាងក្រោម ឬប្រើប្រាស់ Command /start ឡើងវិញបាទ។",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return

    elif data == "back_to_start":
        await query.message.delete()
        welcome_text = get_welcome_text(user_id)
        keyboard = [[InlineKeyboardButton("💎 ទិញគម្រោង Premium", callback_data="buy_premium")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode="Markdown")
        return

    elif data == "reset_test_status":
        if user_id != 1043240083:
            await query.answer("❌ មុខងារនេះសម្រាប់តែ Admin ប៉ុណ្ណោះ!", show_alert=True)
            return
        deactivate_user_premium(user_id)
        await query.answer("🔄 បាន Reset គណនីទៅជា Normal វិញរួចរាល់!", show_alert=True)
        await query.message.delete()
        welcome_text = get_welcome_text(user_id, status_override="❌ **Normal User** (មិនទាន់មាន Premium)")
        keyboard = [[InlineKeyboardButton("💎 ទិញគម្រោង Premium", callback_data="buy_premium")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode="Markdown")
        return

    if data.startswith("voice_pref:"):
        pref = data.split(":")[1]  # "auto", "male", or "female"
        
        if pref == "auto":
            user_data[user_id]["default_voice"] = "male"
            voice_label = "🎙️ បញ្ចូលសំឡេងដោយ Auto"
        elif pref == "male":
            user_data[user_id]["default_voice"] = "male"
            voice_label = "👨 សំឡេងប្រុស (Pharith)"
        else: # female
            user_data[user_id]["default_voice"] = "female"
            voice_label = "👩 សំឡេងស្រី (Sreymom)"
            
        # Check if we have the files
        if not user_data[user_id]["video"] or not user_data[user_id]["srt_text"]:
            await query.edit_message_text("❌ មិនអាចដំណើរការបានទេ ដោយសារបាត់ឯកសារវីដេអូ ឬ SRT។ សូមផ្ញើឯកសារម្តងទៀត។")
            return
            
        await query.edit_message_text(f"✅ បានជ្រើសរើស៖ {voice_label}\n⏳ កំពុងដំណើរការបង្កើត File សំឡេងខ្មែរ... សូមរង់ចាំមួយភ្លែត!")
        
        if "messages_to_delete" not in user_data[user_id]:
            user_data[user_id]["messages_to_delete"] = []
        user_data[user_id]["messages_to_delete"].append(query.message.message_id)
        try:
            # Directly process audio without original background music (keep_bgm=False)
            output_file = await process_dubbing_audio(user_id, keep_bgm=False, query=query, context=context, voice_label=voice_label)
            if output_file and os.path.exists(output_file):
                sending_msg = await query.message.reply_text("📤 ដំណើរការរួចរាល់! កំពុងផ្ញើ File សំឡេងខ្មែរត្រឡប់ទៅកាន់អ្នក...")
                user_data[user_id]["messages_to_delete"].append(sending_msg.message_id)
                
                caption_text = "🎵 **File សំឡេងខ្មែរសម្រាយរួចរាល់ជាស្ថាពរ!** @Subtitle_movie_bot"
                from datetime import timezone, timedelta
                cambodia_now = datetime.now(timezone(timedelta(hours=7)))
                time_str = cambodia_now.strftime("%d-%m %H:%M")
                audio_title = f"Khmer Dubbed ({time_str})"
                
                output_file = ensure_telegram_audio_size_limit(output_file)
                with open(output_file, 'rb') as f:
                    await context.bot.send_audio(
                        chat_id=query.message.chat_id,
                        audio=f,
                        title=audio_title,
                        performer="Subtitle Movie Bot",
                        caption=caption_text,
                        write_timeout=300,
                        read_timeout=300,
                        connect_timeout=60
                    )
            else:
                raise Exception("Failed to generate dubbed audio file.")
                
            # Delete user's SRT message from Telegram to clean up chat history
            srt_msg_id = user_data[user_id].get("srt_message_id")
            if srt_msg_id:
                try:
                    await context.bot.delete_message(chat_id=query.message.chat_id, message_id=srt_msg_id)
                except Exception:
                    pass
            # Delete intermediate status messages
            for msg_id in user_data[user_id].get("messages_to_delete", []):
                try:
                    await context.bot.delete_message(chat_id=query.message.chat_id, message_id=msg_id)
                except Exception:
                    pass
            user_data[user_id]["messages_to_delete"] = []
            cleanup_user_files(user_id)
            
        except Exception as e:
            print(f"Dubbing error for user {user_id}: {e}")
            await query.message.reply_text(f"❌ Error: {str(e)}\n\n💡 បងអាចចុចជ្រើសរើសសំឡេងម្ដងទៀត ឬផ្ញើវីដេអូមកម្ដងទៀតបាទ។")

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import threading

app = FastAPI()
global_application = None

@app.get("/")
@app.get("/ping")
@app.get("/health")
def read_root():
    return {"status": "ok", "message": "Bot is running!", "version": "2.8.5-universal-srt-parser"}

@app.get("/version")
def read_version():
    return {"version": "2.8.5-universal-srt-parser", "edge_tts": "7.3.1", "codecraft": "enabled", "max_video_minutes": 20}

# Duplicate debug-db endpoint removed (using the one below which prints all fields including custom key)

@app.get("/debug-files")
def debug_files():
    try:
        import os
        info = {
            "DOWNLOAD_DIR_exists": os.path.exists(DOWNLOAD_DIR),
            "DOWNLOAD_DIR_files": [],
            "temp_files_exists": os.path.exists("temp_files"),
            "temp_files_files": []
        }
        if os.path.exists(DOWNLOAD_DIR):
            for f in os.listdir(DOWNLOAD_DIR):
                path = os.path.join(DOWNLOAD_DIR, f)
                if os.path.isfile(path):
                    info["DOWNLOAD_DIR_files"].append(f"{f}: {os.path.getsize(path)} bytes")
                elif os.path.isdir(path):
                    clips_files = os.listdir(path)
                    info["DOWNLOAD_DIR_files"].append(f"{f} (DIR): {len(clips_files)} files")
        if os.path.exists("temp_files"):
            for f in os.listdir("temp_files"):
                path = os.path.join("temp_files", f)
                if os.path.isfile(path):
                    info["temp_files_files"].append(f"{f}: {os.path.getsize(path)} bytes")
        return info
    except Exception as e:
        return {"error": str(e)}

@app.get("/test-pydub")
async def test_pydub():
    import traceback
    results = {}
    try:
        # 1. Test voice generation & WAV conversion
        text = "មក តោះពួកយើងបើបកា្វមួយមក!"
        voice = "km-KH-PisethNeural"
        test_wav_path = os.path.join(DOWNLOAD_DIR, "test_pydub_gen.wav")
        
        results["step_1_gen_started"] = True
        success = await generate_voice_file(text, voice, test_wav_path)
        results["step_1_gen_success"] = success
        
        if success and os.path.exists(test_wav_path):
            results["step_1_file_size"] = os.path.getsize(test_wav_path)
            
            # 2. Test loading WAV file using Pydub
            results["step_2_load_started"] = True
            try:
                clip = AudioSegment.from_file(test_wav_path)
                results["step_2_load_success"] = True
                results["step_2_duration_ms"] = len(clip)
                results["step_2_channels"] = clip.channels
                results["step_2_max_amplitude"] = clip.max
            except Exception as load_err:
                results["step_2_load_success"] = False
                results["step_2_load_error"] = str(load_err)
                results["step_2_load_traceback"] = traceback.format_exc()
                
            # Cleanup
            if os.path.exists(test_wav_path):
                os.remove(test_wav_path)
        else:
            results["step_1_error"] = "File not generated or empty"
            
    except Exception as e:
        results["global_error"] = str(e)
        results["global_traceback"] = traceback.format_exc()
        
    return results

@app.get("/test-ffmpeg-mp3")
async def test_ffmpeg_mp3():
    import traceback
    results = {}
    try:
        # 1. Generate test WAV
        text = "មក តោះពួកយើងបើបកា្វមួយមក!"
        voice = "km-KH-PisethNeural"
        test_wav = os.path.join(DOWNLOAD_DIR, "test_ffmpeg.wav")
        test_mp3 = os.path.join(DOWNLOAD_DIR, "test_ffmpeg.mp3")
        
        success = await generate_voice_file(text, voice, test_wav)
        results["wav_gen_success"] = success
        
        if success and os.path.exists(test_wav):
            results["wav_size"] = os.path.getsize(test_wav)
            
            # 2. Compress to MP3 using our FFmpeg command
            cmd = [
                "ffmpeg", "-y",
                "-i", test_wav,
                "-codec:a", "libmp3lame",
                "-qscale:a", "4",
                test_mp3
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            results["mp3_exists"] = os.path.exists(test_mp3)
            if os.path.exists(test_mp3):
                results["mp3_size"] = os.path.getsize(test_mp3)
                
                # Load MP3 with Pydub and inspect levels
                try:
                    clip = AudioSegment.from_file(test_mp3)
                    results["mp3_load_success"] = True
                    results["mp3_duration"] = len(clip)
                    results["mp3_max_amplitude"] = clip.max
                except Exception as e:
                    results["mp3_load_success"] = False
                    results["mp3_load_error"] = str(e)
            
            # Cleanup
            if os.path.exists(test_wav): os.remove(test_wav)
            if os.path.exists(test_mp3): os.remove(test_mp3)
        else:
            results["error"] = "WAV file was not generated"
            
    except Exception as e:
        results["global_error"] = str(e)
        results["global_traceback"] = traceback.format_exc()
        
    return results

@app.get("/debug-logs")
def debug_logs():
    try:
        import os
        if os.path.exists("bot_output.log"):
            with open("bot_output.log", "r", encoding="utf-8", errors="replace") as f:
                f.seek(0, 2)
                size = f.tell()
                # Read last 10KB of logs
                f.seek(max(0, size - 10000))
                return {"logs": f.read()}
        return {"logs": "Log file not found."}
    except Exception as e:
        return {"error": str(e)}

@app.get("/debug-db")
def debug_db():
    try:
        rows = db_fetchall("SELECT * FROM users")
        user_list = []
        for r in rows:
            d = dict(r)
            k = d.get("custom_api_key")
            if k:
                d["custom_api_key"] = f"{k[:6]}...{k[-6:]}" if len(k) > 12 else "INVALID_OR_SHORT"
            user_list.append(d)
        return {"users": user_list, "is_cloud_db": is_cloud_db_connected()}
    except Exception as e:
        return {"error": str(e)}

@app.get("/inspect-user")
def inspect_user_endpoint(user_id: int):
    try:
        user_row = db_fetchone("SELECT * FROM users WHERE telegram_id = ?", (user_id,))
        pending_rows = db_fetchall("SELECT * FROM pending_payments WHERE telegram_id = ?", (user_id,))
        return {
            "user": user_row,
            "pending_payments": pending_rows,
            "is_cloud_db": is_cloud_db_connected()
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/activate-user")
def activate_user_endpoint(user_id: int, days: int = 30):
    try:
        activate_user_premium(user_id, days)
        user = get_user(user_id)
        prem_until = user.get("premium_until", 0) if user else 0
        return {"success": True, "user_id": user_id, "days": days, "premium_until": prem_until, "is_cloud_db": is_cloud_db_connected()}
    except Exception as e:
        return {"error": str(e)}

@app.get("/sync-exact-premium")
def sync_exact_premium_endpoint():
    try:
        now = int(time.time())
        exact_premium_users = [
            (1888512232, 8, 4),
            (1950621786, 8, 18),
            (1613154412, 12, 1),
            (654068533, 14, 17),
            (693337492, 22, 14),
            (1606029720, 25, 2),
            (6484214303, 26, 1),
            (7552264514, 27, 4),
            (7566794522, 27, 15),
            (7806076196, 15, 0),
            (1076261221, 52, 22),
            (712626518, 57, 1),
            (6056339884, 74, 1),
            (1043240083, 362, 1)
        ]
        # Protect all users: only initialize baseline users if expired, NEVER demote existing users!
        for uid, d, h in exact_premium_users:
            add_user(uid)
            user = get_user(uid)
            prem_until = (user.get("premium_until") or 0) if user else 0
            if prem_until <= now:
                ts = now + d * 86400 + h * 3600
                db_execute("UPDATE users SET is_premium = 1, premium_until = ? WHERE telegram_id = ?", (ts, uid))
            
        save_premium_backup()
        return {"status": "success", "message": "Baseline premium users verified. Active users preserved."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# Raw key debug endpoint removed after validation

@app.get("/show-traceback")
def show_traceback():
    try:
        import os
        if os.path.exists("bot_output.log"):
            with open("bot_output.log", "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
                # Find lines containing "Error sending downloaded video"
                err_idx = -1
                for idx, line in enumerate(lines):
                    if "Error sending downloaded video" in line:
                        err_idx = idx
                if err_idx != -1:
                    # Return the surrounding lines
                    return {"traceback": "".join(lines[max(0, err_idx - 10):min(len(lines), err_idx + 25)])}
                return {"logs": "".join(lines[-30:])}
        return {"error": "Log file not found."}
    except Exception as e:
        return {"error": str(e)}

@app.get("/user-history")
def user_history_endpoint(user_id: int):
    try:
        import os
        matched_lines = []
        user_str = str(user_id)
        if os.path.exists("bot_output.log"):
            with open("bot_output.log", "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if user_str in line:
                        matched_lines.append(line.strip())
        return {
            "user_id": user_id,
            "total_matches": len(matched_lines),
            "logs": matched_lines[-50:]
        }
    except Exception as e:
        return {"error": str(e)}

@app.post("/webhook/payment")
@app.post("/api/payway-webhook")
async def payment_webhook(request: Request):
    import re
    try:
        data = await request.json()
        print("Received payment webhook data:", data)
        
        status_raw = data.get("status", "")
        status_str = ""
        if isinstance(status_raw, dict):
            status_str = str(status_raw.get("message") or status_raw.get("code") or "").lower()
        elif isinstance(status_raw, str):
            status_str = status_raw.lower()
        elif isinstance(status_raw, int):
            status_str = "success" if status_raw == 200 else str(status_raw)
            
        data_obj = data.get("data") if isinstance(data.get("data"), dict) else {}
        action = str(data_obj.get("action", "")).lower().strip()
        receipt = str(data_obj.get("download_receipt", "")).strip()

        explicitly_unpaid = (
            action in ["request_qr", "pending", "create", "unpaid", "waiting", "expired", "timeout", "timed_out", "failed", "cancelled", "declined", "error"]
            or status_str in ["pending", "unpaid", "failed", "cancelled", "expired"]
        )

        is_paid = (not explicitly_unpaid) and (
            is_jla_transaction_approved(data)
            or action in ["approved", "paid", "completed", "payment"]
            or (status_str in ["approved", "paid", "completed"] if isinstance(status_raw, str) else False)
            or (status_str == "success" and isinstance(status_raw, str) and not data_obj)
            or (data.get("approved") is True)
            or bool(receipt.startswith("http://") or receipt.startswith("https://"))
        )
        
        if is_paid:
            txn_ref = (
                data.get("tran_id")
                or data.get("md5")
                or data.get("payway_tran_id")
                or data.get("real_tran_id")
                or data_obj.get("tran_id")
                or (status_raw.get("tran_id") if isinstance(status_raw, dict) else None)
            )
            amount = data.get("amount") or data_obj.get("amount")
            
            user_id = None
            days = None
            message_id = None
            
            # 1. Try to find the user via txn_ref in pending_payments
            if txn_ref:
                pending = get_pending_payment(str(txn_ref))
                if pending:
                    user_id = pending.get("telegram_id")
                    days = pending.get("days")
                    message_id = pending.get("message_id")
                    delete_pending_payment(str(txn_ref))
            
            # 2. Fallback to extracting from direct keys or remarks
            if not user_id:
                # 1. Check direct keys first
                for key in ["user_id", "userId", "telegram_id", "client_id"]:
                    if data.get(key):
                        try:
                            user_id = int(data.get(key))
                            break
                        except ValueError:
                            pass
                
                # 2. Extract from remark/description/comment if direct keys not found
                if not user_id:
                    for key in ["remark", "description", "comment", "msg", "memo"]:
                        val = data.get(key)
                        if val:
                            val_str = str(val).strip()
                            # If the entire field is a numeric sequence of standard Telegram ID length (8-11 digits)
                            if val_str.isdigit() and 8 <= len(val_str) <= 12:
                                user_id = int(val_str)
                                break
                            # Otherwise, try to search for an 8-11 digit numeric boundary inside the text
                            match = re.search(r'\b\d{8,12}\b', val_str)
                            if match:
                                user_id = int(match.group(0))
                                break
            
            if user_id:
                # If message_id wasn't found via txn_ref, try latest pending payment for this user
                if not message_id:
                    try:
                        latest_row = get_latest_pending_payment(user_id)
                        if latest_row:
                            message_id = latest_row.get("message_id") if isinstance(latest_row, dict) else latest_row[1]
                            if not days:
                                days = latest_row.get("days") if isinstance(latest_row, dict) else latest_row[2]
                    except Exception:
                        pass

                # Clean amount (extract float, ignore currency symbols like USD)
                amount_val = 0.0
                if amount:
                    try:
                        clean_amount = re.sub(r'[^\d.]', '', str(amount))
                        amount_val = float(clean_amount)
                    except ValueError:
                        pass
                
                # If days wasn't retrieved from pending payments, calculate based on amount
                if not days:
                    if amount_val >= 9.99:
                        days = 90
                    elif amount_val >= 5.0:
                        days = 30
                    elif amount_val >= 3.99:
                        days = 15
                    else:
                        days = max(1, int(amount_val * 4))
                
                # Activate/Extend user premium in database safely (idempotent)
                txn_key = str(txn_ref) if txn_ref else f"wb_{user_id}_{int(time.time())}"
                is_fresh = mark_payment_processed(txn_key, user_id, days)
                if is_fresh:
                    activate_user_premium(user_id, days)
                
                # Clean up pending payments associated with this message
                if message_id:
                    try:
                        db_execute("DELETE FROM pending_payments WHERE telegram_id = ? AND message_id = ?", (user_id, message_id))
                    except Exception:
                        pass
                active_payments.pop(user_id, None)

                # Delete QR code message and send interactive Start Menu with instructions & bot buttons
                if global_application:
                    await notify_payment_success(global_application.bot, user_id, days, message_id, txn_id=txn_key)
                
                return JSONResponse(status_code=200, content={"success": True, "message": "Premium subscription activated"})
        
        return JSONResponse(status_code=200, content={"success": False, "message": "Ignored or status not success"})
    except Exception as e:
        print("Webhook error:", e)
        return JSONResponse(status_code=500, content={"success": False, "message": str(e)})

def run_health_check_server():
    port = int(os.environ.get("PORT", 8080))
    print(f"Starting webhook and health check server on port {port}...")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")

def keep_alive_worker():
    """Pings the public Render service every 4 minutes to prevent instance idle sleep."""
    import time
    import urllib.request
    
    # Wait 30 seconds after startup before first ping
    time.sleep(30)
    service_url = os.environ.get("RENDER_EXTERNAL_URL") or "https://subtitle-movie-bot-pnok.onrender.com"
    ping_url = f"{service_url.rstrip('/')}/ping"
    
    while True:
        try:
            req = urllib.request.Request(ping_url, headers={"User-Agent": "RenderKeepAlive/1.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                print(f"Keep-alive ping to {ping_url} successful (status: {resp.status}).")
        except Exception as e:
            print(f"Keep-alive ping warning: {e}")
        time.sleep(240) # Ping every 4 minutes (Render sleeps after 15 minutes)

async def post_init(application: Application) -> None:
    description_text = (
        "🤖 ស្វាគមន៍មកកាន់ប្រព័ន្ធសម្រាយសំឡេងភាពយន្តដោយស្វ័យប្រវត្តិ (Khmer Dubbing Bot)!\n\n"
        "ប្រព័ន្ធនេះត្រូវបានបង្កើតឡើងសម្រាប់បម្លែង និងបញ្ចូលសំឡេងនិយាយជាភាសាខ្មែរ ទៅលើវីដេអូរឿងភាគខ្លី ឬវីដេអូផ្សេងៗបានយ៉ាងរហ័ស 🚀🎉\n\n"
        "👉 ម្ចាស់នឹងអ្នកបង្កើត៖ លោក ចិន្តា តុលា"
    )
    short_description_text = "បម្លែង និងបញ្ចូលសំឡេងនិយាយជាភាសាខ្មែរទៅលើវីដេអូដោយស្វ័យប្រវត្តិ 🚀"
    try:
        await application.bot.set_my_description(description=description_text)
        await application.bot.set_my_short_description(short_description=short_description_text)
        print("Bot description and short description updated successfully.")
        
        # Register Bot Commands Menu
        from telegram import BotCommand, BotCommandScopeChat
        
        # Register default commands for all users
        default_commands = [
            BotCommand("quota", "📊 ពិនិត្យគណនី"),
            BotCommand("setkey", "🔑 កំណត់ API Key ផ្ទាល់ខ្លួន"),
            BotCommand("delkey", "🗑️ លុប API Key ផ្ទាល់ខ្លួន")
        ]
        try:
            await application.bot.set_my_commands(default_commands)
        except Exception as set_default_err:
            print(f"Failed to set default commands: {set_default_err}")
        
        # Admin-only commands menu (shows /stats and /giveprem in addition to normal commands)
        admin_commands = [
            BotCommand("start", "🤖 ចាប់ផ្តើមប្រើប្រាស់ Bot"),
            BotCommand("quota", "📊 ពិនិត្យគណនី"),
            BotCommand("setkey", "🔑 កំណត់ API Key ផ្ទាល់ខ្លួន"),
            BotCommand("delkey", "🗑️ លុប API Key ផ្ទាល់ខ្លួន"),
            BotCommand("stats", "📈 ពិនិត្យស្ថិតិប្រព័ន្ធ (Admin Only)"),
            BotCommand("giveprem", "👑 បើក Premium ជូន User (Admin Only)")
        ]
        await application.bot.set_my_commands(admin_commands, scope=BotCommandScopeChat(chat_id=1043240083))
        print("Bot commands registered successfully for default and admin scope.")
    except Exception as e:
        print(f"Failed to set bot descriptions or commands: {e}")

async def set_key_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Saves user's custom Gemini API key to DB."""
    user_id = update.effective_user.id
    add_user(user_id)
    
    full_text = update.message.text or ""
    key_match = re.search(r'(AIza[0-9A-Za-z\-_]{20,50}|AQ\.[0-9A-Za-z\-_]{20,80}|cc_[0-9A-Za-z\-_]{20,80}|nisay-[0-9A-Za-z\-_]{20,80})', full_text)
    if key_match:
        api_key = key_match.group(1).strip()
    elif context.args and len(context.args) > 0:
        api_key = " ".join(context.args).strip().strip("<>\"':= ").strip()
    else:
        api_key = ""
        
    if not api_key:
        await update.message.reply_text(
            "⚠️ **សូមប្រើប្រាស់ទម្រង់៖** `/setkey <API_KEY_របស់បង>`\n\n"
            "ឧទាហរណ៍៖ `/setkey AIzaSyD...`\n"
            "*(ឬគ្រាន់តែ Copy API Key នោះផ្ញើចូលក្នុង Chat នេះផ្ទាល់)*",
            parse_mode="Markdown"
        )
        return
        
    update_user_custom_api_key(user_id, api_key)
    
    await update.message.reply_text(
        "✅ **រក្សាទុក API Key ផ្ទាល់ខ្លួនជោគជ័យ!**\n\n"
        "ឥឡូវនេះ រាល់ពេលដែលបងបង្កើត File SRT ឬបកប្រែវីដេអូ ប្រព័ន្ធ AI នឹងដំណើរការដោយប្រើប្រាស់ API Key ផ្ទាល់ខ្លួនរបស់បងដោយស្វ័យប្រវត្តិតែម្តងបាទ។",
        parse_mode="Markdown"
    )

async def del_key_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Deletes user's custom Gemini API key from DB."""
    user_id = update.effective_user.id
    add_user(user_id)
    
    update_user_custom_api_key(user_id, "")
    await update.message.reply_text(
        "🗑️ **បានលុប API Key ផ្ទាល់ខ្លួនរបស់បងរួចរាល់!**",
        parse_mode="Markdown"
    )

async def quota_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Shows user's current daily usage stats."""
    user_id = update.effective_user.id
    add_user(user_id)
    
    user = get_user(user_id)
    if not user:
        await update.message.reply_text("❌ រកមិនឃើញទិន្នន័យរបស់អ្នកឡើយ។")
        return
        
    from datetime import timezone, timedelta
    current_date = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")
    
    usage_count = user.get("usage_count", 0) or 0
    if user.get("last_use_date") != current_date:
        usage_count = 0
        update_user_quota(user_id, 0, current_date)
        
    has_custom = "មានហើយ (បានកំណត់រួច)" if user.get("custom_api_key") else "មិនទាន់មាន (អត់)"
    premium_text = get_premium_status_text(user_id)
    
    await update.message.reply_text(
        f"📊 **ព័ត៌មានគណនី និងកូតារបស់បង ៖**\n\n"
        f"⭐ ស្ថានភាពគណនី ៖ {premium_text}\n"
        f"📅 ថ្ងៃនេះ ៖ `{current_date}`\n"
        f"🔑 API Key ផ្ទាល់ខ្លួន ៖ `{has_custom}`\n\n"
        f"💡 *បញ្ជាក់* ៖ រាល់ការបកប្រែ និងបង្កើត File SRT គឺដំណើរការដោយប្រើប្រាស់ API Key ផ្ទាល់ខ្លួនរបស់បង (កំណត់តាមរយៈ `/setkey <API_KEY>` ឬគ្រាន់តែ Copy API Key បិទភ្ជាប់ក្នុង Chat នេះផ្ទាល់) បាទ។",
        parse_mode="Markdown"
    )

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin-only command to show database stats."""
    user_id = update.effective_user.id
    if user_id != 1043240083:
        return

    from datetime import datetime, timezone, timedelta
    current_date = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")

    try:
        total_row = db_fetchone("SELECT COUNT(*) as cnt FROM users")
        total_users = total_row["cnt"] if total_row else 0
        
        now = int(time.time())
        prem_row = db_fetchone("SELECT COUNT(*) as cnt FROM users WHERE is_premium = 1 AND (premium_until > ? OR premium_until = 0 OR premium_until IS NULL)", (now,))
        premium_users = prem_row["cnt"] if prem_row else 0
        
        active_row = db_fetchone("SELECT COUNT(*) as cnt FROM users WHERE last_use_date = ?", (current_date,))
        active_today = active_row["cnt"] if active_row else 0
        
        keyboard = [[InlineKeyboardButton("📋 មើលបញ្ជីអ្នកប្រើប្រាស់ Premium", callback_data="view_premium_list")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        cloud_indicator = " (🌐 Cloud Database)" if DATABASE_URL else " (💾 Local SQLite)"
        await update.message.reply_text(
            f"📊 **របាយការណ៍ស្ថិតិប្រើប្រាស់ Bot{cloud_indicator} ៖**\n\n"
            f"👥 គណនីចុះឈ្មោះសរុប ៖ `{total_users} នាក់`\n"
            f"👑 គណនី Premium ៖ `{premium_users} នាក់`\n"
            f"⚡ សកម្មក្នុងថ្ងៃនេះ ៖ `{active_today} នាក់`\n"
            f"📅 ថ្ងៃនេះ ៖ `{current_date}`",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        await update.message.reply_text(f"⚠️ កំហុសក្នុងការទាញស្ថិតិ ៖ {e}")

async def give_premium_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin-only command to manually grant or modify premium days for a user. Usage: /giveprem <user_id> <days> or reply with /giveprem <days>"""
    user_id = update.effective_user.id
    if user_id != 1043240083:
        return

    raw_text = update.message.text or ""
    
    # 1. Convert Khmer numerals to standard arabic digits
    khmer_map = str.maketrans('០១២៣៤៥៦៧៨៩', '0123456789')
    clean_text = raw_text.translate(khmer_map)
    # Remove zero-width spaces, special unicode spaces, brackets, colons, commas
    clean_text = re.sub(r'[\u200b-\u200f\ufeff\xa0\u202f<>[\](),;:/\-_]', ' ', clean_text)
    
    # Remove command name
    body = re.sub(r'^\s*giveprem(@\w+)?\s*', '', clean_text.strip(), flags=re.IGNORECASE).strip()
    
    # Find all number tokens
    nums = re.findall(r'\d+', body)
    
    target_id = None
    days = None
    
    # Check if this is a reply to another user's message
    reply_user = update.message.reply_to_message.from_user if update.message.reply_to_message else None
    
    if len(nums) >= 2:
        target_id = int(nums[0])
        days = int(nums[1])
    elif len(nums) == 1 and reply_user:
        target_id = reply_user.id
        days = int(nums[0])
    elif len(nums) == 1 and context.args and len(context.args) >= 2:
        # Fallback check on context.args
        try:
            target_id = int(re.sub(r'\D', '', context.args[0]))
            days = int(re.sub(r'\D', '', context.args[1]))
        except Exception:
            pass

    if not target_id or days is None:
        await update.message.reply_text(
            "💡 **របៀបប្រើប្រាស់បញ្ជា Admin ៖**\n\n"
            "👉 `/giveprem <User_ID> <ចំនួនថ្ងៃ>`\n"
            "👉 ឬ Reply លើសាររបស់ User រួចវាយ `/giveprem <ចំនួនថ្ងៃ>`\n\n"
            "**ឧទាហរណ៍៖**\n"
            "• `/giveprem 6056606808 14` (ដាក់ 14 ថ្ងៃ)\n"
            "• `/giveprem 6056606808 15` (ដាក់ 15 ថ្ងៃ)\n"
            "• `/giveprem 6056606808 30` (ដាក់ 30 ថ្ងៃ)\n"
            "• `/giveprem 6056606808 90` (ដាក់ 90 ថ្ងៃ)\n"
            "• `/giveprem 6056606808 0` (លុប/ផ្អាក Premium វិញ)",
            parse_mode="Markdown"
        )
        return

    try:
        add_user(target_id)
        import time
        from datetime import datetime, timezone, timedelta
        
        now = int(time.time())
        user = get_user(target_id)
        existing_until = (user.get("premium_until") or 0) if user else 0
        
        if days == 0:
            # Remove premium
            deactivate_user_premium(target_id)
            await update.message.reply_text(f"🛑 បានផ្អាក/លុបសិទ្ធិ Premium របស់គណនី ID `{target_id}` រួចរាល់ហើយបាទ។")
            return
            
        # Activate/extend premium atomically in USERS_CACHE, PostgreSQL, SQLite, and JSON backup
        activate_user_premium(target_id, days)
        updated_user = get_user(target_id)
        new_until = (updated_user.get("premium_until") or (now + days * 86400)) if updated_user else (now + days * 86400)
        
        # Calculate human readable expiry date in Cambodia timezone (UTC+7)
        expiry_dt = datetime.fromtimestamp(new_until, tz=timezone(timedelta(hours=7)))
        expiry_str = expiry_dt.strftime("%Y-%m-%d %H:%M")
        
        await update.message.reply_text(
            f"✅ **កំណត់ចំនួនថ្ងៃ Premium ជោគជ័យ!**\n\n"
            f"👤 **User ID ៖** `{target_id}`\n"
            f"📅 **ចំនួនថ្ងៃបន្ថែម ៖** `{days}` ថ្ងៃ\n"
            f"⏳ **សុពលភាពរហូតដល់ ៖** `{expiry_str}`",
            parse_mode="Markdown"
        )
        
        # Notify the user
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text=(
                    f"🎉 **គណនីរបស់បងត្រូវបានបើកគម្រោង Premium ដោយជោគជ័យ!**\n\n"
                    f"📅 **រយៈពេល ៖** `{days}` ថ្ងៃ\n"
                    f"⏳ **សុពលភាពរហូតដល់ ៖** `{expiry_str}`\n\n"
                    f"👉 បងអាចផ្ញើ link វីដេអូ ឬឯកសារវីដេអូដើម្បីដំណើរការបកប្រែបានភ្លាមៗបាទ!"
                ),
                parse_mode="Markdown"
            )
        except Exception as notify_err:
            print(f"Failed to notify manual premium upgrade to user {target_id}: {notify_err}")
    except Exception as e:
        await update.message.reply_text(f"❌ មានកំហុសក្នុងការកែសម្រួលទិន្នន័យ ៖ {e}")

def main():
    global global_application
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        print("Error: Please specify a valid TELEGRAM_BOT_TOKEN in your .env file.")
        return
        
    # Initialize SQLite Database
    init_db()
    print("Database initialized successfully.")
    
    # Verified Premium Retention and Expiration Handling
    try:
        import time
        now = int(time.time())
        
        # 1. Natural expiration only: De-activate users whose subscription time has naturally lapsed
        # NEVER wipe or reset active paying users!
        db_execute("UPDATE users SET is_premium = 0 WHERE is_premium = 1 AND premium_until > 0 AND premium_until <= ?", (now,))
        
        # 2. Baseline registered premium users: Seed only if user is not currently active
        exact_premium_users = [
            (1888512232, 8, 4),
            (1950621786, 8, 18),
            (1613154412, 12, 1),
            (654068533, 14, 17),
            (693337492, 22, 14),
            (1606029720, 25, 2),
            (6484214303, 26, 1),
            (7552264514, 27, 4),
            (7566794522, 27, 15),
            (7806076196, 15, 0),
            (1076261221, 52, 22),
            (712626518, 57, 1),
            (6056339884, 74, 1),
            (1043240083, 362, 1)
        ]
        
        for uid, d, h in exact_premium_users:
            add_user(uid)
            user = get_user(uid)
            prem_until = (user.get("premium_until") or 0) if user else 0
            # Only seed baseline expiry if user does not already have an active subscription
            if prem_until <= now:
                baseline_ts = now + d * 86400 + h * 3600
                if uid in USERS_CACHE:
                    USERS_CACHE[uid]["is_premium"] = 1
                    USERS_CACHE[uid]["premium_until"] = baseline_ts
                    _sync_user_to_sqlite(USERS_CACHE[uid])
                db_execute("UPDATE users SET is_premium = 1, premium_until = ? WHERE telegram_id = ?", (baseline_ts, uid))
                
        # 3. Synchronize backup snapshot to preserve all active and newly paying users permanently
        save_premium_backup()
        print("Startup verification of active Premium users completed. All active and paying users are fully preserved!")
            
    except Exception as e:
        print("Startup premium check warning:", e)
    
    # Clean up stale temp files on startup to free disk space
    if os.path.exists(DOWNLOAD_DIR):
        for f in os.listdir(DOWNLOAD_DIR):
            try:
                fp = os.path.join(DOWNLOAD_DIR, f)
                if os.path.isfile(fp):
                    os.remove(fp)
            except Exception:
                pass
        print("Startup cleanup of temp_files complete.")

    # Initialize Application with custom request timeouts to prevent large file upload timeouts
    from telegram.request import HTTPXRequest
    request_client = HTTPXRequest(connect_timeout=60, read_timeout=300, write_timeout=300)
    
    print("Starting Telegram Movie Subtitle Dubbing Bot [v1.3-gemini3.5]...")
    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .request(request_client)
        .post_init(post_init)
        .concurrent_updates(8)
        .build()
    )
    global_application = application
    
    # Global error handler to prevent uncaught network or telegram exceptions from killing polling
    async def global_error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        print(f"Telegram polling update error: {context.error}")

    application.add_error_handler(global_error_handler)
    
    # Start health check server and keep-alive worker for Render Web Service compatibility
    threading.Thread(target=run_health_check_server, daemon=True).start()
    threading.Thread(target=keep_alive_worker, daemon=True).start()
    
    # Handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("setkey", set_key_command))
    application.add_handler(CommandHandler("delkey", del_key_command))
    application.add_handler(CommandHandler("quota", quota_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("giveprem", give_premium_command))
    application.add_handler(CallbackQueryHandler(voice_selection_callback))
    application.add_handler(MessageHandler(filters.ALL, handle_message))
    
    application.run_polling(drop_pending_updates=False, close_loop=False)

if __name__ == '__main__':
    # Trigger rebuild on Render to load env vars
    main()
