"""Python DSP synthesis generators for Trance one-shot samples (44.1kHz / 24-bit WAV)."""

from __future__ import annotations

from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf

SAMPLE_RATE = 44100


def _normalize_peak(audio: np.ndarray, target_db: float = -1.0) -> np.ndarray:
    peak = float(np.max(np.abs(audio)))
    if peak == 0.0:
        return audio
    target_amp = 10.0 ** (target_db / 20.0)
    return audio * (target_amp / peak)


def write_wav_24bit(path: Path, audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> Path:
    """Write mono or stereo float audio as 24-bit PCM WAV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(audio, -1.0, 1.0)
    sf.write(str(path), clipped, sample_rate, subtype="PCM_24")
    return path


def generate_trance_kick(
    duration_sec: float = 0.45,
    start_hz: float = 190.0,
    end_hz: float = 48.0,
    pitch_decay_sec: float = 0.045,
    amp_decay_sec: float = 0.16,
    drive: float = 1.6,
    sample_rate: int = SAMPLE_RATE,
) -> np.ndarray:
    """Synthesize a punchy Trance kick one-shot."""
    n = int(duration_sec * sample_rate)
    t = np.arange(n, dtype=np.float64) / sample_rate

    # Exponential pitch sweep
    freq = end_hz + (start_hz - end_hz) * np.exp(-t / pitch_decay_sec)
    phase = 2.0 * np.pi * np.cumsum(freq) / sample_rate
    body = np.sin(phase)

    # Short transient click
    click = np.exp(-t / 0.0025) * np.sin(2.0 * np.pi * 2200.0 * t) * 0.35

    # Amplitude envelope with tiny fade-in and tail fade-out
    amp_env = np.exp(-t / amp_decay_sec)
    fade_in = np.minimum(1.0, t / 0.001)
    fade_out_samples = int(0.02 * sample_rate)
    if fade_out_samples > 0 and n > fade_out_samples:
        amp_env[-fade_out_samples:] *= np.linspace(1.0, 0.0, fade_out_samples)

    raw = (body + click) * amp_env * fade_in
    driven = np.tanh(raw * drive)
    return _normalize_peak(driven, target_db=-0.5)


def generate_trance_bass(
    note_hz: float = 55.0,
    duration_sec: float = 0.22,
    cutoff_start_hz: float = 1400.0,
    cutoff_end_hz: float = 160.0,
    drive: float = 1.3,
    sample_rate: int = SAMPLE_RATE,
) -> np.ndarray:
    """Synthesize a tight Trance rolling/offbeat bass one-shot."""
    n = int(duration_sec * sample_rate)
    t = np.arange(n, dtype=np.float64) / sample_rate

    # Sawtooth + sub sine
    saw = signal.sawtooth(2.0 * np.pi * note_hz * t)
    sub = np.sin(2.0 * np.pi * note_hz * t) * 0.45
    osc = saw * 0.7 + sub

    # Time-varying 2-pole low-pass approximation via segmented filtering
    cutoff_env = cutoff_end_hz + (cutoff_start_hz - cutoff_end_hz) * np.exp(-t / 0.055)
    filtered = np.zeros_like(osc)
    chunk = 128
    zi = np.zeros(2)
    for start in range(0, n, chunk):
        end = min(start + chunk, n)
        fc = float(np.clip(cutoff_env[start], 40.0, sample_rate * 0.45))
        b, a = signal.butter(2, fc / (sample_rate * 0.5), btype="low")
        if start == 0:
            zi = signal.lfilter_zi(b, a) * osc[0]
        filtered[start:end], zi = signal.lfilter(b, a, osc[start:end], zi=zi)

    amp_env = np.exp(-t / 0.14)
    fade_in = np.minimum(1.0, t / 0.002)
    fade_out = int(0.015 * sample_rate)
    if fade_out > 0 and n > fade_out:
        amp_env[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    out = np.tanh(filtered * amp_env * fade_in * drive)
    return _normalize_peak(out, target_db=-1.0)


def generate_trance_pluck(
    note_hz: float = 220.0,
    duration_sec: float = 0.6,
    detune_cents: float = 14.0,
    sample_rate: int = SAMPLE_RATE,
) -> np.ndarray:
    """Synthesize a stereo detuned Trance pluck one-shot."""
    n = int(duration_sec * sample_rate)
    t = np.arange(n, dtype=np.float64) / sample_rate

    detune_ratio = 2.0 ** (detune_cents / 1200.0)
    saw_l = signal.sawtooth(2.0 * np.pi * (note_hz / detune_ratio) * t)
    saw_c = signal.sawtooth(2.0 * np.pi * note_hz * t)
    saw_r = signal.sawtooth(2.0 * np.pi * (note_hz * detune_ratio) * t)

    left = saw_l * 0.6 + saw_c * 0.4
    right = saw_r * 0.6 + saw_c * 0.4
    stereo = np.stack([left, right], axis=1)

    cutoff_env = 320.0 + 4200.0 * np.exp(-t / 0.09)
    amp_env = np.exp(-t / 0.22)
    fade_in = np.minimum(1.0, t / 0.002)
    fade_out = int(0.03 * sample_rate)
    if fade_out > 0 and n > fade_out:
        amp_env[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    out = np.zeros_like(stereo)
    chunk = 128
    for ch in range(2):
        zi = np.zeros(2)
        for start in range(0, n, chunk):
            end = min(start + chunk, n)
            fc = float(np.clip(cutoff_env[start], 60.0, sample_rate * 0.45))
            b, a = signal.butter(2, fc / (sample_rate * 0.5), btype="low")
            if start == 0:
                zi = signal.lfilter_zi(b, a) * stereo[0, ch]
            out[start:end, ch], zi = signal.lfilter(b, a, stereo[start:end, ch], zi=zi)
        out[:, ch] *= amp_env * fade_in

    return _normalize_peak(out, target_db=-1.0)


PRESETS = {
    "trance_kick": ("kicks", generate_trance_kick),
    "trance_bass": ("bass", generate_trance_bass),
    "trance_pluck": ("plucks", generate_trance_pluck),
}
