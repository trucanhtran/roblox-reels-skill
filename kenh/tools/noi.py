#!/usr/bin/env python3
"""Đọc một đoạn văn bằng giọng đã lưu trong kenh/voices.json (VieNeu-TTS v3 Turbo).
    python kenh/tools/noi.py "Ở con hẻm này..." ra.wav [--voice giong-1]
Python phải có vieneu và soundfile (đang dùng sticky-brain-skill/xom-bat-on/.venv).
"""
import argparse, json, os, subprocess
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 48000
ap = argparse.ArgumentParser(); ap.add_argument("text"); ap.add_argument("out"); ap.add_argument("--voice")
a = ap.parse_args()
db = json.load(open(os.path.join(HERE, "..", "voices.json"), encoding="utf-8")); v = db["voices"][a.voice or db["default"]]
from vieneu import Vieneu
x = Vieneu().infer(a.text, voice={"speaker_emb": np.asarray(v["speaker_emb"], np.float32), "codes": np.asarray(v["codes"], np.int64)}, temperature=v["temperature"])
raw = a.out + ".raw.wav"; sf.write(raw, np.asarray(x, np.float32).reshape(-1), SR)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"asetrate={SR*v['pitch']:.0f},aresample={SR},atempo={v['tempo']/v['pitch']:.4f},loudnorm=I=-14:TP=-1.5", "-ar", str(SR), a.out], check=True)
os.remove(raw); print(a.out, v["name"])
