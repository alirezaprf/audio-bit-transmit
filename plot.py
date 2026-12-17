"""Plot the first two payload bytes from the reference WAV as a spectrogram."""

from pathlib import Path

import numpy as np
from scipy.io.wavfile import read

from receive import SYMBOL, decode, read_bits
from transmit import preamble_bits, sample_rate

ROOT = Path(__file__).parent
LEFT, TOP, CELL = 110, 108, 48
HEIGHT = 5  # pixels per 50 Hz
COLORS = ("#1e3662", "#2b6188", "#278eaa", "#43dbcf", "#a3fbe8")


def spectrum(samples, start):
    # One column every 2.5 ms, centered on a 20 ms Hann window.
    width, hop = 160, 20
    centers = start + np.arange(hop // 2, 16 * SYMBOL, hop)
    windows = samples[centers[:, None] + np.arange(width) - width // 2]
    bins = abs(np.fft.rfft(windows * np.hanning(width), axis=1))
    band = bins[:, 16:53].T[::-1]  # 2600 to 800 Hz
    db = 20 * np.log10(np.maximum(band / band.max(), 1e-6))
    return np.digitize(db, [-40, -30, -20, -10, -3])


def traces(levels):
    # Store adjacent pixels of the same intensity as one horizontal stroke.
    paths = [[] for _ in COLORS]
    for row, values in enumerate(levels):
        edges = np.flatnonzero(np.diff(values, prepend=0, append=0))
        for a, b in zip(edges, edges[1:]):
            level = values[a]
            if level:
                x = LEFT + a * 16 * CELL / len(values)
                width = (b - a) * 16 * CELL / len(values)
                paths[level - 1].append(f"M{x:.1f} {TOP + row * HEIGHT}h{width:.1f}")
    for color, path in zip(COLORS, paths):
        yield f'<path stroke="{color}" stroke-width="{HEIGHT}" d="{"".join(path)}"/>'


def plot(samples):
    assert decode(samples) == b"HELLO"
    offset = len(preamble_bits)
    bits = read_bits(samples)[offset:offset + 16]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="360" viewBox="0 0 920 360">',
        '<title>First 800 ms of the HELLO payload</title>',
        '<rect width="920" height="360" rx="18" fill="#0c1529"/>',
        '<g font-family="Arial, sans-serif" text-anchor="middle" fill="#b9c9e6" font-size="17">',
    ]
    for i, byte in enumerate(np.packbits(bits)):
        x = LEFT + i * 8 * CELL
        svg.append(f'<text x="{x + 192}" y="38" font-weight="bold" font-size="24" '
                   f'fill="#f3f7ff">{chr(byte)}  ·  0x{byte:02X}</text>')
        svg.append(f'<path d="M{x + 4} 55h376" stroke="#51668e" stroke-width="2"/>')
    for i, bit in enumerate(bits):
        x = LEFT + i * CELL
        color = "#ffcc83" if bit else "#87efe1"
        svg.append(f'<text x="{x + 24}" y="87" font-size="21" fill="{color}">{bit}</text>')
    for i in range(17):
        x = LEFT + i * CELL
        stroke = "#586c92" if i % 8 == 0 else "#233755"
        svg.append(f'<path d="M{x} 105v190" stroke="{stroke}"/>')
        if i % 4 == 0:
            time = (offset + i) * SYMBOL / sample_rate
            svg.append(f'<text x="{x}" y="330">{time:.1f} s</text>')
    for freq in (2200, 1200):
        y = TOP + (2600 - freq) // 50 * HEIGHT
        svg.append(f'<text x="54" y="{y + 6}">{freq} Hz</text>')
        svg.append(f'<path d="M{LEFT} {y}h768" stroke="#405478" stroke-dasharray="4 5"/>')
    svg.extend(traces(spectrum(samples, offset * SYMBOL)))
    svg.append("</g></svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    rate, pcm = read(ROOT / "examples" / "hello.wav")
    assert rate == sample_rate
    output = ROOT / "docs" / "tones.svg"
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(plot(pcm).encode("utf-8"))
