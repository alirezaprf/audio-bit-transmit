# Audio Bit Transmitter

[![Round-trip tests](https://github.com/alirezaprf/audio-bit-transmit/actions/workflows/test.yml/badge.svg)](https://github.com/alirezaprf/audio-bit-transmit/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/license-MIT-218579)](LICENSE)

**Can you hear the letter H?** In [this 6.4-second WAV](https://github.com/alirezaprf/audio-bit-transmit/raw/refs/heads/main/examples/hello.wav), wait for the alternating tones to stop at four seconds. The next eight notes go **low, high, low, low, high, low, low, low**. That's `01001000`, the ASCII letter `H`.

![Measured spectrogram of H and E. Every 50 ms, the signal selects 1200 Hz for 0 or 2200 Hz for 1.](docs/tones.svg)

*The first two letters of `HELLO`, measured from the [sample file](examples/hello.wav) by [plot.py](plot.py). Each column is one bit.*

## Try it

With Python 3.12 in a virtual environment, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python receive.py examples/hello.wav
# HELLO

python transmit.py "Hi" -o hi.wav
# hi.wav | 2 bytes | XOR 0x21 | 41600 samples | 5.2 s
python receive.py hi.wav
# Hi
```

The CLI uses UTF-8. In Python, `decode(encode(data))` works on arbitrary bytes, including zero bytes and values above `0x7F`.

## Inside the signal

I used binary frequency-shift keying (BFSK). One bit lasts 50 ms, which gives each tone exactly 400 samples at 8 kHz. A low tone completes 60 cycles in that window and a high tone completes 110. That makes the two bits easy to distinguish in a Fourier transform.

| Time in `hello.wav` | Contents | Bits |
| --- | --- | ---: |
| 0.0–4.0 s | Preamble, `10` repeated 40 times | 80 |
| 4.0–6.0 s | `48 45 4C 4C 4F` in hex, most significant bit first | 40 |
| 6.0–6.4 s | XOR of the five bytes, `42` in hex | 8 |

```mermaid
flowchart LR
    A["Bytes + XOR"] --> B["Prefix 80 bits"]
    B --> C["Select tone per bit"]
    C --> D["Mono WAV"]
    D --> E["FFT per 400 samples"]
    E --> F["Check prefix and XOR"]
    F --> G["Bytes"]
```

The receiver expects **one complete frame starting at sample zero**. A recording made through a microphone would need a way to find the start and track timing. [Design notes](docs/design.md) cover the receiver, a deliberate bit flip, and an error the checksum misses.

## Reproduce the experiment

```sh
python transmit.py
python receive.py
python -m unittest -v
python plot.py
```

The default transmission is `HELLO`. CI compares the generated WAV byte for byte with the reference, checks the decoded message and rebuilds the spectrogram.

## Original experiment

I wrote the [original transmitter](https://github.com/alirezaprf/audio-bit-transmit/blob/775951a3a9f24bc065cc0430c33585c09b434a63/test.py) in April 2026. The first commit preserves that file using its **April 11, 2026** modification time. The saved WAV from that day is the reference for this project. The command-line interface, receiver, visualization and tests came later.

[MIT license](LICENSE)
