"""Brand constants for the welcome-kit deliverables (order 2719).

Only fictional test data: no real company, person, brand or trademark appears in
any artifact. Palette follows the launch-material base spec.
"""
from __future__ import annotations

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_REG = os.path.join(ROOT, "assets", "fonts", "NotoSansSC-Regular.ttf")
FONT_BOLD = os.path.join(ROOT, "assets", "fonts", "NotoSansSC-Bold.ttf")

# Launch-material base palette (sRGB hex used by the vector sources).
PALETTE = {
    "navy": "#1F2A44",
    "sand": "#E8DCC8",
    "orange": "#E4572E",
    "white": "#FFFFFF",
}

# Process builds used by the CMYK press files. These are shop-tunable process
# equivalents (the printer may swap navy for a spot such as PANTONE 2965 C).
CMYK = {
    "#1F2A44": (0.95, 0.80, 0.45, 0.55),
    "#E8DCC8": (0.02, 0.06, 0.16, 0.02),
    "#E4572E": (0.00, 0.75, 0.88, 0.00),
    "#FFFFFF": (0.00, 0.00, 0.00, 0.00),
    "#000000": (0.00, 0.00, 0.00, 1.00),
}

# Technical dieline colors (not brand artwork).
TECH = {
    "#000000": (0.00, 0.00, 0.00, 1.00),   # cut / 裁切
    "#E4007F": (0.00, 1.00, 0.00, 0.00),   # fold / 折线
    "#00A0E9": (1.00, 0.00, 0.00, 0.00),   # bleed / 出血
    "#F2A900": (0.00, 0.30, 1.00, 0.00),   # insert / 内衬卡位
    "#8C8C8C": (0.00, 0.00, 0.00, 0.45),   # annotations
}
CMYK.update(TECH)

# Single screen-print ink for the tote (one channel only).
TOTE_INK = "#1F2A44"

WORDMARK = "会员空间平台"
WELCOME = "欢迎加入会员空间，从这里开始第一次对接"
SLOGAN = "资源在这里开始连接"

# Box structure, millimetres.
BOX = {
    "outer_w": 300.0,
    "outer_d": 220.0,
    "outer_h": 60.0,
    "lid_h": 45.0,
    "base_h": 28.0,
    "overlap": 13.0,          # 45 + 28 - 13 = 60
    "clearance": 1.5,         # per side, lid over base
    "bleed": 3.0,
    "insert_slots": 6,
}

# Real brand/trademark tokens that must never appear (checked by tools/check.py).
BANNED = [
    "Nike", "Adidas", "Apple", "Starbucks", "Coca-Cola", "Coca Cola", "Google",
    "Microsoft", "Amazon", "Meta", "Facebook", "Tencent", "Alibaba", "Taobao",
    "WeChat Pay", "Alipay", "IKEA", "MUJI", "Uniqlo", "Lego", "Disney", "Pixar",
    "BMW", "Mercedes", "Tesla", "Samsung", "Huawei", "Xiaomi", "ByteDance",
    "抖音", "淘宝", "天猫", "京东", "微信支付", "支付宝", "星巴克", "耐克", "苹果公司",
]
