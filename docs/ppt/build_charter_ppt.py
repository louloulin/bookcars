#!/usr/bin/env python3
"""
Build the vehicle service technical solution deck.

The deck documents the inbound tour chauffeur system: the positioning, the
architecture, the domain model, the dispatch matching, the fare engine, the
API surface, the map and location services, the security model and the
quality gates. Every product screenshot comes from the real running
system, captured by __scripts/ui-verify.py.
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
OUT = os.path.join(ROOT, "docs", "车辆服务技术方案.pptx")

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
    """runs: a string, or a list of paragraphs; a paragraph is a string or a
    list of (text, {overrides}) tuples."""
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
    text(slide, Inches(0.62), H - Inches(0.33), Inches(8), Inches(0.25),
         "车辆服务技术方案 · 入境游包车调度系统", size=9.5, color=INK_MUTED)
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
    sh = rect(slide, x, y, w, h, color, None, MSO_SHAPE.RIGHT_ARROW)
    return sh


N = 0


def nxt():
    global N
    N += 1
    return N


# --- 1. cover --------------------------------------------------------------
s = add_slide(BRAND_DARK)
rect(s, 0, 0, Inches(4.6), H, BRAND)
text(s, Inches(0.9), Inches(1.5), Inches(3.2), Inches(0.3),
     "TECHNICAL SOLUTION", size=11.5, color=RGBColor(0x9C, 0xC0, 0xAD), bold=True)
text(s, Inches(0.9), Inches(2.0), Inches(3.3), Inches(2.4),
     ["车辆服务", "技术方案"], size=40, color=WHITE, bold=True, spacing=1.12)
rect(s, Inches(0.9), Inches(4.35), Inches(1.3), Inches(0.035), RGBColor(0x7F, 0xA8, 0x92))
text(s, Inches(0.9), Inches(4.65), Inches(3.3), Inches(1.2),
     ["入境游包车调度系统", "内部运行 · 不对外运营", "BookCars 9.8.0 · 技术基线"],
     size=13, color=RGBColor(0xC3, 0xD6, 0xC8), spacing=1.55)
rect(s, Inches(0.9), Inches(6.28), Inches(2.9), Inches(0.02), RGBColor(0x2E, 0x5E, 0x4B))
text(s, Inches(0.9), Inches(6.44), Inches(3.3), Inches(0.7),
     ["React 19 · Expo 58 · Express 5", "MongoDB 7 副本集 · Redis 7 · 高德地图"],
     size=10, color=RGBColor(0x8F, 0xAA, 0x9C), spacing=1.45)

text(s, Inches(5.35), Inches(1.62), Inches(7.4), Inches(0.4),
     "为来华游客提供带司机包车服务的后台调度与履约系统", size=15, color=RGBColor(0xA9, 0xC6, 0xB4))
text(s, Inches(5.35), Inches(2.1), Inches(7.4), Inches(0.9),
     [[("四端一体：", {"bold": True, "color": WHITE}),
       ("管理后台 · 用车端 · 司机端（Web / 移动）· 后端 API", {"color": RGBColor(0xC3, 0xD6, 0xC8)})]],
     size=12.5)
text(s, Inches(5.35), Inches(2.52), Inches(7.4), Inches(0.9),
     [[("供给建模：", {"bold": True, "color": WHITE}),
       ("司机档案（车型 / 城市 / 语言 / 评分 / 费率）驱动派车匹配", {"color": RGBColor(0xC3, 0xD6, 0xC8)})]],
     size=12.5)
text(s, Inches(5.35), Inches(2.94), Inches(7.4), Inches(0.9),
     [[("计价闭环：", {"bold": True, "color": WHITE}),
       ("按包车服务类型计价，含超时与超里程，仅记账不实收", {"color": RGBColor(0xC3, 0xD6, 0xC8)})]],
     size=12.5)

chips = [("申请", 5.35), ("审批", 6.55), ("派车", 7.75), ("接驾", 8.95), ("行程", 10.15), ("结算", 11.35)]
for label, cx in chips:
    chip(s, Inches(cx), Inches(3.72), Inches(1.05), Inches(0.36), label,
         fill=RGBColor(0x2E, 0x5E, 0x4B), color=WHITE, size=11)
for cx in [6.45, 7.65, 8.85, 10.05, 11.25]:
    arrow(s, Inches(cx), Inches(3.82), Inches(0.16), Inches(0.16), RGBColor(0x5E, 0x8A, 0x74))

shot(s, "cn-dispatch-charter", Inches(5.35), Inches(4.32), Inches(7.35),
     max_h=Inches(2.02), crop=(52, 322))
text(s, Inches(5.35), Inches(6.46), Inches(7.35), Inches(0.3),
     "派车看板实拍：报表 KPI、待派车列表与包车服务类型", size=10, color=RGBColor(0x8F, 0xAA, 0x9C))
nxt()


# --- 2. positioning --------------------------------------------------------
s = add_slide()
header(s, "01 · 定位", "系统定位与边界",
       "内部运行、服务入境游包车；与「对外网约车平台」的边界必须先划清")
card(s, Inches(0.62), Inches(2.0), Inches(3.9), Inches(2.35), "业务定位",
     bullet_list([
         "内部运行、不对外运营，不做公众自助下单",
         "服务入境游包车：游客随车，车辆必带司机",
         "订单由内部渠道代下单，账号由管理员创建",
     ]), accent=BRAND)
card(s, Inches(4.72), Inches(2.0), Inches(3.9), Inches(2.35), "明确不做",
     bullet_list([
         "网约车经营许可、双证核验的对外合规流程",
         "微信 / 支付宝公开收款、抽成与司机提现结算",
         "动态调价、供需系数、反刷单风控",
         "一键报警、行程录音等对外强监管能力",
     ]), accent=INK_MUTED)
card(s, Inches(8.82), Inches(2.0), Inches(3.9), Inches(2.35), "复用底座",
     bullet_list([
         "认证与权限、支付框架、地图代理、通知与 Redis",
         "后台框架与组件库、移动端工程与定位能力",
         "多语言 / 币种 / CDN / 证件私有化",
     ]), accent=ACCENT)

text(s, Inches(0.62), Inches(4.62), Inches(12.1), Inches(0.3),
     "形态差异对照：现有自驾租车内核 → 入境游包车", size=14, color=INK, bold=True)
table(s, Inches(0.62), Inches(5.0), Inches(12.1), Inches(1.75),
      ["维度", "自驾租车（现状）", "入境游包车（目标）", "改造方式"],
      [
          ["谁驾驶", "承租人自己开", "司机驾驶，游客随车", "加司机角色"],
          ["供给", "租赁车辆", "车辆 + 有服务能力的司机", "加司机档案"],
          ["服务类型", "日 / 周 / 月租", "接送机 / 小时 / 日 / 多日 / 游览", "加服务类型枚举"],
          ["随车需求", "无", "乘客、行李、儿童座椅、语言", "加需求字段"],
          ["计价", "日租 + 在线支付", "包车时长计价，仅记账", "改计价引擎，去实收"],
      ],
      col_widths=[1.5, 3.4, 4.2, 2.2])
footer(s, nxt())


# --- 3. architecture -------------------------------------------------------
s = add_slide()
header(s, "02 · 架构", "总体技术架构",
       "四端一体 + 单一后端 API；弱实时定位，事件流可审计")

# client row
clients = [
    ("管理后台", "React 19 · Vite · MUI 7\n派车看板 · 司机档案 · 报表", "admin :33001"),
    ("用车端", "React 19 · Vite · MUI 7\n申请包车 · 行程跟踪", "web :33002"),
    ("司机端", "Expo 58 · RN 0.88\n行程 · 状态推进 · 定位", "mobile :8082"),
]
x = Inches(0.62)
for name, desc, port in clients:
    card(s, x, Inches(2.0), Inches(3.9), Inches(1.15), None,
         [[(name + "  ", {"bold": True, "color": INK, "size": 14}),
           (port, {"color": INK_MUTED, "size": 10, "font": MONO})],
          [(desc, {"size": 11, "color": INK_SOFT})]], accent=BRAND)
    x += Inches(4.1)

for cx in [Inches(2.45), Inches(6.55), Inches(10.65)]:
    arrow(s, cx, Inches(3.24), Inches(0.24), Inches(0.24), ACCENT)

card(s, Inches(0.62), Inches(3.62), Inches(12.1), Inches(1.32), "后端 API 层  ·  Express 5 + Mongoose 9",
     [[("HTTP + JSON · HttpOnly 签名 Cookie · JWT · 角色鉴权中间件", {"color": INK_MUTED, "size": 10.5})],
      [("16 组路由 / 18 个控制器", {"bold": True, "color": INK}),
       ("   dispatch（派车 · 行程 · 定位 · 报表）  ·  driver（司机档案）  ·  booking  ·  car  ·  location  ·  map  ·  setting  ·  notification",
        {"color": INK_SOFT})],
      [("共享包 bookcars-types / bookcars-helper：类型与计价逻辑三端共用，改一次全端生效", {"color": INK_SOFT})]],
     accent=BRAND)

# data layer
data = [
    ("MongoDB 7 副本集", "Booking / Car / Driver / User / Location\n事务占位防冲突 · TTL 索引"),
    ("Redis 7", "令牌桶限流 · 缓存\n失败开放降级"),
    ("高德地图", "地理编码 · POI · 驾车路线\nGCJ-02 ↔ WGS-84"),
]
x = Inches(0.62)
for name, desc in data:
    card(s, x, Inches(5.14), Inches(3.9), Inches(1.3), name,
         [[(desc, {"size": 11, "color": INK_SOFT})]], accent=ACCENT, tsize=13)
    x += Inches(4.1)
footer(s, nxt())


# --- 4. domain model -------------------------------------------------------
s = add_slide()
header(s, "03 · 领域模型", "核心数据模型",
       "以增量方式扩展既有模型，不新建主表，兼容存量租车数据")

text(s, Inches(0.62), Inches(2.0), Inches(12.1), Inches(0.28),
     "Booking.dispatch —— 包车派车单（扩展既有订单，不改主表结构）", size=13.5, color=INK, bold=True)
table(s, Inches(0.62), Inches(2.36), Inches(6.05), Inches(2.5),
      ["字段", "类型", "含义"],
      [
          ["requester / driver", "ObjectId → User", "用车人 / 指派司机"],
          ["status", "DispatchStatus", "行程状态机当前位置"],
          ["serviceType", "CharterServiceType", "接送机 / 小时 / 日 / 多日 / 游览"],
          ["origin / destination", "GeoPoint", "起终点坐标与地址"],
          ["passengers / luggage", "Number", "随车人数与行李件数"],
          ["childSeat / notes", "Boolean / String", "儿童座椅与特殊需求"],
          ["driverLocation", "GeoPoint + at", "司机实时位置"],
          ["events", "DispatchEvent[]", "状态迁移事件流（可回放）"],
          ["mileage / fare / fees", "Number / Breakdown", "里程、内部费用与明细"],
      ],
      col_widths=[2.5, 1.9, 3.4], fsize=10)

text(s, Inches(7.0), Inches(2.0), Inches(5.7), Inches(0.28),
     "Driver —— 司机服务档案（新增独立模型）", size=13.5, color=INK, bold=True)
table(s, Inches(7.0), Inches(2.36), Inches(5.7), Inches(2.5),
      ["字段", "含义"],
      [
          ["user → User", "账号与档案一一对应"],
          ["licenseType / licenseExpiry", "驾照类型与有效期"],
          ["languages[]", "语言能力（入境游匹配依据）"],
          ["vehicleRanges[]", "可服务车型范围"],
          ["cities[]", "可服务城市"],
          ["rating / status", "评分与在岗状态"],
          ["dailyRate / hourlyRate", "司机日薪与时薪"],
      ],
      col_widths=[2.5, 4.4], fsize=10)

card(s, Inches(0.62), Inches(5.08), Inches(6.05), Inches(1.5), "共享类型契约",
     bullet_list([
         "packages/bookcars-types：DispatchInfo、DispatchEvent、DriverProfile、CharterServiceType",
         "前后台与移动端引用同一份定义，避免字段漂移",
     ]), accent=BRAND, bsize=11)
card(s, Inches(7.0), Inches(5.08), Inches(5.7), Inches(1.5), "扩展式改造原则",
     bullet_list([
         "只加字段、不建新主表，存量租车订单与排程不受影响",
         "dispatch 为可选子文档，未使用派车流程的订单行为不变",
     ]), accent=ACCENT, bsize=11)
footer(s, nxt())


# --- 5. state machine ------------------------------------------------------
s = add_slide()
header(s, "04 · 状态机", "行程状态机与事件溯源",
       "服务端强制迁移顺序，越级、重复提交一律拒绝")

states = ["Requested", "Approved", "Dispatched", "Accepted", "Arrived", "InTrip", "Completed"]
actions = ["申请提交", "审批通过", "指派司机", "司机接单", "到达上车点", "开始行程", "完成并计价"]
x = Inches(0.62)
w = Inches(1.63)
for i, st in enumerate(states):
    fill = BRAND if i in (0, 6) else ACCENT
    chip(s, x, Inches(2.25), Inches(1.42), Inches(0.44), st, fill=fill, color=WHITE, size=11)
    text(s, x, Inches(2.76), Inches(1.42), Inches(0.3), actions[i], size=9.5,
         color=INK_MUTED, align=PP_ALIGN.CENTER)
    if i < len(states) - 1:
        arrow(s, x + Inches(1.44), Inches(2.36), Inches(0.17), Inches(0.2), INK_MUTED)
    x += Inches(1.78)

card(s, Inches(0.62), Inches(3.32), Inches(3.9), Inches(1.5), "迁移守卫",
     bullet_list([
         "按 from → to 白名单校验，越级返回 409",
         "取消仅允许在 Accepted 之前",
     ]), accent=BRAND, bsize=11)
card(s, Inches(4.72), Inches(3.32), Inches(3.9), Inches(1.5), "事件流",
     bullet_list([
         "每次迁移写入 DispatchEvent（时间 / 操作人 / 坐标）",
         "事件可回放，便于对账与争议追溯",
     ]), accent=ACCENT, bsize=11)
card(s, Inches(8.82), Inches(3.32), Inches(3.9), Inches(1.5), "一致性",
     bullet_list([
         "同车 / 同司机时段重叠时派车返回 409",
         "MongoDB 副本集事务占位防并发冲突",
     ]), accent=SUCCESS, bsize=11)

shot(s, "cn-dispatch-charter", Inches(0.62), Inches(4.98), Inches(6.1),
     "看板实拍：行程卡展示服务类型徽章、起终点与随车需求", max_h=Inches(1.72))
shot(s, "cn-my-trips-charter", Inches(7.0), Inches(4.98), Inches(5.7),
     "司机端实拍：司机可见完整随车需求并推进行程", max_h=Inches(1.72))
footer(s, nxt())


# --- 6. charter fare -------------------------------------------------------
s = add_slide()
header(s, "05 · 计价", "包车计价引擎",
       "共享包实现，前后端同一口径；仅记账不实收")

card(s, Inches(0.62), Inches(2.0), Inches(5.55), Inches(1.72), "计费规则",
     bullet_list([
         "小时包 / 游览：向上取整小时 × (车辆时租 + 司机时薪)",
         "日包 / 多日包：向上取整天数 × (车辆日租 + 司机日薪)",
         "接送机：按固定一次计费（车辆日租 + 司机日薪）",
         "叠加超时费与超里程费；未配置费率则不计费",
     ]), accent=BRAND, bsize=11.5)

card(s, Inches(6.42), Inches(2.0), Inches(6.3), Inches(1.72), "实现要点",
     bullet_list([
         "packages/bookcars-helper.calculateCharterFare，三端共享",
         "按预订时长计费，提前结束不追加；超出预订时长按实际计并叠加超时费",
         "完成行程时写入 dispatch.fare 与 dispatch.fees 明细",
         "与里程费、超时费共用同一 Breakdown 结构",
     ]), accent=ACCENT, bsize=11.5)

text(s, Inches(0.62), Inches(3.95), Inches(12.1), Inches(0.28),
     "实测计价（车辆日租 35、司机日薪 300 / 时薪 60）", size=13, color=INK, bold=True)
table(s, Inches(0.62), Inches(4.3), Inches(12.1), Inches(1.5),
      ["服务类型", "预订时长", "期望", "实测 fare", "费用明细"],
      [
          ["多日包车", "3 天", "1005", "1005", "charter 1005"],
          ["日包车", "1 天", "335", "335", "charter 335"],
          ["小时包车", "4 小时", "240", "240", "charter 240"],
          ["接送机", "固定一次", "335", "335", "airportTransfer 335"],
          ["包车游览", "7 小时", "420", "420", "charter 420"],
      ],
      col_widths=[2.2, 1.8, 1.2, 1.8, 3.2],
      row_colors=[SUCCESS] * 5)
text(s, Inches(0.62), Inches(5.92), Inches(12.1), Inches(0.3),
     "全部实测值与期望一致；费用明细按 code + amount 逐项落库，可与里程、超时费用统一对账。",
     size=11, color=INK_SOFT)
footer(s, nxt())


# --- 7. dispatch matching --------------------------------------------------
s = add_slide()
header(s, "06 · 供给匹配", "司机档案与派车匹配",
       "供给侧按「能开什么车、覆盖哪些城市、会什么语言」建模")

shot(s, "cn-driver-profiles", Inches(0.62), Inches(2.0), Inches(6.15),
     "司机档案页实拍：驾照类型、语言能力、可服务车型、城市、评分与费率", max_h=Inches(3.05))

text(s, Inches(7.05), Inches(2.0), Inches(5.65), Inches(0.28),
     "派车时的供给校验（服务端强制）", size=13, color=INK, bold=True)
checks = [
    ("档案存在", "无 Driver 档案的账号不可被派车", "400 The driver has no driver profile", DANGER),
    ("在岗状态", "offDuty（休息中）的司机不可接单", "400 The driver is off duty", DANGER),
    ("车型范围", "车辆 range 必须在司机可服务范围内", "400 The driver does not serve this vehicle range", DANGER),
    ("时段冲突", "同车 / 同司机时段重叠不可重复派单", "409 Vehicle or driver already assigned in this period", WARNING),
]
y = Inches(2.38)
for name, desc, msg, col in checks:
    rect(s, Inches(7.05), y, Inches(5.65), Inches(0.82), WHITE, LINE)
    rect(s, Inches(7.05), y, Inches(0.05), Inches(0.82), col)
    text(s, Inches(7.28), y + Inches(0.12), Inches(5.2), Inches(0.26),
         [[(name + "  ", {"bold": True, "color": INK, "size": 12}),
           (desc, {"color": INK_SOFT, "size": 11})]])
    text(s, Inches(7.28), y + Inches(0.46), Inches(5.2), Inches(0.26),
         msg, size=9.5, color=col, font=MONO)
    y += Inches(0.94)

text(s, Inches(0.62), Inches(5.35), Inches(6.15), Inches(0.28),
     "匹配依据的来源", size=13, color=INK, bold=True)
text(s, Inches(0.62), Inches(5.7), Inches(6.15), Inches(1.0),
     bullet_list([
         "GET /api/dispatch/drivers 在候选列表中回传档案（语言 / 车型 / 评分 / 状态）",
         "看板下拉直接显示匹配依据，调度员可见「谁能开这台车、说什么语言」",
         "实测：司机仅允许 midi/maxi/bus 时为 mini 车派车被拒，加入 mini 后放行",
     ]), size=11, color=INK_SOFT, spacing=1.3)
footer(s, nxt())


# --- 8. request intake -----------------------------------------------------
s = add_slide()
header(s, "07 · 需求受理", "用车申请与随车需求",
       "包车订单的需求字段一路透传到看板与司机端")

shot(s, "cn-request-charter", Inches(0.62), Inches(2.0), Inches(6.15),
     "申请页实拍：带司机服务类型、车辆、乘客、行李与儿童座椅", max_h=Inches(3.15))

text(s, Inches(7.05), Inches(2.0), Inches(5.65), Inches(0.28),
     "需求字段落库与透传", size=13, color=INK, bold=True)
text(s, Inches(7.05), Inches(2.38), Inches(5.65), Inches(1.6),
     bullet_list([
         "serviceType：五种带司机服务类型，决定计价口径",
         "passengers / luggage：随车人数与行李件数",
         "childSeat：是否需要儿童座椅",
         "notes：特殊需求（如「需英文讲解、儿童 6 岁」）",
         "origin / destination：起终点地址与坐标",
     ]), size=11.5, color=INK_SOFT, spacing=1.32)

card(s, Inches(7.05), Inches(4.2), Inches(5.65), Inches(1.35), "审批闸口",
     bullet_list([
         "env.ENABLE_APPROVAL 开启时，未审批不可派车（返回 400）",
         "默认关闭，按门店灰度开启",
     ]), accent=WARNING, bsize=11)

card(s, Inches(7.05), Inches(5.72), Inches(5.65), Inches(1.0), "修复的既有缺陷",
     "申请页原调用 /api/frontend-cars 时缺少 suppliers、pickupLocation、from、to，"
     "服务端解构抛错导致车辆列表加载失败；新增 GET /api/dispatch/charter-cars（只需车队）修复。",
     accent=DANGER, bsize=10.5)
footer(s, nxt())


# --- 9. API ----------------------------------------------------------------
s = add_slide()
header(s, "08 · 接口", "接口设计与权限矩阵",
       "派车与司机档案接口统一挂在 dispatch / driver 命名空间下")

table(s, Inches(0.62), Inches(2.0), Inches(7.4), Inches(4.35),
      ["接口", "方法", "权限", "说明"],
      [
          ["/api/dispatch/request", "POST", "已登录", "提交包车申请（含需求字段）"],
          ["/api/dispatch/approve", "POST", "管理员/供应商", "审批通过或拒绝"],
          ["/api/dispatch/assign", "POST", "管理员/供应商", "指派司机（含供给校验）"],
          ["/api/dispatch/trips/:p/:s", "GET", "已登录", "我的行程（按角色过滤）"],
          ["/api/dispatch/action", "POST", "司机/管理员", "状态机推进 + 里程录入"],
          ["/api/dispatch/location", "POST", "司机/管理员", "上报司机实时位置"],
          ["/api/dispatch/drivers", "GET", "管理员/供应商", "候选司机 + 档案"],
          ["/api/dispatch/charter-cars", "GET", "登录可选", "可包车车辆列表"],
          ["/api/dispatch/reports", "GET", "管理员/供应商", "用车量 / 里程 / 成本报表"],
          ["/api/drivers", "GET", "管理员/供应商", "司机档案列表"],
          ["/api/driver", "POST", "管理员/供应商", "新建或更新司机档案"],
          ["/api/delete-driver/:id", "DELETE", "管理员/供应商", "删除司机档案"],
      ],
      col_widths=[3.5, 1.1, 1.7, 3.2], fsize=10, head_fs=10.5)

card(s, Inches(8.32), Inches(2.0), Inches(4.4), Inches(2.05), "鉴权分层",
     bullet_list([
         "verifyToken：所有业务接口的基线",
         "authSupplier：管理员与供应商可用（派车、档案、报表）",
         "verifyTokenOptional：登录可选（车辆列表）",
         "角色过滤：司机只见被指派行程，员工只见自己发起的",
     ]), accent=BRAND, bsize=11)
card(s, Inches(8.32), Inches(4.22), Inches(4.4), Inches(2.13), "稳定性约定",
     bullet_list([
         "冲突 409、校验 400、鉴权 403、缺失 404，语义统一",
         "Redis 不可用时限流失败开放，服务不中断",
         "所有写接口带幂等语义：状态机守卫拒绝重复提交",
     ]), accent=ACCENT, bsize=11)
footer(s, nxt())


# --- 10. map ---------------------------------------------------------------
s = add_slide()
header(s, "09 · 地图", "地图与位置服务",
       "境内必须使用持牌地图服务；坐标转换在渲染与地理编码时完成")

shot(s, "cn-map-estimate", Inches(0.62), Inches(2.0), Inches(3.85),
     "结账页实拍：异地还车距离与用时估算", max_h=Inches(2.82))

text(s, Inches(4.75), Inches(2.0), Inches(8.0), Inches(0.28),
     "适配层设计", size=13, color=INK, bold=True)
text(s, Inches(4.75), Inches(2.36), Inches(8.0), Inches(1.5),
     bullet_list([
         "提供者适配层：Map 门面按 env.MAP_PROVIDER 选择高德 / OSM 实现，切换成本限于一个适配器",
         "服务端代理：Web 服务 Key 只存在后端，前端不持有密钥",
         "坐标策略：落库统一 WGS-84，仅在渲染与地理编码时转 GCJ-02，避免新老数据混用坐标系",
         "无 Key 降级：距离接口退化为直线距离 × 路况系数的估算值并标记 source = estimate",
     ]), size=11.5, color=INK_SOFT, spacing=1.3)

text(s, Inches(4.75), Inches(4.05), Inches(8.0), Inches(0.28),
     "地理与实时能力", size=13, color=INK, bold=True)
text(s, Inches(4.75), Inches(4.41), Inches(8.0), Inches(1.4),
     bullet_list([
         "地理编码 / 逆地理编码 / POI 检索 / 驾车距离与时长，均经后端 /api/map/* 代理",
         "司机位置按需上报（expo-location 前台授权），拒绝授权时降级为无坐标推进",
         "行程中展示司机位置标记与「距目的地 x km · y min」预计到达",
     ]), size=11.5, color=INK_SOFT, spacing=1.3)

card(s, Inches(0.62), Inches(5.42), Inches(3.85), Inches(1.35), "合规要点",
     bullet_list([
         "境内商用须持牌地图并保留审图号与水印",
         "OSM 瓦片不得用于境内商用",
     ]), accent=WARNING, bsize=11)
footer(s, nxt())


# --- 11. security ----------------------------------------------------------
s = add_slide()
header(s, "10 · 安全", "权限、安全与隐私",
       "证件属敏感个人信息，访问链路与留存必须受控")

cards = [
    ("证件私有化", "驾驶证与归档证件退出公开 CDN：Express 与 Nginx 双层拦截，"
                "归档证件走鉴权下载接口，临时文件按过期清理。", DANGER),
    ("认证与会话", "HttpOnly + 签名 Cookie + JWT；后台与前台分用不同 Cookie 名，"
                "Token 校验后按角色下放权限。", BRAND),
    ("限流与滥用", "Redis 令牌桶按 IP 限流，登录与发信各自独立桶；"
                "Redis 故障时失败开放，保证可用性。", ACCENT),
    ("输入与查询", "所有写接口做服务端校验；Mongoose 查询使用受控条件，"
                "避免操作符注入。", ACCENT),
    ("位置数据", "司机位置属个人信息，按需采集、最小必要；"
                "是否启用由 Setting 开关控制，默认关闭。", WARNING),
    ("司机资质", "司机档案记录驾照类型与有效期，"
                "供派车前人工核验与到期提醒的基础数据。", BRAND),
]
# 4 cards on the left (2x2), the licence preview on the right
positions = [(Inches(0.62), Inches(2.0)), (Inches(4.52), Inches(2.0)),
             (Inches(0.62), Inches(4.18)), (Inches(4.52), Inches(4.18))]
for (title, body, accent), (cx, cy) in zip(cards[:4], positions):
    card(s, cx, cy, Inches(3.72), Inches(2.0), title, body, accent=accent, bsize=10.5)

card(s, Inches(8.5), Inches(2.0), Inches(4.22), Inches(1.9), "位置与资质数据",
     bullet_list([
         "司机位置属个人信息，按需采集、最小必要",
         "司机档案记录驾照类型与有效期",
     ]), accent=WARNING, bsize=10.5)

shot(s, "cn-license-private-preview", Inches(8.5), Inches(4.18), Inches(4.22),
     "证件私有预览实拍：当前页面查看选中的本地文件，公开路径 403", max_h=Inches(2.05))
footer(s, nxt())


# --- 12. i18n --------------------------------------------------------------
s = add_slide()
header(s, "11 · 国际化", "多语言与多币种",
       "入境游客群与中文运营团队共用一套代码，按语言切换文案与形态")

langs = [("English", "en"), ("中文", "zh"), ("日本語", "ja"), ("Français", "fr"),
         ("Deutsch", "de"), ("Español", "es"), ("Italiano", "it"), ("Português", "pt")]
x = Inches(0.62)
for label, code in langs:
    chip(s, x, Inches(2.05), Inches(1.45), Inches(0.42), label,
         fill=BRAND_LIGHT, color=BRAND, size=10.5)
    text(s, x, Inches(2.52), Inches(1.45), Inches(0.25), code, size=9,
         color=INK_MUTED, align=PP_ALIGN.CENTER, font=MONO)
    x += Inches(1.53)

card(s, Inches(0.62), Inches(3.0), Inches(5.9), Inches(1.75), "文案组织",
     bullet_list([
         "前台 / 后台 / 移动端各自维护 lang 目录，按语言键取值",
         "包车相关文案同步补齐 8 种语言（服务类型、随车需求、司机档案）",
         "运行时跟随用户语言切换，无需重新构建",
     ]), accent=BRAND, bsize=11.5)
card(s, Inches(6.82), Inches(3.0), Inches(5.9), Inches(1.75), "币种与本地化",
     bullet_list([
         "currency-converter 支持 134 种币种，按环境变量选基准币种",
         "营业时间与夜间服务费按门店时区判定（默认 Asia/Shanghai）",
         "日期与时间按门店当地时间呈现，避免跨时区歧义",
     ]), accent=ACCENT, bsize=11.5)

card(s, Inches(0.62), Inches(5.05), Inches(12.1), Inches(1.5), "形态收敛开关（内部系统的必备能力）",
     [[("VITE_BC_HIDE_PAYMENT", {"font": MONO, "bold": True, "color": INK}),
       ("  隐藏在线支付与押金 / 全款选项，结账自动走「到店后付」    ", {"color": INK_SOFT}),
       ("VITE_BC_HIDE_SIGNUP", {"font": MONO, "bold": True, "color": INK}),
       ("  移除注册路由与全部注册入口", {"color": INK_SOFT})],
      [("VITE_BC_HIDE_MARKETING", {"font": MONO, "bold": True, "color": INK}),
       ("  隐藏供应商页、页脚供应商链接与首页营销块    ", {"color": INK_SOFT}),
       ("BC_HIDE_SIGNUP", {"font": MONO, "bold": True, "color": INK}),
       ("  移动端对应开关", {"color": INK_SOFT})],
      [("三个开关默认全部关闭，与租车流程共存、随时回退；回归脚本自动跳过被移除的页面。",
        {"color": INK_MUTED, "size": 10.5})]],
     accent=WARNING, bsize=11)
footer(s, nxt())


# --- 13. deployment --------------------------------------------------------
s = add_slide()
header(s, "12 · 部署", "部署拓扑与运行参数",
       "Docker Compose 编排，环境变量开关全部可灰度")

text(s, Inches(0.62), Inches(2.0), Inches(6.0), Inches(0.28),
     "容器编排", size=13, color=INK, bold=True)
table(s, Inches(0.62), Inches(2.36), Inches(6.0), Inches(2.15),
      ["服务", "镜像 / 组件", "端口"],
      [
          ["mongo", "mongo:7.0.12（副本集）", "27018"],
          ["redis", "redis:7-alpine", "6379"],
          ["bc-backend", "backend Dockerfile", "4002"],
          ["bc-admin", "admin Dockerfile", "3001"],
          ["bc-frontend", "frontend Dockerfile", "8080"],
          ["mongo-express", "库管理界面", "8084"],
      ],
      col_widths=[1.7, 3.1, 1.0], fsize=10)

text(s, Inches(6.92), Inches(2.0), Inches(5.8), Inches(0.28),
     "关键环境变量", size=13, color=INK, bold=True)
table(s, Inches(6.92), Inches(2.36), Inches(5.8), Inches(2.15),
      ["变量", "作用"],
      [
          ["BC_DB_URI", "MongoDB 连接串（副本集）"],
          ["BC_REDIS_URL", "Redis 连接串（限流与缓存）"],
          ["BC_MAP_PROVIDER", "amap / osm 地图切换"],
          ["BC_AMAP_KEY", "高德 Web 服务 Key（仅服务端）"],
          ["BC_ENABLE_APPROVAL", "用车审批闸口开关"],
          ["BC_PORT", "后端监听端口"],
      ],
      col_widths=[2.5, 4.3], fsize=10)

card(s, Inches(0.62), Inches(4.75), Inches(12.1), Inches(1.85), "运行与运维要点",
     bullet_list([
         "前端与后台为静态产物 + Nginx；后端为 Express 常驻进程，nodemon 监听 src 热重载",
         "移动端为 Expo 应用，Metro 打包器在 8082；开发依赖 react-refresh 已在 package.json 声明",
         "CDN 目录由环境变量指定；驾驶证目录由 Express 与 Nginx 双层拦截，临时证件定期清理",
         "定时任务：交接提醒（reminders:handover）、临时证件清理（clean:temp-licenses）由系统 crontab 驱动",
     ]), accent=ACCENT, bsize=11.5)
footer(s, nxt())


# --- 14. operations --------------------------------------------------------
s = add_slide()
header(s, "13 · 运营", "调度与运营视图",
       "既有租车底座的三张运营视图，在包车业务中直接复用")

text(s, Inches(0.62), Inches(1.98), Inches(6.0), Inches(0.28),
     "车辆时间轴排程（复用自租车排程）", size=13, color=INK, bold=True)
shot(s, "admin-scheduler", Inches(0.62), Inches(2.32), Inches(6.0),
     "排程看板：车辆在时间轴上的占用情况", max_h=Inches(2.5))

text(s, Inches(6.92), Inches(1.98), Inches(5.8), Inches(0.28),
     "运营概览（营收口径已修正）", size=13, color=INK, bold=True)
shot(s, "admin-dashboard", Inches(6.92), Inches(2.32), Inches(5.8),
     "运营看板：订单、营收与车队概览", max_h=Inches(2.5))

card(s, Inches(0.62), Inches(5.32), Inches(3.9), Inches(1.42), "排程复用",
     bullet_list([
         "车辆占用时间轴与派车看板并存",
         "派车侧复用同一批车辆与时段占用数据",
     ]), accent=BRAND, bsize=11)
card(s, Inches(4.72), Inches(5.32), Inches(3.9), Inches(1.42), "口径修正",
     bullet_list([
         "营收改用实收金额并剔除未支付订单",
         "避免押金单与待付单被计入收入",
     ]), accent=SUCCESS, bsize=11)
card(s, Inches(8.82), Inches(5.32), Inches(3.9), Inches(1.42), "报表维度",
     bullet_list([
         "用车量、里程、内部成本",
         "按车与按司机分组统计",
     ]), accent=ACCENT, bsize=11)
footer(s, nxt())


# --- 15. quality -----------------------------------------------------------
s = add_slide()
header(s, "14 · 质量", "质量保障与自动化验证",
       "类型、lint、构建、契约测试与全页 UI 回归构成四道闸门")

gates = [
    ("类型检查", "后端 tsc --noEmit\n前后台 tsc --build --force\n移动端 tsc --noEmit", BRAND),
    ("静态检查", "三端 ESLint 无 error\n样式走 stylelint 规则", ACCENT),
    ("构建", "后端 babel + tsc 产物\n前后台 vite build\nMetro iOS bundle", ACCENT),
    ("UI 回归", "__scripts/ui-verify.py\n34 页桌面 + 移动视口\n自动断言选择器 / 破图 / 溢出", SUCCESS),
]
x = Inches(0.62)
for name, desc, accent in gates:
    card(s, x, Inches(2.0), Inches(3.0), Inches(1.5), name,
         [[(desc, {"size": 11, "color": INK_SOFT})]], accent=accent, tsize=13.5)
    x += Inches(3.1)

text(s, Inches(0.62), Inches(3.75), Inches(12.1), Inches(0.28),
     "回归页面覆盖", size=13, color=INK, bold=True)
pages = ["web-home", "web-locations", "web-suppliers", "web-search", "web-checkout", "web-bookings",
         "web-request-trip", "web-my-trips", "web-settings", "admin-dashboard", "admin-bookings",
         "admin-cars", "admin-scheduler", "admin-dispatch", "admin-drivers", "admin-pricing"]
x = Inches(0.62)
y = Inches(4.12)
for i, p in enumerate(pages):
    if i == 8:
        x = Inches(0.62)
        y = Inches(4.52)
    chip(s, x, y, Inches(1.46), Inches(0.32), p, fill=CANVAS, color=INK_SOFT, size=9, bold=False)
    x += Inches(1.52)

card(s, Inches(0.62), Inches(5.05), Inches(5.9), Inches(1.5), "验证输出",
     bullet_list([
         "每页产出桌面与移动截图，自动生成 verify-report.md / .json",
         "断言：HTTP 200、无 pageerror、无 console error、关键选择器存在、无破图、无横向溢出",
         "被 env 开关移除的页面自动跳过，不做无效断言",
     ]), accent=BRAND, bsize=11)
card(s, Inches(6.82), Inches(5.05), Inches(5.9), Inches(1.5), "当前状态",
     bullet_list([
         "UI 回归 34 页全通过，失败 0",
         "后端三端类型检查与 ESLint 全绿",
         "后端 Jest 套件中 6 个失败为存量问题，已用基线 worktree 对比确认与本次改动无关",
     ]), accent=SUCCESS, bsize=11)
footer(s, nxt())


# --- 15. progress ----------------------------------------------------------
s = add_slide()
header(s, "15 · 进度", "实现进度与后续路线",
       "计划清单 20 项全部实现并验证")

phases = [
    ("Phase 1", "派车闭环", "司机角色 · 派车单 · 看板 · 行程记录 · 用车端 · 通知", "6/6", SUCCESS),
    ("Phase 2", "审批与成本", "审批流 · 费用里程 · 报表", "3/3", SUCCESS),
    ("Phase 3", "体验与形态", "弱实时定位 · 移动端司机端 · 对外形态收敛", "3/3", SUCCESS),
    ("Phase 4", "入境游包车", "司机档案 · 服务类型 · 随车需求 · 包车计价 · 派车匹配 · 档案页 · 车辆列表", "7/7", SUCCESS),
]
y = Inches(2.0)
for name, title, desc, cnt, col in phases:
    rect(s, Inches(0.62), y, Inches(12.1), Inches(0.78), WHITE, LINE)
    rect(s, Inches(0.62), y, Inches(0.055), Inches(0.78), col)
    text(s, Inches(0.9), y + Inches(0.13), Inches(1.5), Inches(0.26), name,
         size=12, color=ACCENT, bold=True)
    text(s, Inches(0.9), y + Inches(0.42), Inches(1.5), Inches(0.26), cnt,
         size=15, color=col, bold=True)
    text(s, Inches(2.6), y + Inches(0.13), Inches(2.2), Inches(0.26), title,
         size=13, color=INK, bold=True)
    text(s, Inches(2.6), y + Inches(0.42), Inches(9.6), Inches(0.28), desc,
         size=10.5, color=INK_SOFT)
    y += Inches(0.9)

card(s, Inches(0.62), Inches(5.72), Inches(5.9), Inches(1.05), "累计进度",
     [[("20 / 20 项功能已实现并验证", {"bold": True, "color": SUCCESS, "size": 15})],
      [("Phase 1–4 全部完成，覆盖申请、审批、派车、接驾、行程、计价全链路",
        {"color": INK_SOFT, "size": 10.5})]], accent=SUCCESS, bsize=11)
card(s, Inches(6.82), Inches(5.72), Inches(5.9), Inches(1.05), "后续项",
     bullet_list([
         "依赖外部条件：真实 SMTP 送达、高德真实 Key 下的路径规划",
         "工程项：jest 测试库与开发库隔离（globalSetup 当前直连开发库）",
     ]), accent=WARNING, bsize=10.5)
footer(s, nxt())


# --- 16. closing -----------------------------------------------------------
s = add_slide(BRAND_DARK)
rect(s, 0, 0, Inches(5.0), H, BRAND)
text(s, Inches(0.85), Inches(1.7), Inches(3.6), Inches(0.3),
     "KEY TAKEAWAYS", size=11.5, color=RGBColor(0x9C, 0xC0, 0xAD), bold=True)
text(s, Inches(0.85), Inches(2.15), Inches(3.7), Inches(2.2),
     ["以租车底座", "承载包车业务"], size=31, color=WHITE, bold=True, spacing=1.14)
rect(s, Inches(0.85), Inches(4.2), Inches(1.2), Inches(0.035), RGBColor(0x7F, 0xA8, 0x92))
text(s, Inches(0.85), Inches(4.5), Inches(3.7), Inches(1.4),
     ["保留认证、支付框架、地图代理与后台框架；",
      "新增司机档案、包车计价与派车匹配；",
      "以 env 开关完成对外形态收敛。"],
     size=11.5, color=RGBColor(0xC3, 0xD6, 0xC8), spacing=1.5)

text(s, Inches(5.6), Inches(1.75), Inches(7.1), Inches(0.35),
     "三个关键结论", size=17, color=WHITE, bold=True)
points = [
    ("供给侧从「车辆」升级为「车辆 + 司机档案」",
     "车型范围、城市覆盖、语言能力与评分构成派车依据，服务端强制校验，"
     "调度员在派车当下即可判断谁真正合适。"),
    ("计价从「日租」升级为「按服务类型的包车计价」",
     "接送机 / 小时 / 日 / 多日 / 游览各按口径计费，叠加超时与超里程，"
     "共享包实现保证前后端同一口径。"),
    ("形态收敛以开关完成而非删改代码",
     "支付、注册、营销三处对外入口由 env 开关控制，默认关闭，"
     "回归脚本感知开关并跳过被移除的页面。"),
]
y = Inches(2.35)
for i, (t, d) in enumerate(points):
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
