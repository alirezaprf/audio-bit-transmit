import numpy as np
from scipy.io.wavfile import write

sample_rate = 8000  # 8 kHz is fine for phone audio
f0 = 1200           # frequency for bit 0
f1 = 2200           # frequency for bit 1
T_symbol = 0.05     # 50 ms per bit
A = 0.5             # amplitude (avoid clipping: max is 1.0)

def bits_to_tone(bits):
    t = np.arange(0, T_symbol, 1/sample_rate)
    signal = np.array([], dtype=np.float32)
    for b in bits:
        f = f1 if b == 1 else f0
        tone = A * np.sin(2 * np.pi * f * t)
        signal = np.concatenate((signal, tone.astype(np.float32)))
    return signal

def bytes_to_bits(byte_array):
    bits = []
    for byte in byte_array:
        for i in range(8):
            bits.append((byte >> (7 - i)) & 1)  # MSB first
    return bits

# Example message
msg = b"HELLO"  # bytes
preamble_bits = [1,0] * 40  # 80 bits of 1010...
data_bits = bytes_to_bits(msg)

# Simple checksum (XOR of bytes)
checksum = 0
for b in msg:
    checksum ^= b
data_bits += bytes_to_bits(bytes([checksum]))

all_bits = preamble_bits + data_bits
signal = bits_to_tone(all_bits)

# Scale to int16 for WAV
signal_int16 = np.int16(signal * 32767)
write("tx_signal.wav", sample_rate, signal_int16)
print("Saved to tx_signal.wav")
