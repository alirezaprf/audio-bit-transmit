import hashlib
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.io.wavfile import read, write

from receive import SYMBOL, decode, read_bits, read_message
from transmit import bytes_to_bits, encode, preamble_bits, sample_rate, xor_byte


class AudioTests(unittest.TestCase):
    def test_reference_wav(self):
        path = Path(__file__).parent / "examples" / "hello.wav"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "e41108e3eb9d5728ef9436b91291288169db2acd1445a05dbec0a5994fb7ab36")
        rate, samples = read(path)
        self.assertEqual((rate, len(samples)), (8000, 51200))
        np.testing.assert_array_equal(samples, encode(b"HELLO"))
        self.assertEqual(read_message(path), b"HELLO")

    def test_bit_order_and_checksum(self):
        self.assertEqual(bytes_to_bits(b"H"), [0, 1, 0, 0, 1, 0, 0, 0])
        self.assertEqual(xor_byte(b"HELLO"), 0x42)
        self.assertEqual(read_bits(encode(b"HELLO"))[-8:].tolist(), [0, 1, 0, 0, 0, 0, 1, 0])

    def test_frequencies(self):
        blocks = encode(b"HELLO")[:800].reshape(2, 400)
        peaks = abs(np.fft.rfft(blocks)).argmax(axis=1)
        self.assertEqual((peaks * 20).tolist(), [2200, 1200])

    def test_round_trip(self):
        for msg in [b"", b"HELLO", bytes(range(256)), "سلام".encode()]:
            with self.subTest(length=len(msg)):
                self.assertEqual(decode(encode(msg)), msg)

    def test_wrong_format(self):
        samples = encode(b"x")
        for bad in [samples.astype(np.float32), np.column_stack([samples, samples])]:
            with self.assertRaisesRegex(ValueError, "mono"):
                decode(bad)
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "wrong.wav"
            write(path, sample_rate * 2, samples)
            with self.assertRaisesRegex(ValueError, "8000"):
                read_message(path)

    def test_truncation(self):
        samples = encode(b"x")
        for bad in [samples[:-1], samples[:-SYMBOL], samples[:SYMBOL], samples[:0]]:
            with self.assertRaises(ValueError):
                decode(bad)

    def test_silence(self):
        with self.assertRaisesRegex(ValueError, "dominant tone"):
            decode(np.zeros(88 * SYMBOL, dtype=np.int16))

    def test_wrong_preamble(self):
        samples = encode(b"x")
        samples[:SYMBOL] = samples[SYMBOL:2 * SYMBOL]
        with self.assertRaisesRegex(ValueError, "preamble"):
            decode(samples)

    def test_valid_tone_but_wrong_bit(self):
        samples = encode(b"HELLO")
        start = len(preamble_bits) * SYMBOL
        # The first bit of H is zero. Replace it with a clean one.
        samples[start:start + SYMBOL] = samples[:SYMBOL]
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            decode(samples)

    def test_xor_limitation(self):
        self.assertEqual(xor_byte(b"AB"), xor_byte(b"BA"))
