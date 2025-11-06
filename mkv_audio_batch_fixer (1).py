#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import subprocess
import json
import os
import shutil
import sys
from tqdm import tqdm

# ---------- CONFIGURATION ----------
# If ffmpeg is not in PATH, put the full path here:
FFMPEG_PATH = r"C:\ffmpeg\ffmpeg-2025-10-30-git-00c23bafb0-essentials_build\bin\ffmpeg.exe"
FFPROBE_PATH = r"C:\ffmpeg\ffmpeg-2025-10-30-git-00c23bafb0-essentials_build\bin\ffprobe.exe"
# -----------------------------------

# If these are in PATH, autodetect them
FFMPEG_PATH = shutil.which("ffmpeg") or FFMPEG_PATH
FFPROBE_PATH = shutil.which("ffprobe") or FFPROBE_PATH

# Exit early if not found
if not os.path.exists(FFMPEG_PATH):
    sys.exit("❌ ffmpeg not found. Please verify the path in FFMPEG_PATH.")
if not os.path.exists(FFPROBE_PATH):
    sys.exit("❌ ffprobe not found. Please verify the path in FFPROBE_PATH.")


def get_audio_info(file_path):
    """Extract codec info using ffprobe."""
    cmd = [
        FFPROBE_PATH, "-v", "error",
        "-show_entries", "stream=index,codec_name,codec_long_name,codec_type",
        "-of", "json", file_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout or "{}")
    for s in data.get("streams", []):
        if s.get("codec_type") == "audio":
            return s.get("codec_name"), s.get("codec_long_name")
    return None, None


def convert_audio(file_path):
    """Convert unsupported audio codecs to AAC."""
    codec, long_name = get_audio_info(file_path)
    if not codec:
        print(f"\n❌ No audio track found in {os.path.basename(file_path)}.")
        return

    print(f"\n🎧 {os.path.basename(file_path)} — Audio codec: {codec} ({long_name})")
    unsupported = ["opus", "flac", "vorbis", "dts", "eac3"]

    if codec.lower() not in unsupported:
        print("✅ Supported codec. Skipping conversion.")
        return

    base, ext = os.path.splitext(file_path)
    output_path = base + "_AAC.mkv"
    print(f"⚙️ Converting {codec.upper()} → AAC...")

    cmd = [
        FFMPEG_PATH, "-i", file_path,
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-y", output_path
    ]

    # Run conversion with progress output
    process = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, universal_newlines=True
    )

    with tqdm(total=100, desc="Processing", bar_format="{l_bar}{bar} | {elapsed}") as pbar:
        for line in process.stdout:
            if "frame=" in line or "time=" in line:
                pbar.update(1)
        process.wait()

    print(f"\n✅ Conversion complete → {output_path}")


def batch_convert(folder):
    """Scan a folder for MKV files and fix unsupported audio codecs."""
    mkv_files = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(".mkv")]
    if not mkv_files:
        print("❌ No MKV files found in this folder.")
        return

    print(f"\n🎬 Found {len(mkv_files)} MKV files in {folder}")
    for file_path in mkv_files:
        try:
            convert_audio(file_path)
        except Exception as e:
            print(f"⚠️ Error processing {file_path}: {e}")


if __name__ == "__main__":
    folder_path = input("📂 Enter folder path containing MKV files: ").strip('"')
    if not os.path.isdir(folder_path):
        sys.exit("❌ Folder not found. Check the path and try again.")
    batch_convert(folder_path)

