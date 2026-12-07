"""Рендер демонстрационной переписки в картинку в стиле Telegram-чата.

Запуск: python scripts/render_dialog_image.py
Итог сохраняется в docs/dialog_screenshot.png
"""

import asyncio
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFont

from examples.demo_dialog import build_dialog

WIDTH = 820
MARGIN = 24
BUBBLE_PAD_X = 14
BUBBLE_PAD_Y = 10
BUBBLE_RADIUS = 16
MAX_TEXT_WIDTH = 520  # px для переноса строк
LINE_HEIGHT = 26
GAP = 10

BG = (14, 22, 33)          # тёмный фон мессенджера
USER_BG = (43, 82, 120)    # пузырь участника
BOT_BG = (24, 37, 51)      # пузырь бота
USER_FG = (230, 238, 245)
BOT_FG = (210, 220, 230)
ACCENT = (82, 148, 210)


def load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def text_width(draw: ImageDraw.ImageDraw, text: str, font) -> int:
    return int(draw.textlength(text, font=font))


def wrap_line(draw: ImageDraw.ImageDraw, line: str, font) -> list[str]:
    """Перенос строки по ширине MAX_TEXT_WIDTH."""
    words = line.split(" ")
    out: list[str] = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(draw, trial, font) <= MAX_TEXT_WIDTH:
            cur = trial
        else:
            if cur:
                out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out or [""]


def main() -> None:
    turns = asyncio.run(build_dialog())
    font = load_font(19)
    title_font = load_font(22)

    # сначала измеряем высоту
    probe = ImageDraw.Draw(Image.new("RGB", (WIDTH, 10)))
    wrapped: list[tuple[str, list[str]]] = []
    total_h = 78  # шапка
    for who, text in turns:
        lines: list[str] = []
        for raw in text.splitlines() or [""]:
            lines.extend(wrap_line(probe, raw, font))
        wrapped.append((who, lines))
        total_h += len(lines) * LINE_HEIGHT + 2 * BUBBLE_PAD_Y + GAP
    total_h += MARGIN

    img = Image.new("RGB", (WIDTH, total_h), BG)
    draw = ImageDraw.Draw(img)

    # шапка
    draw.text((MARGIN, 20), "Бот закупочной группы «Рыба и морепродукты»",
              font=title_font, fill=ACCENT)
    draw.line((MARGIN, 56, WIDTH - MARGIN, 56), fill=(40, 55, 72), width=1)

    y = 78
    for who, lines in wrapped:
        bg = USER_BG if who == "user" else BOT_BG
        fg = USER_FG if who == "user" else BOT_FG
        w_text = max(text_width(draw, ln, font) for ln in lines)
        bubble_w = w_text + 2 * BUBBLE_PAD_X
        bubble_h = len(lines) * LINE_HEIGHT + 2 * BUBBLE_PAD_Y
        x0 = WIDTH - MARGIN - bubble_w if who == "user" else MARGIN
        draw.rounded_rectangle((x0, y, x0 + bubble_w, y + bubble_h),
                               radius=BUBBLE_RADIUS, fill=bg)
        ty = y + BUBBLE_PAD_Y
        for ln in lines:
            draw.text((x0 + BUBBLE_PAD_X, ty), ln, font=font, fill=fg)
            ty += LINE_HEIGHT
        y += bubble_h + GAP

    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "docs", "dialog_screenshot.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out, optimize=True)
    print("saved:", out, img.size)


if __name__ == "__main__":
    main()
