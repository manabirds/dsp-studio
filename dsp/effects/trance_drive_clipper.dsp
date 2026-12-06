declare name "TranceDriveClipper";
declare author "dsp-studio";
declare version "0.1.0";
declare description "Simple stereo soft-clipper with input drive and output trim for Trance buses";

import("stdfaust.lib");

drive = hslider("Drive [style:knob]", 1.5, 1.0, 8.0, 0.05) : si.smoo;
mix   = hslider("Mix [style:knob]", 1.0, 0.0, 1.0, 0.01) : si.smoo;
trim  = hslider("Output [unit:dB][style:knob]", 0.0, -18.0, 6.0, 0.1) : ba.db2linear : si.smoo;

saturate(x) = ma.tanh(x * drive) / ma.tanh(drive);
channel(x)  = (x * (1.0 - mix) + saturate(x) * mix) * trim;

process = channel, channel;
