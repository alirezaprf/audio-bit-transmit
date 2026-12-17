"""Turn a byte string into the original two-tone PCM frame."""

import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write

sample_rate = 8000  # 8 kHz is fine for phone audio
f0 = 1200           # frequency for bit 0
f1 = 2200           # frequency for bit 1
T_symbol = 0.05     # 50 ms per bit
A = 0.5             # amplitude (avoid clipping: max is 1.0)

preamble_bits = [1, 0] * 40


def bits_to_tone(bits):
    t = np.arange(0, T_symbol, 1/sample_rate)
    # Both tones complete an integer number of cycles in one symbol.
    tones = np.array([A * np.sin(2 * np.pi * f * t) for f in (f0, f1)], dtype=np.float32)
    return tones[np.asarray(bits, dtype=np.intp)].ravel()


def bytes_to_bits(byte_array):
    bits = []
    for byte in byte_array:
        for i in range(8):
            bits.append((byte >> (7 - i)) & 1)  # MSB first
    return bits


def xor_byte(msg):
    checksum = 0
    for b in msg:
        checksum ^= b
    return checksum


def encode(msg):
    data_bits = bytes_to_bits(msg)
    data_bits += bytes_to_bits(bytes([xor_byte(msg)]))
    all_bits = preamble_bits + data_bits
    signal = bits_to_tone(all_bits)
    return np.int16(signal * 32767)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", nargs="?", default="HELLO", help="UTF-8 text")
    parser.add_argument("-o", "--output", type=Path, default=Path("tx_signal.wav"))
    args = parser.parse_args()
    msg = args.message.encode("utf-8")
    samples = encode(msg)
    write(args.output, sample_rate, samples)
    print(f"{args.output} | {len(msg)} bytes | XOR 0x{xor_byte(msg):02X} | "
          f"{len(samples)} samples | {len(samples) / sample_rate:.1f} s")


if __name__ == "__main__":
    main()
