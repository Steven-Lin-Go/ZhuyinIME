"""產生 zhuyinime/icon.ico（32x32，藍底白色「ㄓ」字形）。用法：python -m tools.make_icon"""

import os
import struct

SIZE = 32
BG = (0xC0, 0x6A, 0x1E, 0xFF)  # BGRA：藍色
FG = (0xFF, 0xFF, 0xFF, 0xFF)
CLEAR = (0, 0, 0, 0)

# 以 32x32 格子描述的白色筆畫（x0, y0, x1, y1），近似注音符號「ㄓ」
STROKES = [
    (9, 7, 12, 19),    # 左側短豎
    (9, 16, 23, 19),   # 中間橫
    (20, 7, 23, 19),   # 右側短豎
    (14, 3, 17, 28),   # 中央長豎
    (8, 25, 24, 28),   # 底部橫
]


def pixel(x, y):
    r = 5  # 圓角
    cx = min(max(x, r), SIZE - 1 - r)
    cy = min(max(y, r), SIZE - 1 - r)
    if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
        return CLEAR
    if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in STROKES):
        return FG
    return BG


def build():
    rows = []
    for y in range(SIZE - 1, -1, -1):  # BMP 由下往上
        rows.append(b"".join(bytes(pixel(x, y)) for x in range(SIZE)))
    xor = b"".join(rows)
    and_mask = b"\x00" * (SIZE * 4)  # 每列 32 bit，透明度由 alpha 決定
    header = struct.pack("<IiiHHIIiiII", 40, SIZE, SIZE * 2, 1, 32, 0,
                         len(xor) + len(and_mask), 0, 0, 0, 0)
    image = header + xor + and_mask
    return (struct.pack("<HHH", 0, 1, 1)
            + struct.pack("<BBBBHHII", SIZE, SIZE, 0, 0, 1, 32, len(image), 22)
            + image)


if __name__ == "__main__":
    out = os.path.join("zhuyinime", "icon.ico")
    with open(out, "wb") as f:
        f.write(build())
    print(out)
