#!/usr/bin/env python3
"""news-image-20261129: sum up Sunday 29 November 2026 world news in one image.

A newspaper front page drawn as a 1024x1024 PNG using only the Python
standard library. Hand-written PNG encoder (zlib + struct chunks) and a
hand-written 5x7 bitmap font. Fully deterministic: no network, no random
numbers, no timestamps. Two runs produce byte-identical output.

Stories were verified against news first reported on 29 November 2026
(Reuters, BBC, The Hindu, USGS, The Economist).
"""

import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)   # warm newsprint
INK = (18, 18, 18)        # near-black text
RED = (178, 34, 34)       # masthead rule / accents
NAVY = (24, 52, 96)
TEAL = (14, 94, 88)
GOLD = (176, 124, 22)
GREY = (102, 102, 102)
LIGHT = (238, 232, 216)   # panel fill
WHITE = (255, 255, 255)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph is 7 rows; each row is a 5-bit value, bit 4 = leftmost pixel.
# Typed by hand for this entry.
GLYPHS = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": (0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    ";": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x04, 0x08),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04),
    "-": (0x00, 0x00, 0x00, 0x0E, 0x00, 0x00, 0x00),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "%": (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "@": (0x0E, 0x11, 0x11, 0x17, 0x15, 0x10, 0x0E),
    "+": (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    "*": (0x00, 0x04, 0x15, 0x0E, 0x15, 0x04, 0x00),
    "_": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F),
    '"': (0x0A, 0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    "—": (0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00),
}


class Canvas:
    """An RGB pixel buffer with simple drawing helpers."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)
        r, g, b = colour
        for i in range(0, len(self.pixels), 3):
            self.pixels[i] = r
            self.pixels[i + 1] = g
            self.pixels[i + 2] = b

    def set_pixel(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i] = colour[0]
            self.pixels[i + 1] = colour[1]
            self.pixels[i + 2] = colour[2]

    def rect(self, x, y, w, h, colour):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set_pixel(xx, yy, colour)

    def border(self, x, y, w, h, colour, thickness=2):
        self.rect(x, y, w, thickness, colour)
        self.rect(x, y + h - thickness, w, thickness, colour)
        self.rect(x, y, thickness, h, colour)
        self.rect(x + w - thickness, y, thickness, h, colour)

    def text(self, x, y, s, scale, colour):
        """Draw upper-cased text; unknown chars become blanks."""
        cx = x
        for ch in s.upper():
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        for dy in range(scale):
                            for dx in range(scale):
                                self.set_pixel(cx + col * scale + dx,
                                               y + row * scale + dy, colour)
            cx += 6 * scale
        return cx

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def centred(self, y, s, scale, colour, x0=0, x1=None):
        if x1 is None:
            x1 = self.width
        w = self.text_width(s, scale)
        self.text(x0 + (x1 - x0 - w) // 2, y, s, scale, colour)

    def wrap(self, s, scale, max_width):
        """Greedy word wrap; returns a list of lines that fit max_width."""
        words = s.split(" ")
        lines = []
        current = ""
        for word in words:
            trial = word if not current else current + " " + word
            if self.text_width(trial, scale) <= max_width:
                current = trial
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines


# ------------------------------------------------------------------ content
# (kicker, accent colour, headline, body, source)
STORIES = [
    ("EUROPE - POLITICS", NAVY,
     "SPAIN VOTES IN SNAP POLL",
     "38.7 MILLION VOTERS CHOOSE A NEW CONGRESS. 350 SEATS ARE AT "
     "STAKE, 176 FOR A MAJORITY. POLLS OPEN 09:00 TO 20:00 CET.",
     "REUTERS"),
    ("ASIA - POLITICS", TEAL,
     "TAIWAN: KMT WINS THE VOTE",
     "THE OPPOSITION KMT TAKES 11 OF 22 MAYOR AND COUNTY POSTS. THE "
     "NUCLEAR REFERENDUM PASSES, WITH 62 PERCENT VOTING YES.",
     "THE ECONOMIST"),
    ("ASIA - DISASTER", RED,
     "BLAST AT SCHOOL IN KUNAR",
     "AN EXPLOSION AT A MINING-EXPLOSIVES DEPOT BESIDE A SCHOOL IN "
     "ASADABAD KILLS 10 AND WOUNDS 110, MOSTLY CHILDREN.",
     "REUTERS"),
    ("AMERICAS - NATURE", GOLD,
     "QUAKE RATTLES LOS ANGELES",
     "A MAGNITUDE 5.0 EARTHQUAKE STRIKES OFF MANHATTAN BEACH. "
     "TREMORS ARE FELT ACROSS LOS ANGELES. NO MAJOR DAMAGE REPORTED.",
     "USGS"),
    ("SPORT", NAVY,
     "ALCARAZ SENDS SPAIN TO FINAL",
     "SPAIN BEAT GREAT BRITAIN 2-0 IN BOLOGNA. JODAR BEAT NORRIE, "
     "THEN ALCARAZ BEAT FERY 6-2, 6-1 IN THE DAVIS CUP SEMI-FINAL.",
     "THE HINDU"),
    ("ECONOMY", TEAL,
     "RIAL HITS RECORD LOW",
     "IRAN'S CURRENCY NEARS 3,000,000 RIAL PER US DOLLAR, A RECORD "
     "LOW, AS INFLATION BITES AND PRESSURE ON HOUSEHOLDS GROWS.",
     "REUTERS"),
]

FOOTER_ITEMS = [
    "ISRAEL: NETANYAHU OFFERS RIVAL EISENKOT FIRST TURN AS PM IN UNITY TALKS - BBC",
    "MYANMAR: AIRSTRIKES KILL ABOUT 60, WITNESSES SAY, 21 AT A WEDDING - REPORTS",
    "CHESS: GUKESH V SINDAROV GAME 4 DRAWN, SCORES LEVEL AT 2-2 - THE HINDU",
]


def draw_front_page(cv):
    margin = 24
    inner = WIDTH - 2 * margin  # 976

    # ---------------------------------------------------------- masthead
    mast_y, mast_h = margin, 128
    cv.rect(margin, mast_y, inner, mast_h, INK)
    cv.centred(mast_y + 14, "THE WORLD IN ONE PAGE", 2, (200, 200, 200),
               margin, margin + inner)
    cv.centred(mast_y + 44, "SUNDAY, 29 NOVEMBER 2026", 6, WHITE,
               margin, margin + inner)
    cv.rect(margin, mast_y + mast_h - 6, inner, 6, RED)

    # ---------------------------------------------------------- story grid
    grid_y = mast_y + mast_h + 18
    col_w = (inner - 16) // 2          # 480
    row_h = 202
    gap = 14
    for idx, (kicker, accent, headline, body, source) in enumerate(STORIES):
        col = idx % 2
        row = idx // 2
        x = margin + col * (col_w + 16)
        y = grid_y + row * (row_h + gap)
        cv.rect(x, y, col_w, row_h, LIGHT)
        cv.border(x, y, col_w, row_h, INK, 2)
        cv.rect(x + 2, y + 2, col_w - 4, 8, accent)
        # kicker tag
        cv.text(x + 14, y + 22, kicker, 2, accent)
        # headline (wraps to at most two lines)
        head_lines = cv.wrap(headline, 3, col_w - 28)
        hy = y + 48
        for line in head_lines[:2]:
            cv.text(x + 14, hy, line, 3, INK)
            hy += 24
        # body
        body_lines = cv.wrap(body, 2, col_w - 28)
        by = y + 48 + 24 * len(head_lines[:2]) + 8
        for line in body_lines[:4]:
            cv.text(x + 14, by, line, 2, INK)
            by += 17
        # divider rule, then source line at the bottom of the panel
        cv.rect(x + 14, y + row_h - 32, col_w - 28, 2, GREY)
        cv.text(x + 14, y + row_h - 24, "SOURCE: " + source, 2, GREY)

    # ---------------------------------------------------------- footer strip
    foot_y = grid_y + 3 * row_h + 2 * gap + 18
    foot_h = 108
    cv.rect(margin, foot_y, inner, foot_h, INK)
    cv.text(margin + 14, foot_y + 12, "ALSO TODAY", 2, (220, 180, 60))
    fy = foot_y + 36
    for item in FOOTER_ITEMS:
        for line in cv.wrap(item, 2, inner - 28):
            cv.text(margin + 14, fy, line, 2, WHITE)
            fy += 17
        fy += 2

    # ---------------------------------------------------------- credit line
    credit = "SOURCES: REUTERS - BBC - THE HINDU - USGS - THE ECONOMIST"
    cv.centred(foot_y + foot_h + 12, credit, 2, GREY,
               margin, margin + inner)


# -------------------------------------------------------------- PNG writer
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    stride = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)  # filter: none
        start = y * stride
        raw += cv.pixels[start:start + stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    draw_front_page(cv)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, WIDTH, HEIGHT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
