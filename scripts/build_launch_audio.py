#!/usr/bin/env python3
"""Erzeugt den knackigen 22,5-Sekunden-Soundtrack fuer das Floskel-Sans-Launch-Video (Tipp-Klicks, Snaps, ruhiger moderner Puls)."""
import math
import os
import random
import struct
import subprocess
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_WAV = os.path.join(ROOT, ".cache", "launch_audio.wav")
OUT_M4A = os.path.join(ROOT, ".cache", "launch_audio.m4a")
DURATION = 22.5
SR = 48000


def main():
    os.makedirs(os.path.dirname(OUT_WAV), exist_ok=True)
    n = int(DURATION * SR)
    L = [0.0] * n
    R = [0.0] * n
    rng = random.Random(42)

    def add_tone(t0, freq, dur, amp, pan=0.0, decay=6.0, harm2=0.18):
        i0 = int(t0 * SR)
        m = int(dur * SR)
        if i0 >= n:
            return
        ie = min(n, i0 + m)
        gl = math.cos((pan + 1.0) * math.pi / 4.0)
        gr = math.sin((pan + 1.0) * math.pi / 4.0)
        w1 = 2 * math.pi * freq / SR
        atk = max(1, int(0.012 * SR))
        for k in range(ie - i0):
            t = k / SR
            env = (k / atk) if k < atk else math.exp(-t * decay)
            s = math.sin(w1 * k) + harm2 * math.sin(2 * w1 * k) * math.exp(-t * decay * 1.4)
            v = s * env * amp
            L[i0 + k] += v * gl
            R[i0 + k] += v * gr

    def add_keyclick(t0, amp=0.22, pitch=1.0):
        i0 = int(t0 * SR)
        m = int(0.028 * SR)
        if i0 >= n:
            return
        ie = min(n, i0 + m)
        w = 2 * math.pi * (1450 * pitch) / SR
        w_low = 2 * math.pi * (240 * pitch) / SR
        for k in range(ie - i0):
            t = k / SR
            env = math.exp(-t * 160.0)
            click = (math.sin(w * k) * 0.45 + math.sin(w_low * k) * 0.35 + (rng.random() * 2 - 1) * 0.20)
            v = click * env * amp
            L[i0 + k] += v
            R[i0 + k] += v

    def add_snap(t0, amp=0.35):
        # Crisp UI snap + warm confirmation pop
        add_keyclick(t0, amp=amp, pitch=1.35)
        add_tone(t0, 523.25, 0.18, amp * 0.42, pan=0.0, decay=18.0, harm2=0.25)
        add_tone(t0 + 0.03, 783.99, 0.22, amp * 0.34, pan=0.1, decay=14.0, harm2=0.15)

    def add_kick(t0, amp=0.28):
        i0 = int(t0 * SR)
        m = int(0.18 * SR)
        if i0 >= n:
            return
        ie = min(n, i0 + m)
        phase = 0.0
        for k in range(ie - i0):
            t = k / SR
            freq = 48.0 + 95.0 * math.exp(-t * 28.0)
            phase += 2 * math.pi * freq / SR
            env = math.exp(-t * 14.0)
            v = math.sin(phase) * env * amp
            L[i0 + k] += v
            R[i0 + k] += v

    # Subtle modern electronic pulse (120 BPM = 0.5s beat)
    chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 392.00],  # G6
    ]
    for bar in range(11):
        bt = bar * 2.0
        if bt >= DURATION - 1.6:
            break
        notes = chords[bar % len(chords)]
        for idx, f in enumerate(notes):
            add_tone(bt + idx * 0.02, f, 1.9, 0.075, pan=(idx - 1.5) * 0.25, decay=1.8, harm2=0.12)
        add_kick(bt, 0.20)
        add_kick(bt + 1.0, 0.14)
        # Soft hi-hat tick on offbeats
        add_keyclick(bt + 0.5, 0.045, pitch=2.8)
        add_keyclick(bt + 1.5, 0.045, pitch=2.8)

    # Synced sound effects matching launch_video.html exact timestamps!
    add_snap(1.45, 0.28)       # Beat 1 red wave draws under KI-Floskeln
    add_kick(3.20, 0.34)       # Beat 2 crimson wipe
    add_keyclick(5.35, 0.22, 1.2)  # Beat 3 dropdown opens
    add_snap(7.45, 0.42)       # Beat 3 CLICK "Floskel Sans" -> 5 red underlines!

    # Beat 4 live typing "19 % Mehrwertsteuer" (11.45s, dt=0.085s, 19 chars)
    for k in range(19):
        add_keyclick(11.45 + k * 0.085, 0.24, pitch=0.92 + rng.random() * 0.18)
    # Beat 4 backspacing "steuer" (14.15s, dt=0.095s, 6 deletes)
    for k in range(6):
        add_keyclick(14.15 + k * 0.095, 0.22, pitch=0.78 + rng.random() * 0.08)
    # The instant "Mehrwert" snaps red!
    add_snap(14.15 + 5 * 0.095 + 0.02, 0.44)

    # Beat 5 spec pops
    add_keyclick(16.20, 0.18, 1.3)
    add_keyclick(16.40, 0.18, 1.5)
    add_keyclick(16.60, 0.18, 1.7)

    # Beat 6 final warm resolving chord
    for idx, f in enumerate([130.81, 261.63, 329.63, 392.00, 493.88]):
        add_tone(19.0 + idx * 0.03, f, 3.4, 0.095, pan=(idx - 2) * 0.2, decay=1.1, harm2=0.14)

    # Soft fade out last 1.4s
    fo = int(1.4 * SR)
    for i in range(n):
        g = 1.0
        if i > n - fo:
            g = max(0.0, (n - i) / fo)
        L[i] = max(-0.92, min(0.92, L[i] * g))
        R[i] = max(-0.92, min(0.92, R[i] * g))

    with wave.open(OUT_WAV, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        buf = bytearray()
        for l, r in zip(L, R):
            buf += struct.pack("<hh", int(l * 32767), int(r * 32767))
        w.writeframes(buf)

    subprocess.run([
        "ffmpeg", "-y", "-i", OUT_WAV,
        "-af", "alimiter=limit=0.95",
        "-c:a", "aac", "-b:a", "192k", OUT_M4A
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("OK launch audio:", OUT_M4A)


if __name__ == "__main__":
    main()
