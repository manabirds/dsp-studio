declare name "Trance Supersaw";
declare author "manabirds / muse";
declare version "0.1";
declare description "7-voice detuned supersaw for trance leads/pads. MIDI-ready (freq/gain/gate). Python counterpart: generators/trance_oneshots.py generate_trance_supersaw (same detune/cutoff defaults).";

import("stdfaust.lib");

// --- MIDI-style controls (faust2vst / architecture files map these) ---
freq = hslider("freq[unit:Hz]", 440, 20, 8000, 0.01);
gain = hslider("gain", 0.8, 0, 1, 0.01);
gate = button("gate");

// --- Panel controls ---
detune  = hslider("h:Supersaw/Detune[unit:cents]", 22, 0, 60, 0.1);
mix     = hslider("h:Supersaw/Side Mix", 0.75, 0, 1, 0.01);
cutoff  = hslider("h:Filter/Cutoff[unit:Hz][scale:log]", 6500, 100, 16000, 1);
reso    = hslider("h:Filter/Resonance", 0.7, 0.5, 12, 0.01);
attack  = hslider("h:Envelope/Attack[unit:s][scale:log]", 0.005, 0.001, 2, 0.001);
decay   = hslider("h:Envelope/Decay[unit:s][scale:log]", 0.25, 0.01, 4, 0.01);
sustain = hslider("h:Envelope/Sustain", 0.8, 0, 1, 0.01);
release = hslider("h:Envelope/Release[unit:s][scale:log]", 0.3, 0.01, 4, 0.01);
width   = hslider("h:Output/Stereo Width", 0.6, 0, 1, 0.01);
level   = hslider("h:Output/Level", 0.7, 0, 1, 0.01);

// JP-8000 style spread: fixed ratios scaled by detune amount
voice(cents, pan) = os.sawtooth(freq * pow(2, cents * detune / 22 / 1200)) : *(pan);

center = voice(0, 1);
left   = voice(-18, mix) + voice(-7, mix * 0.8) + voice(11, mix * 0.55);
right  = voice(18, mix)  + voice(7,  mix * 0.8) + voice(-11, mix * 0.55);

env = en.adsre(attack, decay, sustain, release, gate);

// gentle stereo spread: cross-mix by width
spread(l, r) = l * (1 - width * 0.25) + r * width * 0.25,
               r * (1 - width * 0.25) + l * width * 0.25;

process = spread(center + left, center + right)
        : fi.resonlp(cutoff, reso, 1), fi.resonlp(cutoff, reso, 1)
        : *(env * gain * level * 0.5), *(env * gain * level * 0.5)
        : ma.tanh, ma.tanh;
