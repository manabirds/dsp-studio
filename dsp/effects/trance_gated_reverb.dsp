declare name "Trance Gated Reverb";
declare author "manabirds / muse";
declare version "0.1";
declare description "Gated reverb for trance snares/claps: dense early reflections + noise tail cut by envelope follower gate.";

import("stdfaust.lib");

size     = hslider("h:Reverb/Size", 0.6, 0, 1, 0.01);
damp     = hslider("h:Reverb/Damping[unit:Hz][scale:log]", 6000, 1000, 16000, 1);
predelay = hslider("h:Reverb/Pre-Delay[unit:ms]", 18, 0, 120, 0.1);
hold     = hslider("h:Gate/Hold[unit:ms]", 180, 20, 600, 1);
gatefall = hslider("h:Gate/Fall[unit:ms]", 60, 5, 400, 1);
thresh   = hslider("h:Gate/Threshold[unit:dB]", -32, -60, -6, 0.1);
mix      = hslider("h:Output/Mix", 0.4, 0, 1, 0.01);

// Freeverb (stereo) with predelay; size maps to comb feedback
verb(l, r) = (l : de.fdelay(44100, predelay * 44.1)),
             (r : de.fdelay(44100, predelay * 44.1))
           : re.stereo_freeverb(0.7 + size * 0.25, 0.5, 0.5, 23)
           : fi.lowpass(2, damp), fi.lowpass(2, damp);

// envelope follower on dry input triggers gate envelope
envfollow(x) = x : abs : si.smooth(ba.tau2pole(0.002));
gateenv(x) = envfollow(x) > ba.db2linear(thresh)
           : en.ar(0.002, (hold + gatefall) / 1000)
           : min(1);

process(l, r) = l * (1 - mix) + wetl * mix,
                r * (1 - mix) + wetr * mix
with {
    mono = (l + r) * 0.5;
    g = gateenv(mono);
    wetl = verb(l, r) : _, ! : *(g * 0.8);
    wetr = verb(l, r) : !, _ : *(g * 0.8);
};
