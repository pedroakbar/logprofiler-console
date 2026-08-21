"""Gera o icone do app (PNG 1024) sem dependencias externas."""
import struct
import sys
import zlib

SIZE = 1024
BG = (28, 32, 36)
BARS = [((90, 162, 240), 0.62), ((92, 211, 155), 0.44), ((255, 129, 137), 0.74),
        ((164, 173, 183), 0.36), ((90, 162, 240), 0.52)]


def rounded(x, y, w, h, r):
    if x < r and y < r:
        return (x - r) ** 2 + (y - r) ** 2 <= r * r
    if x < r and y > h - r - 1:
        return (x - r) ** 2 + (y - (h - r - 1)) ** 2 <= r * r
    if x > w - r - 1 and y < r:
        return (x - (w - r - 1)) ** 2 + (y - r) ** 2 <= r * r
    if x > w - r - 1 and y > h - r - 1:
        return (x - (w - r - 1)) ** 2 + (y - (h - r - 1)) ** 2 <= r * r
    return True


def build():
    radius = int(SIZE * 0.22)
    pad = int(SIZE * 0.16)
    bar_h = int(SIZE * 0.062)
    gap = int(SIZE * 0.055)
    top = int(SIZE * 0.235)
    usable = SIZE - pad * 2

    rows = []
    for y in range(SIZE):
        row = bytearray()
        for x in range(SIZE):
            if not rounded(x, y, SIZE, SIZE, radius):
                row += bytes((0, 0, 0, 0))
                continue
            color = BG
            for i, (rgb, frac) in enumerate(BARS):
                by = top + i * (bar_h + gap)
                if by <= y < by + bar_h and pad <= x < pad + int(usable * frac):
                    color = rgb
                    break
            row += bytes(color) + b"\xff"
        rows.append(bytes(row))
    return rows


def write_png(rows, path):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    write_png(build(), sys.argv[1])
    print(sys.argv[1])
