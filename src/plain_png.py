"""Tiny standard-library PNG line charts (fallback when matplotlib is absent).

Grayscale only. Supports what the demo figure needs: framed axes, ticks,
solid, dashed, dash-dot and dotted lines, x / square / triangle markers, a
legend, titles and a rotated y label, drawn with a 3x5 bitmap font.
"""

import struct
import zlib

# 3x5 bitmap font, rows top to bottom, 3 bits per row. Lowercase maps to upper.
_GLYPHS = {
    " ": "000000000000000", ".": "000000000000010", ",": "000000000010100",
    "-": "000000111000000", "(": "010100100100010", ")": "010001001001010",
    ":": "000010000010000", "/": "001001010100100", "?": "111001010000010",
    "%": "101001010100101", "+": "000010111010000",
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111",
    "3": "111001111001111", "4": "101101111001001", "5": "111100111001111",
    "6": "111100111101111", "7": "111001001001001", "8": "111101111101111",
    "9": "111101111001111",
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011",
    "D": "110101101101110", "E": "111100110100111", "F": "111100110100100",
    "G": "011100101101011", "H": "101101111101101", "I": "111010010010111",
    "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
    "M": "101111111101101", "N": "110101101101101", "O": "010101101101010",
    "P": "110101110100100", "Q": "010101101110011", "R": "110101110101101",
    "S": "011100010001110", "T": "111010010010010", "U": "101101101101111",
    "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
    "Y": "101101010010010", "Z": "111001010100111",
}

DASHES = {"solid": None, "dash": (10, 6), "dashdot": (10, 4, 2, 4), "dot": (2, 5)}


def _dash_on(s, pattern):
    """True if arc length s falls on an 'on' segment of the dash pattern."""
    if not pattern:
        return True
    s = s % sum(pattern)
    for i, seg in enumerate(pattern):
        if s < seg:
            return i % 2 == 0
        s -= seg
    return True


def text_width(s, scale=2):
    return (len(s) * 4 - 1) * scale


class Canvas:
    """Grayscale pixel canvas, 0 = black, 255 = white. Drawing keeps the
    darker pixel unless force=True."""

    def __init__(self, width, height):
        self.w, self.h = width, height
        self.px = bytearray(b"\xff" * (width * height))

    def put(self, x, y, g, force=False):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            if force or g < self.px[i]:
                self.px[i] = g

    def block(self, x, y, size, g, force=False):
        x0, y0 = int(round(x)), int(round(y))
        for yy in range(y0, y0 + size):
            for xx in range(x0, x0 + size):
                self.put(xx, yy, g, force)

    def fill_rect(self, x0, y0, x1, y1, g, force=False):
        for yy in range(int(round(y0)), int(round(y1)) + 1):
            for xx in range(int(round(x0)), int(round(x1)) + 1):
                self.put(xx, yy, g, force)

    def line(self, x0, y0, x1, y1, g, width=2, dash=None, phase=0.0):
        """Draw a line; returns the arc length reached (for continuous dashes)."""
        dx, dy = x1 - x0, y1 - y0
        length = (dx * dx + dy * dy) ** 0.5
        n = max(int(length * 2), 1)
        off = (width - 1) / 2.0
        for i in range(n + 1):
            t = i / float(n)
            if _dash_on(phase + t * length, dash):
                self.block(x0 + t * dx - off, y0 + t * dy - off, width, g)
        return phase + length

    def rect(self, x0, y0, x1, y1, g, width=1):
        self.line(x0, y0, x1, y0, g, width)
        self.line(x1, y0, x1, y1, g, width)
        self.line(x1, y1, x0, y1, g, width)
        self.line(x0, y1, x0, y0, g, width)

    def marker(self, x, y, shape, g, r=4):
        if shape == "x":
            self.line(x - r, y - r, x + r, y + r, g)
            self.line(x - r, y + r, x + r, y - r, g)
        elif shape == "s":
            self.fill_rect(x - r, y - r, x + r, y + r, 255, force=True)
            self.rect(x - r, y - r, x + r, y + r, g, width=2)
        elif shape == "^":
            for k in range(2 * r + 1):
                half = k / 2.0
                yy = y - r + k
                self.fill_rect(x - half, yy, x + half, yy, 255, force=True)
            self.line(x, y - r - 1, x - r - 1, y + r, g)
            self.line(x - r - 1, y + r, x + r + 1, y + r, g)
            self.line(x + r + 1, y + r, x, y - r - 1, g)

    def text(self, x, y, s, g=0, scale=2, vertical=False):
        """Draw text with its top-left at (x, y). Vertical text reads bottom to
        top and starts at (x, y), which is its bottom-left corner."""
        for i, ch in enumerate(s.upper()):
            bits = _GLYPHS.get(ch, _GLYPHS["?"])
            for k, bit in enumerate(bits):
                if bit != "1":
                    continue
                r, c = divmod(k, 3)
                u = (i * 4 + c) * scale
                v = r * scale
                if vertical:
                    self.block(x + v, y - u - scale, scale, g)
                else:
                    self.block(x + u, y + v, scale, g)

    def save(self, path):
        w = self.w
        raw = b"".join(b"\x00" + bytes(self.px[y * w:(y + 1) * w])
                       for y in range(self.h))

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", w, self.h, 8, 0, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)


def line_chart(cv, box, xlim, ylim, xticks, yticks, series, title, xlabel,
               ylabel, legend_loc="upper right", scale=2):
    """Draw one framed line chart into box = (left, top, right, bottom).

    Each series is a dict with keys x, y, gray (0-255), line (solid, dash,
    dashdot, dot or none), marker (x, s, ^ or None) and label.
    """
    left, top, right, bottom = box

    def X(v):
        return left + (v - xlim[0]) / float(xlim[1] - xlim[0]) * (right - left)

    def Y(v):
        return bottom - (v - ylim[0]) / float(ylim[1] - ylim[0]) * (bottom - top)

    ch = 5 * scale
    cv.rect(left, top, right, bottom, 0)
    for t in xticks:
        x = X(t)
        cv.line(x, bottom, x, bottom + 5, 0, width=1)
        lab = "%g" % t
        cv.text(x - text_width(lab, scale) / 2.0, bottom + 9, lab, scale=scale)
    for t in yticks:
        y = Y(t)
        cv.line(left - 5, y, left, y, 0, width=1)
        lab = "%g" % t
        cv.text(left - 9 - text_width(lab, scale), y - ch / 2.0, lab, scale=scale)
    cx = (left + right) / 2.0
    cy = (top + bottom) / 2.0
    cv.text(cx - text_width(title, scale) / 2.0, top - ch - 10, title, scale=scale)
    cv.text(cx - text_width(xlabel, scale) / 2.0, bottom + 18 + ch, xlabel,
            scale=scale)
    cv.text(left - 45 - ch, cy + text_width(ylabel, scale) / 2.0, ylabel,
            scale=scale, vertical=True)

    for s in series:
        pts = [(X(a), Y(b)) for a, b in zip(s["x"], s["y"])]
        style = s.get("line", "solid")
        if style != "none":
            phase = 0.0
            for (a, b), (c, d) in zip(pts, pts[1:]):
                phase = cv.line(a, b, c, d, s["gray"], 2, DASHES[style], phase)
        if s.get("marker"):
            for a, b in pts:
                cv.marker(a, b, s["marker"], s["gray"])

    row = ch + 8
    lw = max(text_width(s["label"], scale) for s in series) + 48
    lh = len(series) * row + 8
    lx = left + 8 if legend_loc == "upper left" else right - 8 - lw
    ly = top + 8
    cv.fill_rect(lx, ly, lx + lw, ly + lh, 255, force=True)
    cv.rect(lx, ly, lx + lw, ly + lh, 160)
    for k, s in enumerate(series):
        yy = ly + 4 + k * row + row / 2.0
        style = s.get("line", "solid")
        if style != "none":
            cv.line(lx + 6, yy, lx + 34, yy, s["gray"], 2, DASHES[style])
        if s.get("marker"):
            cv.marker(lx + 20, yy, s["marker"], s["gray"])
        cv.text(lx + 42, yy - ch / 2.0, s["label"], scale=scale)
