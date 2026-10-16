# 2026-10-16 — Web interface verification

## Scope

This entry records verification of the current local web interface and supplements the 2026-08-28 command-line verification. No generation algorithm was changed for this verification.

The browser exposes Random chord tones (V0) and Rule-guided role & octave sampling (V2.1). V1 and V2.0 remain available through the command-line tools and API. The page defaults to `Dm7 | G7 | Cmaj7`, seed `42`, and 120 BPM. Clearing the seed requests a new random seed.

## Environment and method

- Windows, Python 3.12.10, using the existing project `.venv`.
- HTTP checks used an in-process `ThreadingHTTPServer` bound to an ephemeral localhost port, with requests made through Python's `urllib`.
- MIDI responses were decoded and inspected with `mido`.
- JavaScript syntax was checked with `node --check`.
- This was not a clean-environment installation test or a browser end-to-end test.

## Current implementation

`web_app.py` parses input, invokes the generator, creates MIDI in a temporary directory, and returns notes, traces, the actual seed, BPM, and Base64 MIDI. Trace serialization uses `to_dict()` so computed final weights are included.

`web.html` handles input, generation, MIDI download, and local Upright Bass playback. Audio buffers are loaded as needed and cached. Playback is scheduled against the audio clock; pause and resume use the audio context.

`explanation.js` presents selected-note details, selection factors, and candidates, with expandable raw JSON. V2.1 separates role and octave stages; displayed octave probabilities are conditional on the selected role. The random baseline has no rule-scoring trace.

Sample credits and licenses are stored under `assets/upright-bass/`. Browser samples come from FluidR3_GM / MIDI.js Soundfonts, independently of the FiloBass role-transition data.
