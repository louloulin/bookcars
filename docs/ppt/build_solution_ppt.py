#!/usr/bin/env python3
"""
Build the vehicle service solution deck.

This deck presents the inbound tour chauffeur business solution: who it
serves, what problem it removes, the services on offer, the end-to-end
customer journey, how the fleet and the drivers are organised, how the
dispatch and the fulfilment work, the service guarantees, the commercial
model, the enabling capabilities, the rollout and the value.

It deliberately stays at the level of the offer and the operation: the
implementation detail belongs to the engineering documentation.
"""

import os
import tempfile
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOTS = os.path.join(ROOT, "docs", "ui-preview")
OUT = os.path.join(ROOT, "docs", "车辆服务方案.pptx")

# --- brand -----------------------------------------------------------------
BRAND = RGBColor(0x21, 0x4C, 0x3C)
BRAND_DARK = RGBColor(0x17, 0x3D, 0x30)
BRAND_LIGHT = RGBColor(0xEA, 0xF3, 0xE7)
ACCENT = RGBColor(0x2F, 0x6B, 0x4F)
INK = RGBColor(0x19, 0x33, 0x29)
INK_SOFT = RGBColor(0x4D, 0x60, 0x57)
INK_MUTED = RGBColor(0x7B, 0x8D, 0x84)
LINE = RGBColor(0xE2, 0xE9, 0xDF)
CANVAS = RGBColor(0xF8, 0xF8, 0xF3)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
WARNING = RGBColor(0xB4, 0x76, 0x1C)
DANGER = RGBColor(0xC0, 0x39, 0x2B)
SUCCESS = RGBColor(0x1F, 0x92, 0x01)

FONT = "PingFang SC"
MONO = "Menlo"

W = Inches(13.333)
H = Inches(7.5)

prs = Presentation()
prs.slide_width = W
prs.slide_height = H
BLANK = prs.slide_layouts[6]


# --- helpers ---------------------------------------------------------------
def add_slide(bg=WHITE):
    slide = prs.slides.add_slide(BLANK)
    rect(slide, 0, 0, W, H, bg)
    return slide


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    sh = slide.shapes.add_shape(shape, int(x), int(y), int(w), int(h))
    sh.shadow.inherit = False
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(1)
    sh.text_frame.word_wrap = True
    return sh


def text(slide, x, y, w, h, runs, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT,
         font=FONT, spacing=1.0, anchor=MSO_ANCHOR.TOP, space_after=0):
    tb = slide.shapes.add_textbox(int(x), int(y), int(w), int(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    paras = runs if isinstance(runs, list) else [runs]

    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        if space_after:
            p.space_after = Pt(space_after)

        pieces = para if isinstance(para, list) else [(para, {})]
        for t, ov in pieces:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = ov.get("font", font)
            f.size = Pt(ov.get("size", size))
            f.bold = ov.get("bold", bold)
            f.color.rgb = ov.get("color", color)

    return tb


def header(slide, eyebrow, title, sub=None):
    rect(slide, 0, 0, W, Inches(1.28), BRAND_DARK)
    text(slide, Inches(0.62), Inches(0.24), Inches(11), Inches(0.3),
         eyebrow.upper(), size=11, color=RGBColor(0xA9, 0xC6, 0xB4), bold=True)
    text(slide, Inches(0.62), Inches(0.52), Inches(11.5), Inches(0.5),
         title, size=27, color=WHITE, bold=True)
    if sub:
        text(slide, Inches(0.62), Inches(1.46), Inches(12.1), Inches(0.4),
             sub, size=13, color=INK_SOFT)


def footer(slide, n):
    rect(slide, 0, H - Inches(0.42), W, Inches(0.42), CANVAS)
    rect(slide, 0, H - Inches(0.44), W, Inches(0.02), LINE)
    text(slide, Inches(0.62), H - Inches(0.33), Inches(9), Inches(0.25),
         "入境游包车 · 车辆服务方案", size=9.5, color=INK_MUTED)
    text(slide, W - Inches(1.4), H - Inches(0.33), Inches(0.8), Inches(0.25),
         f"{n:02d}", size=9.5, color=INK_MUTED, align=PP_ALIGN.RIGHT)


def card(slide, x, y, w, h, title=None, body=None, accent=BRAND, tsize=14, bsize=11.5,
         fill=WHITE, line=LINE):
    rect(slide, x, y, w, h, fill, line)
    rect(slide, x, y, Inches(0.055), h, accent)
    cy = y + Inches(0.18)
    if title:
        text(slide, x + Inches(0.26), cy, w - Inches(0.46), Inches(0.3),
             title, size=tsize, color=INK, bold=True)
        cy += Inches(0.34)
    if body:
        text(slide, x + Inches(0.26), cy, w - Inches(0.46), h - (cy - y) - Inches(0.12),
             body, size=bsize, color=INK_SOFT, spacing=1.32)


def bullet_list(items, size=12.5, gap=6):
    out = []
    for it in items:
        out.append([("•  ", {"color": ACCENT, "bold": True}), (it, {})])
    return out


_TMP = tempfile.mkdtemp(prefix="ppt-shots-")


def shot(slide, name, x, y, w, caption=None, cap_h=Inches(0.34), max_h=None, crop=None):
    """Insert a screenshot. The gallery stores WebP, which PowerPoint cannot
    read, so the picture is converted to PNG in a temporary directory.

    `max_h` caps the height: the picture keeps its ratio and is scaled down
    when the width alone would overflow the slide.
    `crop` is a (top, bottom) pixel band, used to turn a page screenshot
    into a banner."""
    src = os.path.join(SHOTS, name + ".webp")
    if not os.path.exists(src):
        src = os.path.join(SHOTS, name + ".png")
    if not os.path.exists(src):
        return None

    path = src
    if src.endswith(".webp") or crop:
        path = os.path.join(_TMP, name + ".png")
        with Image.open(src) as im:
            im = im.convert("RGB")
            if crop:
                im = im.crop((0, crop[0], im.width, crop[1]))
            im.save(path, "PNG", optimize=True)

    with Image.open(path) as im:
        ratio = im.height / im.width

    width = w
    if max_h is not None and width * ratio > max_h:
        width = max_h / ratio

    pic = slide.shapes.add_picture(path, int(x), int(y), width=int(width))
    rect(slide, x, y, pic.width, pic.height, None, LINE)
    if caption:
        text(slide, x, y + pic.height + Inches(0.07), w, cap_h,
             caption, size=10, color=INK_MUTED)
    return pic


def table(slide, x, y, w, h, headers, rows, col_widths=None, fsize=10.5,
          head_fs=10.5, row_colors=None):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), int(x), int(y), int(w), int(h))
    tbl = shape.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Emu(int(w * cw / total))

    for c, head in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.text = ""
        cell.fill.solid()
        cell.fill.fore_color.rgb = BRAND
        cell.margin_left = cell.margin_right = Inches(0.08)
        cell.margin_top = cell.margin_bottom = Inches(0.03)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = head
        r.font.size = Pt(head_fs)
        r.font.bold = True
        r.font.color.rgb = WHITE
        r.font.name = FONT

    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri + 1, ci)
            cell.text = ""
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if ri % 2 == 0 else CANVAS
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(fsize)
            r.font.name = FONT
            if row_colors and row_colors[ri]:
                r.font.color.rgb = row_colors[ri]
                r.font.bold = True
            else:
                r.font.color.rgb = INK_SOFT
    return tbl


def chip(slide, x, y, w, h, label, fill=BRAND_LIGHT, color=BRAND, size=10.5, bold=True):
    sh = rect(slide, x, y, w, h, fill, None, MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = FONT
    return sh


def arrow(slide, x, y, w, h, color=INK_MUTED):
    return rect(slide, x, y, w, h, color, None, MSO_SHAPE.RIGHT_ARROW)


N = 0


def nxt():
    global N
    N += 1
    return N


# --- 1. cover --------------------------------------------------------------
s = add_slide(BRAND_DARK)
rect(s, 0, 0, Inches(4.6), H, BRAND)
text(s, Inches(0.9), Inches(1.42), Inches(3.3), Inches(0.3),
     "SOLUTION", size=11.5, color=RGBColor(0x9C, 0xC0, 0xAD), bold=True)
text(s, Inches(0.9), Inches(1.86), Inches(3.4), Inches(2.4),
     ["入境游包车", "车辆服务方案"], size=37, color=WHITE, bold=True, spacing=1.14)
rect(s, Inches(0.9), Inches(4.32), Inches(1.25), Inches(0.035), RGBColor(0x7F, 0xA8, 0x92))
text(s, Inches(0.9), Inches(4.62), Inches(3.4), Inches(1.3),
     ["把「车、司机、行程」组织成", "一条可调度、可核算、可交付的服务线"],
     size=13, color=RGBColor(0xC3, 0xD6, 0xC8), spacing=1.55)
rect(s, Inches(0.9), Inches(6.05), Inches(2.9), Inches(0.02), RGBColor(0x2E, 0x5E, 0x4B))
text(s, Inches(0.9), Inches(6.22), Inches(3.4), Inches(0.7),
     ["内部运行 · 不对外运营", "面向来华游客的带司机包车业务"],
     size=10, color=RGBColor(0x8F, 0xAA, 0x9C), spacing=1.45)

text(s, Inches(5.35), Inches(1.62), Inches(7.4), Inches(0.4),
     "一个覆盖预订、派车、履约、结算的完整闭环", size=15, color=RGBColor(0xA9, 0xC6, 0xB4))
for i, (t, d) in enumerate([
    ("供给侧", "车辆与司机统一建档，按车型、城市、语言匹配"),
    ("运营侧", "调度看板派车，全流程节点可见、可追责"),
    ("商业侧", "按包车服务类型计价，成本可核算、可对账"),
]):
    text(s, Inches(5.35), Inches(2.16 + i * 0.42), Inches(7.4), Inches(0.36),
         [[(t + "　", {"bold": True, "color": WHITE}),
           (d, {"color": RGBColor(0xC3, 0xD6, 0xC8)})]], size=12.5)

steps = [("预订", 5.35), ("派车", 6.55), ("接驾", 7.75), ("游览", 8.95), ("送返", 10.15), ("结算", 11.35)]
for label, cx in steps:
    chip(s, Inches(cx), Inches(3.66), Inches(1.05), Inches(0.36), label,
         fill=RGBColor(0x2E, 0x5E, 0x4B), color=WHITE, size=11)
for cx in [6.45, 7.65, 8.85, 10.05, 11.25]:
    arrow(s, Inches(cx), Inches(3.76), Inches(0.16), Inches(0.16), RGBColor(0x5E, 0x8A, 0x74))

shot(s, "zh-dispatch-board", Inches(5.35), Inches(4.3), Inches(7.35),
     max_h=Inches(2.02), crop=(52, 322))
text(s, Inches(5.35), Inches(6.44), Inches(7.35), Inches(0.3),
     "派车调度看板实拍：报表概况、待派车列表与包车服务类型", size=10, color=RGBColor(0x8F, 0xAA, 0x9C))
nxt()


# --- 2. challenge ----------------------------------------------------------
s = add_slide()
header(s, "01 · 客户与挑战", "入境游客的用车现状",
       "带司机包车的需求真实存在，但服务过程高度依赖人工协调")

card(s, Inches(0.62), Inches(2.0), Inches(3.9), Inches(2.35), "需求要得散",
     bullet_list([
         "游客要的是「一段确定的行程」，而不是一台待租的车",
         "接机、整日游览、多日跨城，需求形态各不相同",
         "人数、行李、儿童座椅等要求常在临近出发时才提出",
     ]), accent=DANGER)
card(s, Inches(4.72), Inches(2.0), Inches(3.9), Inches(2.35), "供给要得准",
     bullet_list([
         "车和司机是两件事：会开商务车的不等于会说外语",
         "同一时段一辆车只能服务一个行程",
         "司机的服务城市、语言与口碑差异极大",
     ]), accent=DANGER)
card(s, Inches(8.82), Inches(2.0), Inches(3.9), Inches(2.35), "过程看不清",
     bullet_list([
         "行程靠电话与表格流转，交接节点无人留痕",
         "司机与游客往往到出发当天才确认细节",
         "费用口径不一，事后对账与成本核算困难",
     ]), accent=DANGER)

rect(s, Inches(0.62), Inches(4.62), Inches(12.1), Inches(1.75), BRAND_LIGHT)
text(s, Inches(1.0), Inches(4.92), Inches(11.4), Inches(0.4),
     "方案要回答的三个问题", size=15, color=BRAND, bold=True)
for i, (t, d) in enumerate([
    ("如何把车与司机组织成可调度的运力",
     "为每位司机建立可服务车型、城市与语言档案，调度按能力匹配"),
    ("如何让每一段行程都可跟踪",
     "从派车到结算的每个节点都在系统内推进并留痕"),
    ("如何让每笔生意算得清",
     "按服务类型计价，成本、里程与对账口径统一"),
]):
    x = Inches(1.0 + i * 4.0)
    text(s, x, Inches(5.42), Inches(3.7), Inches(0.3),
         f"0{i+1}", size=11, color=ACCENT, bold=True, font=MONO)
    text(s, x, Inches(5.68), Inches(3.7), Inches(0.3),
         t, size=13, color=INK, bold=True)
    text(s, x, Inches(5.98), Inches(3.7), Inches(0.3),
         d, size=10.5, color=INK_SOFT)
footer(s, nxt())


# --- 3. solution overview --------------------------------------------------
s = add_slide()
header(s, "02 · 方案总览", "方案总览",
       "一条业务闭环，三个支撑面")

text(s, Inches(0.62), Inches(1.98), Inches(12.1), Inches(0.4),
     [[("把一辆车、一位司机、一段行程，组织成一条可调度、可核算、可交付的服务线。",
        {"size": 16, "bold": True, "color": INK})]])

steps = [("① 预订", "选服务类型\n与车辆"), ("② 派车", "按能力\n匹配司机"),
         ("③ 接驾", "司机确认\n并到达"), ("④ 履约", "行程执行\n记录里程"),
         ("⑤ 送返", "按计划\n完成行程"), ("⑥ 结算", "生成账单\n与报表")]
x = Inches(0.62)
for i, (t, d) in enumerate(steps):
    rect(s, x, Inches(2.62), Inches(1.83), Inches(1.12), WHITE, LINE)
    rect(s, x, Inches(2.62), Inches(1.83), Inches(0.045), ACCENT if i not in (0, 5) else BRAND)
    text(s, x + Inches(0.16), Inches(2.78), Inches(1.5), Inches(0.28),
         t, size=12.5, color=INK, bold=True)
    text(s, x + Inches(0.16), Inches(3.08), Inches(1.55), Inches(0.55),
         d, size=10, color=INK_SOFT, spacing=1.2)
    if i < len(steps) - 1:
        arrow(s, x + Inches(1.85), Inches(3.06), Inches(0.16), Inches(0.16), INK_MUTED)
    x += Inches(2.03)

text(s, Inches(0.62), Inches(4.06), Inches(12.1), Inches(0.3),
     "三个支撑面", size=14, color=INK, bold=True)
pillars = [
    ("供给", "车辆台账 + 司机档案", "每位司机记录可服务车型、覆盖城市、语言能力、评分与费率，形成可匹配的运力池。", BRAND),
    ("调度", "看板派车 + 状态推进", "调度员在看板上一眼看清谁合适、哪台车空闲，每个节点有序推进、不可跳步。", ACCENT),
    ("经营", "按服务计价 + 成本报表", "接送机、小时、日包、多日、游览各按口径计价，里程与费用逐笔可查。", SUCCESS),
]
x = Inches(0.62)
for name, sub, body, accent in pillars:
    card(s, x, Inches(4.44), Inches(3.9), Inches(2.0), name,
         [[(sub, {"bold": True, "color": INK, "size": 12.5})],
          [(body, {"size": 11, "color": INK_SOFT})]], accent=accent, tsize=14)
    x += Inches(4.1)
footer(s, nxt())


# --- 4. product line -------------------------------------------------------
s = add_slide()
header(s, "03 · 服务产品线", "五种包车服务",
       "覆盖入境游客从接机到跨城的主要用车场景")

services = [
    ("接送机", "机场 / 火车站 ⇄ 酒店", "按固定行程计价，含等待与行李协助", BRAND),
    ("小时包车", "按小时连续用车", "适合市内半日与一日游览，小时向上取整", ACCENT),
    ("日包车", "整日随行", "一车一日，行程由游客决定", ACCENT),
    ("多日包车", "连续多天跨城", "适合长三角、珠三角等跨城行程", ACCENT),
    ("包车游览", "固定景点线路", "含司机讲解与时间安排", SUCCESS),
]
x = Inches(0.62)
for name, scene, desc, accent in services:
    rect(s, x, Inches(2.0), Inches(2.32), Inches(1.72), WHITE, LINE)
    rect(s, x, Inches(2.0), Inches(2.32), Inches(0.05), accent)
    text(s, x + Inches(0.2), Inches(2.2), Inches(1.95), Inches(0.3),
         name, size=13.5, color=INK, bold=True)
    text(s, x + Inches(0.2), Inches(2.54), Inches(1.95), Inches(0.3),
         scene, size=10, color=accent)
    text(s, x + Inches(0.2), Inches(2.86), Inches(1.95), Inches(0.7),
         desc, size=10, color=INK_SOFT, spacing=1.25)
    x += Inches(2.42)

text(s, Inches(0.62), Inches(3.86), Inches(12.1), Inches(0.3),
     "每笔订单都带齐随车需求，出发前就一目了然", size=14, color=INK, bold=True)
needs = [("乘客人数", "按实际人数匹配车型与座位"), ("行李件数", "大件行李影响车型选择"),
         ("儿童座椅", "有婴幼儿时提前预留"), ("特殊备注", "语言讲解、就医、购物等安排")]
for i, (name, desc) in enumerate(needs):
    y = Inches(4.26 + i * 0.66)
    rect(s, Inches(5.1), y, Inches(3.4), Inches(0.58), WHITE, LINE)
    rect(s, Inches(5.1), y, Inches(0.05), Inches(0.58), ACCENT)
    text(s, Inches(5.32), y + Inches(0.15), Inches(1.05), Inches(0.28),
         name, size=11.5, color=INK, bold=True)
    text(s, Inches(6.42), y + Inches(0.17), Inches(2.0), Inches(0.28),
         desc, size=10, color=INK_SOFT)

shot(s, "zh-request-charter", Inches(0.62), Inches(4.26), Inches(4.2),
     "下单页实拍：服务类型、车辆与随车需求", max_h=Inches(2.5))
card(s, Inches(8.78), Inches(4.26), Inches(3.94), Inches(2.5), "为什么这样设计",
     "把「游客临时想起的需求」前置到下单环节，避免到了上车点才发现座位不够、"
     "行李放不下，或者没有会讲中文的司机。\n\n"
     "需求在派车时一并交给司机，司机到车前就知道该开什么车、接几个人。",
     accent=ACCENT, bsize=11)
footer(s, nxt())


# --- 5. customer journey ---------------------------------------------------
s = add_slide()
header(s, "04 · 客户旅程", "游客视角的一段行程",
       "从提出用车需求到完成送返，每一步都有确定的交代")

journey = [
    ("提出需求", "说明人数、行李、行程范围与日期", "订单进入待派车池"),
    ("确认方案", "调度按能力匹配司机并指派", "司机与车辆信息同步至订单"),
    ("接驾当天", "司机确认接单并按导航到达", "到达时间与位置可查"),
    ("行程进行", "司机按行程执行并记录里程", "里程与用时留痕"),
    ("完成送返", "按约定送至目的地或返程点", "生成费用与结算记录"),
]
y = Inches(2.05)
for i, (t, d, r) in enumerate(journey):
    rect(s, Inches(0.62), y, Inches(6.55), Inches(0.78), WHITE, LINE)
    rect(s, Inches(0.62), y, Inches(0.05), Inches(0.78), ACCENT if i not in (0, 4) else BRAND)
    text(s, Inches(0.86), y + Inches(0.12), Inches(0.42), Inches(0.3),
         f"0{i+1}", size=12, color=ACCENT, bold=True, font=MONO)
    text(s, Inches(1.32), y + Inches(0.1), Inches(1.7), Inches(0.28),
         t, size=12.5, color=INK, bold=True)
    text(s, Inches(1.32), y + Inches(0.4), Inches(2.5), Inches(0.3),
         d, size=10, color=INK_SOFT)
    text(s, Inches(3.95), y + Inches(0.24), Inches(3.1), Inches(0.3),
         r, size=10.5, color=INK_MUTED, align=PP_ALIGN.RIGHT)
    y += Inches(0.88)

text(s, Inches(7.55), Inches(2.05), Inches(5.17), Inches(0.3),
     "行程透明度的三个来源", size=14, color=INK, bold=True)
text(s, Inches(7.55), Inches(2.44), Inches(5.17), Inches(1.6),
     bullet_list([
         "每个节点都有明确的负责人与时间，记录不可跳过",
         "司机实时位置按需上报，行程中可见预计到达",
         "客服与门店可随时查到订单当前停在哪一步",
     ]), size=11.5, color=INK_SOFT, spacing=1.32)

shot(s, "zh-dispatch-board", Inches(7.55), Inches(4.2), Inches(5.17),
     "看板实拍：全部行程与推进状态一览", max_h=Inches(2.35))
footer(s, nxt())


# --- 6. fleet & drivers ----------------------------------------------------
s = add_slide()
header(s, "05 · 供给与运力", "把车和司机组织成可调度的运力",
       "供给不再是「某台车」，而是「某个能胜任这趟行程的司机 + 车」")

shot(s, "zh-driver-profiles", Inches(0.62), Inches(2.0), Inches(6.35),
     "司机档案实拍：驾照、语言、可服务车型、覆盖城市、评分与费率", max_h=Inches(3.15))

text(s, Inches(7.3), Inches(2.0), Inches(5.42), Inches(0.3),
     "每位司机的档案回答四个问题", size=14, color=INK, bold=True)
dims = [
    ("能开什么车", "可服务的车型范围", "避免派出与订单不匹配的车型"),
    ("覆盖哪些城市", "常跑的城市与线路", "跨城行程优先派熟悉当地的司机"),
    ("会什么语言", "沟通语言", "按游客语言匹配讲解与沟通"),
    ("口碑如何", "评分与在岗状态", "休息中的司机不进入派车候选"),
]
y = Inches(2.4)
for name, what, why in dims:
    rect(s, Inches(7.3), y, Inches(5.42), Inches(0.86), WHITE, LINE)
    rect(s, Inches(7.3), y, Inches(0.05), Inches(0.86), ACCENT)
    text(s, Inches(7.54), y + Inches(0.1), Inches(2.1), Inches(0.28),
         name, size=12, color=INK, bold=True)
    text(s, Inches(9.6), y + Inches(0.1), Inches(3.0), Inches(0.28),
         what, size=10.5, color=ACCENT)
    text(s, Inches(7.54), y + Inches(0.44), Inches(5.0), Inches(0.3),
         why, size=10, color=INK_SOFT)
    y += Inches(0.92)

card(s, Inches(0.62), Inches(5.72), Inches(6.35), Inches(1.1), "派车时的自动把关",
     "派出前系统会逐项核对：司机是否在岗、是否能服务这台车的车型、该时段是否已被占用。"
     "任何一项不满足都直接拦截，让调度员不会派出错单。", accent=SUCCESS, bsize=11)
footer(s, nxt())


# --- 7. dispatch -----------------------------------------------------------
s = add_slide()
header(s, "06 · 调度", "调度员的一天",
       "一块看板覆盖待派、进行中与已完成的全部行程")

shot(s, "zh-dispatch-board", Inches(0.62), Inches(2.0), Inches(7.3),
     "派车看板实拍：待派车列表、服务类型徽章与随车需求", max_h=Inches(3.3))

text(s, Inches(8.25), Inches(2.0), Inches(4.47), Inches(0.3),
     "看板解决的四个问题", size=14, color=INK, bold=True)
text(s, Inches(8.25), Inches(2.4), Inches(4.47), Inches(2.6),
     bullet_list([
         "哪几单还缺司机，按时间先后排好",
         "这单要什么车、几个人、几个箱子",
         "候选司机里谁的语言与车型最合适",
         "进行中的行程现在到哪一步了",
     ]), size=11.5, color=INK_SOFT, spacing=1.3)

card(s, Inches(8.25), Inches(4.72), Inches(4.47), Inches(1.05), "留痕",
     "每一次派车、每一次推进都记录操作人与时间，事后可回溯。",
     accent=BRAND, bsize=11)
card(s, Inches(8.25), Inches(5.9), Inches(4.47), Inches(0.9), "冲突拦截",
     "同一车辆或司机在同一时段不会被重复派出。", accent=WARNING, bsize=11)
footer(s, nxt())


# --- 8. driver fulfilment --------------------------------------------------
s = add_slide()
header(s, "07 · 司机履约", "司机端",
       "司机只做三件事：接单、按行程开车、如实记录")

shot(s, "zh-my-trips", Inches(0.62), Inches(2.0), Inches(6.35),
     "司机端实拍：行程卡显示服务类型与随车需求", max_h=Inches(3.1))

text(s, Inches(7.3), Inches(2.0), Inches(5.42), Inches(0.3),
     "司机的操作只有四步", size=14, color=INK, bold=True)
actions = [
    ("接受任务", "确认这单我来跑"),
    ("到达上车点", "到达后可让乘客上车"),
    ("开始行程", "正式进入行程，开始记录里程"),
    ("完成行程", "录入结束里程，系统据此出账"),
]
y = Inches(2.42)
for i, (t, d) in enumerate(actions):
    rect(s, Inches(7.3), y, Inches(5.42), Inches(0.74), WHITE, LINE)
    rect(s, Inches(7.3), y, Inches(0.05), Inches(0.74), ACCENT)
    text(s, Inches(7.54), y + Inches(0.13), Inches(0.42), Inches(0.3),
         f"0{i+1}", size=11.5, color=ACCENT, bold=True, font=MONO)
    text(s, Inches(8.0), y + Inches(0.09), Inches(2.0), Inches(0.28),
         t, size=12, color=INK, bold=True)
    text(s, Inches(8.0), y + Inches(0.39), Inches(4.5), Inches(0.28),
         d, size=10, color=INK_SOFT)
    y += Inches(0.84)

card(s, Inches(7.3), Inches(5.92), Inches(5.42), Inches(0.88), "移动端可用",
     "司机用手机即可接单、定位与报里程，不必回到办公室。", accent=BRAND, bsize=11)
footer(s, nxt())


# --- 9. guarantees ---------------------------------------------------------
s = add_slide()
header(s, "08 · 服务保障", "让客人放心、让公司放心",
       "包车业务的风险集中在证件、合同、费用与行程安全四个方面")

items = [
    ("证件合规", "司机证件与车辆证件在档案中留存并可核验，证件文件不公开暴露。", DANGER),
    ("合同有据", "按订单生成中文合同，包含双方、车辆、行程与费用，可打印留存。", BRAND),
    ("发票可开", "已结算订单支持客户申请发票，由门店登记后客户可查。", BRAND),
    ("费用清楚", "按服务类型计价，明细逐项列出，不做模糊打包。", SUCCESS),
    ("位置留痕", "司机位置按需上报，行程节点与里程可回溯。", ACCENT),
    ("通知到位", "派车、到达、逾期的提醒自动触发，司机与门店都收到。", ACCENT),
]
for i, (t, d, accent) in enumerate(items):
    x = Inches(0.62 + (i % 3) * 4.1)
    y = Inches(2.0 + (i // 3) * 1.52)
    card(s, x, y, Inches(3.9), Inches(1.38), t, d, accent=accent, bsize=11)

shot(s, "zh-contract", Inches(0.62), Inches(5.12), Inches(4.3),
     "合同实拍：租赁双方、车辆与取还车安排", max_h=Inches(1.5), crop=(200, 700))
shot(s, "zh-invoice-admin", Inches(5.1), Inches(5.12), Inches(3.4),
     "发票登记实拍：抬头、税号与发票号码", max_h=Inches(1.5))
card(s, Inches(8.78), Inches(5.12), Inches(3.94), Inches(1.5), "口径",
     "保障能力不做对外承诺，只作为内部交付标准逐项落实。\n\n"
     "合同与发票在订单完成后即可生成与登记，不需要额外的人工整理。",
     accent=INK_MUTED, bsize=10.5)
footer(s, nxt())


# --- 10. commercial --------------------------------------------------------
s = add_slide()
header(s, "09 · 商务与结算", "怎么算、怎么对账",
       "内部运行，只记账不实收；先把口径理顺，再谈规模化")

text(s, Inches(0.62), Inches(1.98), Inches(6.0), Inches(0.3),
     "计价口径", size=14, color=INK, bold=True)
table(s, Inches(0.62), Inches(2.36), Inches(6.0), Inches(1.9),
      ["服务类型", "计费口径"],
      [
          ["小时包车 / 包车游览", "车辆时租 + 司机时薪，按小时向上取整"],
          ["日包车 / 多日包车", "车辆日租 + 司机日薪，按天向上取整"],
          ["接送机", "固定一次计价"],
          ["通用附加", "超时服务费、超里程费按配置叠加"],
      ],
      col_widths=[2.3, 4.4], fsize=10.5)

text(s, Inches(6.92), Inches(1.98), Inches(5.8), Inches(0.3),
     "结算与报表维度", size=14, color=INK, bold=True)
text(s, Inches(6.92), Inches(2.36), Inches(5.8), Inches(1.9),
     bullet_list([
         "每笔行程留存里程、费用与明细，可逐笔核对",
         "报表按车、按司机、按状态分组统计用车量与成本",
         "营收口径只认实际发生额，未付款订单不计入",
     ]), size=11.5, color=INK_SOFT, spacing=1.32)

shot(s, "zh-dashboard", Inches(0.62), Inches(4.62), Inches(6.0),
     "运营看板实拍：订单、营收与车队概览", max_h=Inches(2.15))
card(s, Inches(6.92), Inches(4.62), Inches(5.8), Inches(2.15), "与对外平台的区别",
     bullet_list([
         "不接公开下单，不做即时动态定价",
         "不做在线收款与抽成结算，业务内部记账",
         "费用口径服务于成本核算与对账，而非收款",
     ]), accent=WARNING, bsize=11)
footer(s, nxt())


# --- 11. capabilities ------------------------------------------------------
s = add_slide()
header(s, "10 · 能力底座", "支撑这套方案的几项基础能力",
       "已具备，可直接用于包车业务")

caps = [
    ("多语言", "中英日法德西意葡八种语言，游客端与运营端各按自己的语言呈现。", BRAND),
    ("境内外支付", "在线收款与到店后付并存，按业务形态自由选择。", ACCENT),
    ("地图与定位", "地理编码、路线与时长查询，司机位置可查、预计到达可见。", ACCENT),
    ("提醒与消息", "派车、到达、逾期等关键节点自动提醒，司机与门店同步收到。", ACCENT),
    ("车辆排程", "既有车辆时间轴排程直接复用，一眼看清每台车的占用。", SUCCESS),
    ("内部形态收敛", "可按需隐藏对外入口，只保留内部作业需要的功能。", WARNING),
]
for i, (t, d, accent) in enumerate(caps):
    x = Inches(0.62 + (i % 3) * 4.1)
    y = Inches(2.0 + (i // 3) * 1.52)
    card(s, x, y, Inches(3.9), Inches(1.38), t, d, accent=accent, bsize=11)

shot(s, "zh-scheduler", Inches(0.62), Inches(5.12), Inches(4.2),
     "车辆排程实拍", max_h=Inches(1.5))
shot(s, "zh-checkout", Inches(5.1), Inches(5.12), Inches(3.4),
     "形态收敛后的结算页", max_h=Inches(1.5))
card(s, Inches(8.78), Inches(5.12), Inches(3.94), Inches(1.5), "说明",
     "以上能力已在系统中就位，可随业务形态取舍。\n\n"
     "对内部包车业务而言，最常用的是排程、提醒与形态收敛三项。",
     accent=INK_MUTED, bsize=10.5)
footer(s, nxt())


# --- 12. rollout -----------------------------------------------------------
s = add_slide()
header(s, "11 · 实施路径", "分阶段推进",
       "先跑通一条业务线，再复制到更多城市与门店")

phases = [
    ("阶段一", "试点跑通", "选定一条线路与一批司机，建立档案，跑通申请到结算的全流程。", "1–2 个月", BRAND),
    ("阶段二", "运营常态", "接入多门店与多语种客服，把提醒、合同、发票纳入日常作业。", "2–3 个月", ACCENT),
    ("阶段三", "能力完善", "补齐实名核验、电子发票与更细的成本报表，支撑对账要求。", "按需", ACCENT),
    ("阶段四", "规模拓展", "把成熟线路复制到更多城市，沉淀标准化的服务与合同模板。", "按需", SUCCESS),
]
x = Inches(0.62)
for name, title, desc, when, accent in phases:
    rect(s, x, Inches(2.0), Inches(2.9), Inches(2.5), WHITE, LINE)
    rect(s, x, Inches(2.0), Inches(2.9), Inches(0.05), accent)
    text(s, x + Inches(0.22), Inches(2.22), Inches(2.4), Inches(0.28),
         name, size=11, color=accent, bold=True)
    text(s, x + Inches(0.22), Inches(2.5), Inches(2.4), Inches(0.3),
         title, size=14.5, color=INK, bold=True)
    text(s, x + Inches(0.22), Inches(2.92), Inches(2.45), Inches(1.0),
         desc, size=10.5, color=INK_SOFT, spacing=1.28)
    chip(s, x + Inches(0.22), Inches(3.92), Inches(1.5), Inches(0.34), when,
         fill=BRAND_LIGHT, color=BRAND, size=10)
    x += Inches(3.05)

text(s, Inches(0.62), Inches(4.8), Inches(12.1), Inches(0.3),
     "推进时的三条前提", size=14, color=INK, bold=True)
text(s, Inches(0.62), Inches(5.18), Inches(12.1), Inches(1.3),
     bullet_list([
         "运力先行：先有一批愿意跑包车、档案齐全的司机，再谈订单承接",
         "口径先行：计价与成本口径先与财务对齐，避免事后返工",
         "责任先行：证件、合同与保险的边界先确认清楚，再对外承诺",
     ]), size=12, color=INK_SOFT, spacing=1.35)
footer(s, nxt())


# --- 13. value -------------------------------------------------------------
s = add_slide()
header(s, "12 · 方案价值", "对四方而言的价值",
       "同一套流程，分别回应游客、司机、门店与公司的诉求")

values = [
    ("对游客", ["行程有人负责，不再靠临时协调",
                "车型与随车需求提前确认",
                "费用清楚，全程节点可查"], BRAND),
    ("对司机", ["任务来源明确，不再靠电话派单",
                "需求一次看清，避免现场沟通成本",
                "行程记录留痕，工作量有据可依"], ACCENT),
    ("对门店 / 调度", ["派车依据可见，匹配更准",
                    "同一时段不重复占用",
                    "合同、发票、提醒纳入日常作业"], ACCENT),
    ("对公司", ["成本与里程逐笔可算",
              "运力状态可掌握，调度有据",
              "服务标准可沉淀，可复制到新城市"], SUCCESS),
]
x = Inches(0.62)
for name, points, accent in values:
    card(s, x, Inches(2.0), Inches(2.9), Inches(2.55), name,
         bullet_list(points, size=11), accent=accent, tsize=14.5, bsize=11)
    x += Inches(3.05)

rect(s, Inches(0.62), Inches(4.86), Inches(12.1), Inches(1.62), BRAND_LIGHT)
text(s, Inches(1.0), Inches(5.1), Inches(11.4), Inches(0.34),
     "方案已具备的完成度", size=14, color=BRAND, bold=True)
facts = [("5", "种包车服务类型"), ("20", "项功能已实现并验证"), ("8", "种语言"),
         ("34", "页界面回归全通过"), ("6", "阶段能力全部就位")]
x = Inches(1.0)
for num, label in facts:
    text(s, x, Inches(5.5), Inches(1.6), Inches(0.5),
         num, size=26, color=BRAND, bold=True)
    text(s, x, Inches(6.02), Inches(2.3), Inches(0.3),
         label, size=10.5, color=INK_SOFT)
    x += Inches(2.3)
footer(s, nxt())


# --- 14. closing -----------------------------------------------------------
s = add_slide(BRAND_DARK)
rect(s, 0, 0, Inches(5.0), H, BRAND)
text(s, Inches(0.85), Inches(1.7), Inches(3.6), Inches(0.3),
     "IN SUMMARY", size=11.5, color=RGBColor(0x9C, 0xC0, 0xAD), bold=True)
text(s, Inches(0.85), Inches(2.15), Inches(3.7), Inches(2.2),
     ["把车、司机、行程", "连成一条服务线"], size=29, color=WHITE, bold=True, spacing=1.16)
rect(s, Inches(0.85), Inches(4.2), Inches(1.2), Inches(0.035), RGBColor(0x7F, 0xA8, 0x92))
text(s, Inches(0.85), Inches(4.5), Inches(3.7), Inches(1.4),
     ["供给有档案，调度有依据，", "履约有留痕，账目有口径。"],
     size=13, color=RGBColor(0xC3, 0xD6, 0xC8), spacing=1.5)

text(s, Inches(5.6), Inches(1.72), Inches(7.1), Inches(0.35),
     "下一步", size=17, color=WHITE, bold=True)
nexts = [
    ("选定试点线路", "选一条高频线路与一批司机，把档案建起来"),
    ("跑通一条完整业务线", "从申请、派车到完成与结算的真实订单"),
    ("对齐计价与责任口径", "与财务确认成本口径，与业务确认合同与保险边界"),
]
y = Inches(2.35)
for i, (t, d) in enumerate(nexts):
    rect(s, Inches(5.6), y, Inches(7.1), Inches(1.28), RGBColor(0x1A, 0x3F, 0x33), None)
    rect(s, Inches(5.6), y, Inches(0.05), Inches(1.28), RGBColor(0x7F, 0xA8, 0x92))
    text(s, Inches(5.9), y + Inches(0.15), Inches(0.5), Inches(0.3),
         f"0{i+1}", size=13, color=RGBColor(0x7F, 0xA8, 0x92), bold=True, font=MONO)
    text(s, Inches(6.4), y + Inches(0.15), Inches(6.1), Inches(0.32),
         t, size=13.5, color=WHITE, bold=True)
    text(s, Inches(6.4), y + Inches(0.55), Inches(6.1), Inches(0.62),
         d, size=10.5, color=RGBColor(0xB8, 0xCE, 0xC0), spacing=1.3)
    y += Inches(1.42)
nxt()


prs.save(OUT)
print(f"saved: {OUT}")
print(f"slides: {len(prs.slides.__iter__.__self__._sldIdLst)}")
