#!/usr/bin/env python3
"""
Geometry check for the deck.

python-pptx cannot render, so the layout is verified numerically:

  * every shape must stay inside the canvas;
  * a picture must not overlap a text block;
  * two panels (outlined rectangles) must not overlap each other.

The last rule catches the mistake of a caption or a callout placed on top of
a card, which is invisible in the shape list but wrong on the slide.
"""

import sys
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

EMU = 914400
TOL = 0.02  # inches


def overlap_area(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    w = min(ax + aw, bx + bw) - max(ax, bx)
    h = min(ay + ah, by + bh) - max(ay, by)
    if w <= TOL or h <= TOL:
        return 0.0
    return w * h


def main(path):
    prs = Presentation(path)
    W = prs.slide_width / EMU
    H = prs.slide_height / EMU
    problems = []

    for i, slide in enumerate(prs.slides, 1):
        pics = []
        boxes = []
        panels = []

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

            is_panel = (
                sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE
                and w >= 1.4 and h >= 0.5
                and sh.line.fill.type is not None
                and sh.line.fill.type != 5  # background / no line
            )

            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                pics.append((x, y, w, h))
            elif is_panel:
                panels.append((x, y, w, h))
            elif sh.has_text_frame and sh.text_frame.text.strip():
                boxes.append((x, y, w, h, sh.text_frame.text.strip()[:40]))

        for p in pics:
            for b in boxes:
                if overlap_area(p, b[:4]) > 0:
                    problems.append(
                        f"[{i:02d}] 图片与文字重叠: pic({p[0]:.2f},{p[1]:.2f},"
                        f"{p[2]:.2f}x{p[3]:.2f}) vs text '{b[4]}'")

        for a in range(len(panels)):
            for b in range(a + 1, len(panels)):
                area = overlap_area(panels[a], panels[b])
                if area > 0.02:
                    problems.append(
                        f"[{i:02d}] 面板重叠: ({panels[a][0]:.2f},{panels[a][1]:.2f},"
                        f"{panels[a][2]:.2f}x{panels[a][3]:.2f}) 与 "
                        f"({panels[b][0]:.2f},{panels[b][1]:.2f},"
                        f"{panels[b][2]:.2f}x{panels[b][3]:.2f})")

    print(f"画布 {W:.3f} x {H:.3f} in，共 {len(prs.slides._sldIdLst)} 页")
    if problems:
        print(f"\n发现 {len(problems)} 处问题：")
        for p in problems:
            print("  " + p)
        return 1
    print("\n几何校验通过：无越界元素，无图片/文字重叠，无面板互相重叠。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "docs/车辆服务方案.pptx"))
