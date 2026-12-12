declare name "Trance Ping-Pong Delay";
declare author "manabirds / muse";
declare version "0.1";
declare description "Tempo-synced stereo ping-pong delay with filtered feedback for trance leads/plucks.";

import("stdfaust.lib");

// --- Panel controls ---
bpm      = hslider("h:Sync/BPM", 138, 60, 200, 0.1);
division = hslider("h:Sync/Division[style:menu{'1/4':0;'Dotted 1/8':1;'1/8':2;'1/16':3}]", 1, 0, 3, 1);
feedback = hslider("h:Delay/Feedback", 0.45, 0, 0.85, 0.01);
damp     = hslider("h:Delay/Damping[unit:Hz][scale:log]", 4500, 500, 16000, 1);
hp       = hslider("h:Delay/Low Cut[unit:Hz][scale:log]", 250, 20, 2000, 1);
mix      = hslider("h:Output/Mix", 0.35, 0, 1, 0.01);
width    = hslider("h:Output/Width", 0.9, 0, 1, 0.01);

// delay time in samples from BPM + division
beat = 60.0 / bpm;
divsec = ba.if(int(division) == 0, beat, ba.if(int(division) == 1, beat * 0.75, ba.if(int(division) == 2, beat * 0.5, beat * 0.25)));
dsamp = divsec * ma.SR : si.smoo;

// cross-feedback ping-pong: L feeds R, R feeds L
filt = fi.lowpass(2, damp) : fi.highpass(1, hp);
crossfb(a, b) = (b * feedback : filt), (a * feedback : filt);
maxd = 2 * 44100;
pp = ((+ : de.fdelay(maxd, dsamp)), (+ : de.fdelay(maxd, dsamp))) ~ crossfb;

mixdown(dl, dr, wl, wr) = dl * (1 - mix) + wl * mix * width,
                          dr * (1 - mix) + wr * mix * width;

process = _, _ <: _, _, pp : mixdown;
