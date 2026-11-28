"""
Script to generate tiny synthetic reference video and test assets for end-to-end verification.
"""

import os
import numpy as np
from PIL import Image, ImageDraw
import subprocess
from scipy.io import wavfile

os.makedirs("sample_assets", exist_ok=True)
ref_video = "sample_assets/sample_reference.mp4"
new_song = "sample_assets/sample_song.wav"
photo = "sample_assets/sample_cover.jpg"

# 1. Create a 3-second reference video with 2 scenes and audio
w, h, fps, dur = 540, 960, 30, 3.0
total_frames = int(dur * fps)

# Generate audio for reference
sr = 22050
t_audio = np.linspace(0, dur, int(sr * dur), endpoint=False)
audio_data = np.zeros_like(t_audio)
for beat_t in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]:
    idx = int(beat_t * sr)
    pulse_t = np.linspace(0, 0.08, int(0.08 * sr))
    audio_data[idx:idx + len(pulse_t)] = np.sin(2 * np.pi * 120 * pulse_t)

ref_wav = "sample_assets/ref_audio.wav"
wavfile.write(ref_wav, sr, (audio_data * 30000).astype(np.int16))

# Pipe frames to ffmpeg
cmd = [
    "ffmpeg", "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo",
    "-s", f"{w}x{h}", "-pix_fmt", "bgr24", "-r", str(fps),
    "-i", "-",
    "-i", ref_wav,
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
    "-c:a", "aac",
    ref_video
]
pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

for f_i in range(total_frames):
    t = f_i / fps
    # Scene cut at 1.5s: Scene 1 dark purple, Scene 2 cyan/teal
    if t < 1.5:
        color = (int(30 + t * 40), 15, int(70 + t * 50))
    else:
        color = (15, int(60 + (t - 1.5) * 60), int(100 + (t - 1.5) * 40))
    img = Image.new("RGB", (w, h), color)
    draw = ImageDraw.Draw(img)
    draw.text((w // 2 - 80, h // 2), f"Frame {f_i}", fill=(255, 255, 255))
    pipe.stdin.write(np.array(img).tobytes())

pipe.stdin.close()
pipe.wait()

# 2. Create sample song for rendering (3.0 seconds)
new_audio = np.zeros_like(t_audio)
for beat_t in [0.0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.4, 2.8]:
    idx = int(beat_t * sr)
    pulse_t = np.linspace(0, 0.08, int(0.08 * sr))
    new_audio[idx:idx + len(pulse_t)] = np.sin(2 * np.pi * 180 * pulse_t)
wavfile.write(new_song, sr, (new_audio * 30000).astype(np.int16))

# 3. Create sample cover photo
cover = Image.new("RGB", (500, 500), color=(140, 45, 90))
cdraw = ImageDraw.Draw(cover)
cdraw.rectangle([(100, 100), (400, 400)], fill=(220, 100, 140))
cdraw.text((160, 240), "ALBUM ART", fill=(255, 255, 255))
cover.save(photo)

print("Generated sample assets:")
print(f"  Reference video: {ref_video} ({os.path.getsize(ref_video)} bytes)")
print(f"  New song       : {new_song} ({os.path.getsize(new_song)} bytes)")
print(f"  Photo          : {photo} ({os.path.getsize(photo)} bytes)")
