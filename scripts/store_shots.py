#!/usr/bin/env python3
"""Turns the raw screens from StoreShotTests into the six App Store pictures: a bold colour for each,
a big caption, and close-up cards cut from the game's own screens.

Sizes: 6.9 inch iPhone (1320 x 2868), or with "ipad" as a third word the 13 inch iPad (2064 x 2752).

Usage: python3 scripts/store_shots.py <xcresult attachments dir> <output dir> [ipad]
"""
import json, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "store-assets")
W, H, U, PAD = 1320, 2868, 1.0, False   # U scales every size from the iPhone design

CAPTIONS = {
    "en": ["Sort the squishies!", "Pop an\nUltra Rare!", "Make your\nown squishy!", "132 squishies\nto collect",
           "8 worlds\n500+ levels", "New challenges\nevery day"],
    "ja": ["スクイーズをならべよう！", "カプセルから\nウルトラレア！", "じぶんだけの\nスクイーズをつくろう！", "132しゅるいの\nスクイーズをあつめよう",
           "8つのワールド\n500レベル以上", "まいにち\nあたらしいチャレンジ"],
    "ko": ["말랑이를 정리해요!", "캡슐에서\n울트라 레어!", "나만의 말랑이를\n만들어요!", "말랑이 132종\n모두 모아요",
           "8개의 월드\n500개 이상의 레벨", "매일 새로운\n챌린지"],
    "zh-Hant": ["把捏捏樂分類整理！", "打開扭蛋\n抽中超稀有！", "打造專屬的\n捏捏樂！", "收集 132 款\n捏捏樂",
                "8 個世界\n500+ 關卡", "每天都有\n新挑戰"],
}
NAMES = ["sort", "ultra-rare", "make", "collect", "worlds", "daily"]
# Background (top, bottom) and the dark tint of it for the caption's outline.
LOOKS = [
    ((255, 176, 20), (255, 214, 92), (176, 88, 0)),      # 1 sunny
    ((112, 70, 240), (178, 140, 255), (60, 22, 150)),    # 2 purple
    ((255, 92, 157), (255, 150, 196), (170, 24, 92)),    # 3 pink
    ((20, 190, 150), (120, 230, 195), (0, 105, 80)),     # 4 mint
    ((255, 84, 96), (255, 150, 140), (160, 20, 40)),     # 5 coral
    ((30, 164, 255), (124, 211, 255), (10, 84, 160)),    # 6 sky
]

NOTO = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]
FONTS = {
    "en": [(os.path.join(ASSETS, "Fredoka-Bold.ttf"), 0)],
    "ja": [(p, 0) for p in NOTO] + [("/System/Library/Fonts/ヒラギノ角ゴシック W8.ttc", 0), ("/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc", 0)],
    "ko": [(p, 1) for p in NOTO] + [("/System/Library/Fonts/AppleSDGothicNeo.ttc", 14), ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 6)],
    "zh-Hant": [(p, 3) for p in NOTO] + [("/System/Library/Fonts/PingFang.ttc", 8)],
}
FALLBACK = [("/Library/Fonts/Arial Unicode.ttf", 0), ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0)]


def px(v):
    return round(v * U)


def font(language, size):
    for path, index in FONTS[language] + FALLBACK:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size, index=index)
            except Exception:
                continue
    raise SystemExit(f"no font for {language}")


def background(look, seed):
    top, bottom, _ = look
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    im = im.convert("RGBA")
    r = random.Random(seed)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for _ in range(14):   # soft bubbles
        x, y, s = r.randint(0, W), r.randint(0, H), px(r.randint(30, 140))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, r.randint(25, 55)))
    for _ in range(10):   # sparkles
        x, y, s = r.randint(40, W - 40), r.randint(40, H - 40), px(r.randint(18, 38))
        d.polygon([(x, y - s), (x + s * .28, y - s * .28), (x + s, y), (x + s * .28, y + s * .28), (x, y + s),
                   (x - s * .28, y + s * .28), (x - s, y), (x - s * .28, y - s * .28)], fill=(255, 255, 255, 200))
    im.alpha_composite(ov)
    return im


def caption(im, text, language, ink, top, size):
    """Draws the caption centred, white with a thick outline and a drop of the same ink. Returns its bottom."""
    d = ImageDraw.Draw(im)
    stroke, gap = px(16), px(10)
    size = px(size)
    while True:
        f = font(language, size)
        b = d.multiline_textbbox((0, 0), text, font=f, spacing=gap, align="center", stroke_width=stroke)
        if b[2] - b[0] <= W - px(90) or size <= px(64):
            break
        size -= px(6)
    x = (W - (b[2] - b[0])) / 2 - b[0]
    y = top - b[1]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).multiline_text((x, y + px(14)), text, font=f, fill=ink + (255,), spacing=gap, align="center",
                                         stroke_width=stroke, stroke_fill=ink + (255,))
    im.alpha_composite(layer)
    d = ImageDraw.Draw(im)
    d.multiline_text((x, y), text, font=f, fill=(255, 255, 255), spacing=gap, align="center", stroke_width=stroke, stroke_fill=ink)
    return top + (b[3] - b[1]) + px(14)


def cut(shot, box):
    """A part of a raw screen; the box is in fractions of the screen (left, top, right, bottom)."""
    w, h = shot.size
    return shot.crop((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)))


def card(picture, width, radius=80, border=20, tilt=0.0, round_=False):
    """A white-edged card (or a round one) holding the picture, with its soft shadow, as (card, shadow)."""
    width, radius, border = px(width), px(radius), px(border)
    height = round(picture.height * width / picture.width)
    picture = picture.convert("RGB").resize((width, height), Image.LANCZOS)
    full = Image.new("RGBA", (width + 2 * border, height + 2 * border), (0, 0, 0, 0))
    mask = Image.new("L", (width, height), 0)
    if round_:
        ImageDraw.Draw(full).ellipse([0, 0, full.width - 1, full.height - 1], fill=(255, 255, 255, 255))
        ImageDraw.Draw(mask).ellipse([0, 0, width - 1, height - 1], fill=255)
    else:
        ImageDraw.Draw(full).rounded_rectangle([0, 0, full.width - 1, full.height - 1], radius=radius + border, fill=(255, 255, 255, 255))
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, width - 1, height - 1], radius=radius, fill=255)
    full.paste(picture, (border, border), mask)
    if tilt:
        full = full.rotate(tilt, expand=True, resample=Image.BICUBIC)
    shadow = Image.new("RGBA", full.size, (0, 0, 0, 0))
    shadow.putalpha(full.split()[3].point(lambda a: int(a * 0.35)))
    pad = px(60)
    wide = Image.new("RGBA", (full.width + 2 * pad, full.height + 2 * pad), (0, 0, 0, 0))
    wide.paste(shadow, (pad, pad))
    return full, wide.filter(ImageFilter.GaussianBlur(px(26))), pad


def place(im, made, cx, top):
    """Puts a card with its centre at cx and its top edge at top."""
    full, shadow, pad = made
    x = round(cx - full.width / 2)
    im.alpha_composite_safe(shadow, (x - pad, top - pad + px(28)))
    im.alpha_composite_safe(full, (x, top))
    return top + full.height


def _safe(self, other, at):
    """alpha_composite that lets a card run off the edges."""
    x, y = at
    box = (max(0, -x), max(0, -y), min(other.width, self.width - x), min(other.height, self.height - y))
    if box[2] > box[0] and box[3] > box[1]:
        self.alpha_composite(other.crop(box), (max(0, x), max(0, y)))


Image.Image.alpha_composite_safe = _safe

# Where things are on the raw screens, in fractions (left, top, right, bottom): iPhone, then iPad.
BOX = {
    "board":   ((0, 0.068, 1, 0.885), (0.10, 0.15, 0.90, 0.92)),
    "reveal":  ((0.02, 0.06, 0.98, 0.87), (0.14, 0.0, 0.86, 0.35)),
    "name":    ((0.02, 0.06, 0.98, 0.87), (0.01, 0.775, 0.99, 0.965)),
    "make":    ((0.0, 0.135, 1.0, 0.80), (0.10, 0.065, 0.90, 0.78)),
    "step":    ((0.24, 0.165, 0.76, 0.405), (0.333, 0.07, 0.667, 0.32)),
    "book":    ((0, 0.09, 1, 0.92), (0.06, 0.065, 0.94, 0.85)),
    "world":   ((0, 0.27, 1, 0.885), (0.10, 0.17, 0.90, 0.92)),
    "pills":   ((0.03, 0.612, 0.97, 0.676), (0.19, 0.712, 0.80, 0.752)),
    "twist":   ((0.03, 0.082, 0.97, 0.668), (0.225, 0.26, 0.775, 0.70)),
}


def box(name):
    return BOX[name][1 if PAD else 0]


def compose(raw, language, number):
    """Builds picture `number` (1 to 6) from the raw screens of one language."""
    look = LOOKS[number - 1]
    ink = look[2]
    text = CAPTIONS[language][number - 1]
    im = background(look, number)
    mid = W / 2
    full = 1180 if not PAD else 1080      # width of a single big card, in iPhone design points

    if number == 1:
        logo = Image.open(os.path.join(ASSETS, "logo@3x.png")).convert("RGBA")
        lw = px(760 if not PAD else 620)
        logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
        halo = Image.new("RGBA", logo.size, (255, 255, 255, 0))
        halo.putalpha(logo.split()[3].filter(ImageFilter.MaxFilter(2 * (px(12) // 2) + 1)).filter(ImageFilter.GaussianBlur(px(6))))
        y = px(80)
        im.alpha_composite(halo, (round(mid - lw / 2), y))
        im.alpha_composite(logo, (round(mid - lw / 2), y))
        y = caption(im, text, language, ink, y + logo.height + px(6), 108) + px(44)
        place(im, card(cut(raw["board"], box("board")), full if not PAD else 900, tilt=-2.5), mid, y)
    elif number == 2:
        y = caption(im, text, language, ink, px(150), 150) + px(70)
        y = place(im, card(cut(raw["reveal"], box("reveal")), full, tilt=2.5), mid, y)
        if PAD:   # on the iPad the squishy's name card sits far below, so it gets a card of its own
            place(im, card(cut(raw["reveal"], box("name")), 960, radius=44, border=16, tilt=-1.5), mid, y + px(36))
    elif number == 3:
        y = caption(im, text, language, ink, px(150), 150) + px(60)
        # Two round steps (pour, face), then the dressed squishy with its tray of parts.
        size = 400 if not PAD else 330
        left = card(cut(raw["make1"], box("step")).resize((600, 600)), size, round_=True, tilt=0)
        right = card(cut(raw["make2"], box("step")).resize((600, 600)), size, round_=True, tilt=0)
        off = px(size * 0.66)
        bottom = place(im, left, mid - off, y)
        place(im, right, mid + off, y)
        # An arrow between the two steps.
        d = ImageDraw.Draw(im)
        ay, s = y + left[0].height // 2, px(46)
        d.polygon([(mid - s * .5, ay - s), (mid + s * .7, ay), (mid - s * .5, ay + s)], fill=(255, 255, 255, 255))
        place(im, card(cut(raw["make3"], box("make")), full, tilt=-2.0), mid, bottom + px(40))
    elif number == 4:
        y = caption(im, text, language, ink, px(150), 150) + px(70)
        place(im, card(cut(raw["book"], box("book")), full, tilt=2.5), mid, y)
    elif number == 5:
        y = caption(im, text, language, ink, px(150), 150) + px(64)
        small = 596 if not PAD else 440
        tilts = [-2.5, 2.0, 2.0, -2.5]
        cards = [card(cut(raw[f"world{i + 1}"], box("world")), small, radius=56, border=16, tilt=tilts[i]) for i in range(4)]
        off = px(small * 0.54)
        for row in range(2):
            a, b = cards[row * 2], cards[row * 2 + 1]
            low = max(place(im, a, mid - off, y), place(im, b, mid + off, y))
            y = low + px(30)
    else:
        y = caption(im, text, language, ink, px(150), 150) + px(64)
        y = place(im, card(cut(raw["home"], box("pills")), full, radius=44, border=16, tilt=-1.5), mid, y) + px(40)
        twist = box("twist")
        if not PAD and language == "zh-Hant":   # its card is shorter, so the line under the stickers sits higher
            twist = twist[:3] + (0.642,)
        place(im, card(cut(raw["twist"], twist), full, tilt=1.5), mid, y)
    return im.convert("RGB")


def main():
    global W, H, U, PAD
    src, out = sys.argv[1], sys.argv[2]
    if len(sys.argv) > 3 and sys.argv[3] == "ipad":
        W, H, U, PAD = 2064, 2752, 2064 / 1320, True
    manifest = json.load(open(os.path.join(src, "manifest.json")))
    raws = {}
    for test in manifest:
        for a in test.get("attachments", []):
            name = a.get("suggestedHumanReadableName", "")
            if not name.startswith("store-"):
                continue
            # store-<language>-<key>_... ; the language may hold a hyphen (zh-Hant)
            stem = name.split("_")[0][len("store-"):]
            language = next((l for l in sorted(CAPTIONS, key=len, reverse=True) if stem.startswith(l + "-")), None)
            if language:
                raws.setdefault(language, {})[stem[len(language) + 1:]] = os.path.join(src, a["exportedFileName"])
    made = 0
    for language, files in sorted(raws.items()):
        raw = {key: Image.open(path).convert("RGB") for key, path in files.items()}
        os.makedirs(os.path.join(out, language), exist_ok=True)
        for number in range(1, 7):
            try:
                picture = compose(raw, language, number)
            except KeyError as missing:
                print(f"{language} picture {number}: raw screen {missing} is missing")
                continue
            path = os.path.join(out, language, f"{number}-{NAMES[number - 1]}.png")
            picture.save(path)
            made += 1
            print(path)
    print(f"{made} screenshots")
    if made == 0:
        raise SystemExit("no store pictures found")


if __name__ == "__main__":
    main()
