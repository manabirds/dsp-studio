declare name "Trance Pump Duck";
declare author "manabirds / muse";
declare version "0.1";
declare description "Tempo-synced sidechain-style pumping ducker (no sidechain input needed) for trance pads/bass.";

import("stdfaust.lib");

bpm    = hslider("h:Sync/BPM", 138, 60, 200, 0.1);
depth  = hslider("h:Pump/Depth", 0.75, 0, 1, 0.01);
attack = hslider("h:Pump/Attack[unit:ms]", 4, 0.1, 50, 0.1);
curve  = hslider("h:Pump/Curve", 1.6, 0.5, 4, 0.01);
mix    = hslider("h:Output/Mix", 1, 0, 1, 0.01);

// phase 0..1 per beat; gain dips at beat start and recovers
phase = os.phasor(1, bpm / 60);
recover = pow(phase, curve);
duckgain = 1 - depth * (1 - recover);
smoothed = duckgain : si.smooth(ba.tau2pole(attack / 1000));

process(l, r) = l * g, r * g
with {
    g = (1 - mix) + mix * smoothed;
};
