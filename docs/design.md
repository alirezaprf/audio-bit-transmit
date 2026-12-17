# Reading bytes from two tones

[Back to the experiment](../README.md)

## Why the window length matters

The transmitter generates a sine wave at half scale and writes signed 16-bit samples. Both choices of frequency complete a whole number of cycles in 50 ms. Starting the next tone at phase zero therefore lands on the same phase that the previous tone would have reached.

The [receiver](../receive.py) takes a real FFT of each group of 400 samples. The spacing between bins is `8000 / 400 = 20 Hz`.

| Bit | Tone | Peak bin |
| --- | ---: | ---: |
| 0 | 1,200 Hz | 60 |
| 1 | 2,200 Hz | 110 |

If another bin wins, the receiver rejects the symbol. Silence peaks at bin zero. This simple rule assumes clean, aligned input and imposes no minimum level or confidence margin.

The [spectrogram](tones.svg) uses a *different* window. A 20 ms Hann window slides forward every 2.5 ms to show the transitions between symbols. Near a boundary it can contain pieces of both tones. The receiver makes just one decision per 50 ms.

## Where the frame ends

The original format has no length field. The reader checks the first 80 bits against the preamble, groups the rest into bytes, then treats the last byte as the checksum. End of file is part of the framing. Concatenating two WAV payloads or padding a file with silence breaks that assumption.

For `n` bytes the duration is `4.4 + 0.4 × n` seconds. Even an empty message occupies 4.4 seconds because it includes the preamble and a zero checksum.

## Flip one bit

Run this from the repository root. The first preamble symbol is a clean `1`. Copying it over the first bit of `H` changes `0x48` to `0xC8` without generating an invalid tone.

```python
from receive import SYMBOL, decode
from transmit import encode, preamble_bits

samples = encode(b"HELLO")
start = len(preamble_bits) * SYMBOL
samples[start:start + SYMBOL] = samples[:SYMBOL]
decode(samples)  # ValueError: checksum mismatch
```

The original checksum is `0x42`. Changing that high bit makes the receiver compute `0xC2`, so it rejects the frame. Swapping the letters `H` and `E` would go undetected because XOR is independent of byte order. The [tests](../test_audio.py) exercise both the single-bit failure and the byte-order limitation.

## Reference file

The original and regenerated `HELLO` files have the same SHA-256 digest.

```text
e41108e3eb9d5728ef9436b91291288169db2acd1445a05dbec0a5994fb7ab36
```

The test suite checks the stored file against this digest and compares its 51,200 samples to a fresh encoding. [GitHub Actions](../.github/workflows/test.yml) also compares the complete WAV files, including their headers.
