#!/usr/bin/env python3
"""
Geometry check for the deck.

python-pptx cannot render, so the layout is verified numerically: every shape
must stay inside the canvas, and the pictures must not overlap the text
blocks that sit next to them.
"""

import sys
from pptx import Presentation
from pptx.util import Emu

EMU = 914400
TOL = 0.02  # inches


def rects_overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return (ax < bx + bw - TOL and bx < ax + aw - TOL
            and ay < by + bh - TOL and by < ay + ah - TOL)


def main(path):
    prs = Presentation(path)
    W = prs.slide_width / EMU
    H = prs.slide_height / EMU
    problems = []

    for i, slide in enumerate(prs.slides, 1):
        pics = []
        boxes = []
        for sh in slide.shapes:
            if sh.left is None or sh.top is None:
                continue
            x = sh.left / EMU
            y = sh.top / EMU
            w = (sh.width or 0) / EMU
            h = (sh.height or 0) / EMU

            # the full-bleed background and the footer band are intentional
            if w >= W - 0.01 and h >= H - 0.01:
                continue

            if x < -TOL or y < -TOL or x + w > W + TOL or y + h > H + TOL:
                problems.append(
                    f"[{i:02d}] 越界: {sh.shape_type} at ({x:.2f},{y:.2f}) "
                    f"size {w:.2f}x{h:.2f} (画布 {W:.2f}x{H:.2f})")

            if sh.shape_type == 13:  # picture
                pics.append((x, y, w, h))
            elif sh.has_text_frame and sh.text_frame.text.strip():
                boxes.append((x, y, w, h, sh.text_frame.text.strip()[:40]))

        for p in pics:
            for b in boxes:
                if rects_overlap(p, b[:4]):
                    problems.append(
                        f"[{i:02d}] 图片与文字重叠: pic({p[0]:.2f},{p[1]:.2f},"
                        f"{p[2]:.2f}x{p[3]:.2f}) vs text '{b[4]}'")

    print(f"画布 {W:.3f} x {H:.3f} in，共 {len(prs.slides._sldIdLst)} 页")
    if problems:
        print(f"\n发现 {len(problems)} 处问题：")
        for p in problems:
            print("  " + p)
        return 1
    print("\n几何校验通过：无越界元素，无图片与文字重叠。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "docs/车辆服务技术方案.pptx"))
