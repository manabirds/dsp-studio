"""Python DSP synthesis generators for Trance one-shot samples (44.1kHz / 24-bit WAV)."""

from __future__ import annotations

from pathlib import Path
from typing import Callable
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


def _time_varying_lpf(audio: np.ndarray, cutoff_env: np.ndarray, sample_rate: int) -> np.ndarray:
    """Apply a segmented 2-pole Butterworth low-pass filter for mono or stereo audio."""
    n = audio.shape[0]
    out = np.zeros_like(audio)
    chunk = 128

    if audio.ndim == 1:
        zi = np.zeros(2)
        for start in range(0, n, chunk):
            end = min(start + chunk, n)
            fc = float(np.clip(cutoff_env[start], 40.0, sample_rate * 0.45))
            b, a = signal.butter(2, fc / (sample_rate * 0.5), btype="low")
            if start == 0:
                zi = signal.lfilter_zi(b, a) * audio[0]
            out[start:end], zi = signal.lfilter(b, a, audio[start:end], zi=zi)
        return out

    for ch in range(audio.shape[1]):
        zi = np.zeros(2)
        for start in range(0, n, chunk):
            end = min(start + chunk, n)
            fc = float(np.clip(cutoff_env[start], 40.0, sample_rate * 0.45))
            b, a = signal.butter(2, fc / (sample_rate * 0.5), btype="low")
            if start == 0:
                zi = signal.lfilter_zi(b, a) * audio[0, ch]
            out[start:end, ch], zi = signal.lfilter(b, a, audio[start:end, ch], zi=zi)
    return out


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

    freq = end_hz + (start_hz - end_hz) * np.exp(-t / pitch_decay_sec)
    phase = 2.0 * np.pi * np.cumsum(freq) / sample_rate
    body = np.sin(phase)
    click = np.exp(-t / 0.0025) * np.sin(2.0 * np.pi * 2200.0 * t) * 0.35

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

    saw = signal.sawtooth(2.0 * np.pi * note_hz * t)
    sub = np.sin(2.0 * np.pi * note_hz * t) * 0.45
    osc = saw * 0.7 + sub

    cutoff_env = cutoff_end_hz + (cutoff_start_hz - cutoff_end_hz) * np.exp(-t / 0.055)
    filtered = _time_varying_lpf(osc, cutoff_env, sample_rate)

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

    stereo = np.stack([saw_l * 0.6 + saw_c * 0.4, saw_r * 0.6 + saw_c * 0.4], axis=1)
    cutoff_env = 320.0 + 4200.0 * np.exp(-t / 0.09)
    out = _time_varying_lpf(stereo, cutoff_env, sample_rate)

    amp_env = np.exp(-t / 0.22)
    fade_in = np.minimum(1.0, t / 0.002)
    fade_out = int(0.03 * sample_rate)
    if fade_out > 0 and n > fade_out:
        amp_env[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    out *= (amp_env * fade_in)[:, None]
    return _normalize_peak(out, target_db=-1.0)


def generate_trance_supersaw(
    note_hz: float = 220.0,
    duration_sec: float = 1.2,
    detune_cents: float = 22.0,
    cutoff_hz: float = 6500.0,
    sample_rate: int = SAMPLE_RATE,
) -> np.ndarray:
    """Synthesize a 7-voice stereo SuperSaw stab/lead one-shot."""
    n = int(duration_sec * sample_rate)
    t = np.arange(n, dtype=np.float64) / sample_rate

    offsets = [-1.0, -0.66, -0.33, 0.0, 0.33, 0.66, 1.0]
    pans = [-0.85, -0.55, -0.25, 0.0, 0.25, 0.55, 0.85]

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(42)

    for offset, pan in zip(offsets, pans):
        freq = note_hz * (2.0 ** ((offset * detune_cents) / 1200.0))
        phase_offset = rng.uniform(0.0, 2.0 * np.pi)
        voice = signal.sawtooth(2.0 * np.pi * freq * t + phase_offset)
        gain_l = np.sqrt(0.5 * (1.0 - pan))
        gain_r = np.sqrt(0.5 * (1.0 + pan))
        left += voice * gain_l
        right += voice * gain_r

    stereo = np.stack([left, right], axis=1) / len(offsets)
    cutoff_env = np.full(n, cutoff_hz, dtype=np.float64)
    out = _time_varying_lpf(stereo, cutoff_env, sample_rate)

    amp_env = np.exp(-t / (duration_sec * 0.65))
    fade_in = np.minimum(1.0, t / 0.005)
    fade_out = int(0.05 * sample_rate)
    if fade_out > 0 and n > fade_out:
        amp_env[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    out *= (amp_env * fade_in)[:, None]
    return _normalize_peak(out, target_db=-1.0)


def generate_trance_noise_sweep(
    duration_sec: float = 2.0,
    start_hz: float = 250.0,
    end_hz: float = 8500.0,
    sample_rate: int = SAMPLE_RATE,
) -> np.ndarray:
    """Synthesize a stereo white-noise riser/downlifter sweep."""
    n = int(duration_sec * sample_rate)
    t = np.arange(n, dtype=np.float64) / sample_rate
    rng = np.random.default_rng(7)
    noise = rng.standard_normal((n, 2))

    # Exponential frequency sweep
    ratio = t / max(duration_sec, 1e-6)
    cutoff_env = start_hz * ((end_hz / max(start_hz, 20.0)) ** ratio)
    out = _time_varying_lpf(noise, cutoff_env, sample_rate)

    # Smooth rise or fall envelope depending on sweep direction
    is_riser = end_hz >= start_hz
    amp_env = ratio ** 1.5 if is_riser else (1.0 - ratio) ** 1.5
    fade = int(0.02 * sample_rate)
    if fade > 0 and n > 2 * fade:
        amp_env[:fade] *= np.linspace(0.0, 1.0, fade)
        amp_env[-fade:] *= np.linspace(1.0, 0.0, fade)

    out *= amp_env[:, None]
    return _normalize_peak(out, target_db=-1.5)


def generate_trance_clap(
    duration_sec: float = 0.35,
    tail_decay_sec: float = 0.09,
    sample_rate: int = SAMPLE_RATE,
) -> np.ndarray:
    """Synthesize a layered Trance clap with multi-tap flam and filtered noise tail."""
    n = int(duration_sec * sample_rate)
    t = np.arange(n, dtype=np.float64) / sample_rate
    rng = np.random.default_rng(99)
    noise = rng.standard_normal((n, 2))

    # Band-pass noise around 1.2kHz - 4.5kHz
    b, a = signal.butter(2, [900.0 / (sample_rate * 0.5), 5500.0 / (sample_rate * 0.5)], btype="band")
    bp_noise = signal.lfilter(b, a, noise, axis=0)

    # Multi-tap flam bursts at 0ms, 11ms, 22ms + main tail at 33ms
    env = np.zeros(n, dtype=np.float64)
    for tap_sec in (0.0, 0.011, 0.022):
        mask = t >= tap_sec
        env[mask] += np.exp(-(t[mask] - tap_sec) / 0.008) * 0.7
    tail_mask = t >= 0.032
    env[tail_mask] += np.exp(-(t[tail_mask] - 0.032) / tail_decay_sec)

    fade_out = int(0.02 * sample_rate)
    if fade_out > 0 and n > fade_out:
        env[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    out = np.tanh(bp_noise * env[:, None] * 1.4)
    return _normalize_peak(out, target_db=-1.0)


GENERATORS: dict[str, Callable[..., np.ndarray]] = {
    "trance_kick": generate_trance_kick,
    "trance_bass": generate_trance_bass,
    "trance_pluck": generate_trance_pluck,
    "trance_supersaw": generate_trance_supersaw,
    "trance_noise_sweep": generate_trance_noise_sweep,
    "trance_clap": generate_trance_clap,
}

PRESETS: dict[str, tuple[str, Callable[..., np.ndarray]]] = {
    "trance_kick": ("kicks", generate_trance_kick),
    "trance_bass": ("bass", generate_trance_bass),
    "trance_pluck": ("plucks", generate_trance_pluck),
    "trance_supersaw": ("leads", generate_trance_supersaw),
    "trance_noise_sweep": ("fx", generate_trance_noise_sweep),
    "trance_clap": ("percussion", generate_trance_clap),
}
