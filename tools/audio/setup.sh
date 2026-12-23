#!/bin/sh
# Fetches everything the audio build needs into $AUDIO_WORK (about 6 GB, nothing goes into the repository).
set -e
: "${AUDIO_WORK:?set AUDIO_WORK to a scratch directory}"
mkdir -p "$AUDIO_WORK/src" "$AUDIO_WORK/tts" && cd "$AUDIO_WORK"
apt-get install -y ffmpeg fluidsynth musescore-general-soundfont git
python3 -m venv --system-site-packages venv
./venv/bin/pip install numpy scipy numba soundfile matplotlib pillow pyworld onnxruntime sherpa-onnx espeakng-loader phonemizer-fork

get() { [ -d "src/$3" ] || { git clone --filter=blob:none --no-checkout "https://github.com/$1" "src/$3" && git -C "src/$3" sparse-checkout init --no-cone && printf "$4" > "src/$3/.git/info/sparse-checkout" && git -C "src/$3" checkout -q "$2"; }; }
get sgossner/VCSL c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e VCSL '/*\n'
get sgossner/VSCO-2-CE 440300901dfe9275fd84e0b7763af1f8443ae62e VSCO-2-CE '/*\n'
get sfzinstruments/karoryfer.meatbass ac9e859564bda286ab5ec672d00ff1aa2fef2895 karoryfer.meatbass '/*\n'
get sfzinstruments/karoryfer.swirly-drums c40dafe0011cb2e54c0c220ff0fa308a11fc60f5 karoryfer.swirly-drums '/*\n'
get sfzinstruments/karoryfer.weresax a4d756b21d2a573aca0d840cce7e71ba5effd4c6 karoryfer.weresax '/*\n'
get sfzinstruments/SalamanderGrandPiano 3382bf9496bba2486f5ab0de55a264d1dfc38404 SalamanderGrandPiano '/*\n'
get rafaelmardojai/blanket 15b0f6c42e76f44493f2284e443eda75b3ca0671 blanket '/data/resources/sounds/\n/SOUNDS_LICENSING.md\n'
mkdir -p src/civ src/kenney
get reneodlt/civitas d7e740e95832bb16812ad047ee44b91c2b7a7675 civ/r '/packages/client/src/audio/files/\n/packages/client/src/audio/CREDITS.md\n'
get pegross/card-crafter 82c11e0a3bae1fbd8ed741c00dba91d3afc078e6 kenney/cc '/demos/audio_source_library/README.md\n/demos/audio_source_library/extracted/\n'

R=https://github.com/k2-fsa/sherpa-onnx/releases/download
for f in tts-models/kokoro-multi-lang-v1_0 tts-models/vits-piper-en_GB-vctk-medium asr-models/sherpa-onnx-whisper-base.en; do
  [ -d "tts/${f#*/}" ] || curl -fL "$R/$f.tar.bz2" | tar -xj -C tts
done
