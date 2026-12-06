from __future__ import annotations

import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).parent
OUT = ROOT / "media" / "daily-sdr"
OUT.mkdir(parents=True, exist_ok=True)

BACKGROUND = ROOT / "media" / "agent-ia-promo-background.png"
AVATAR = OUT / "doctolead-coach-signal-avatar.png"
OUTPUT = OUT / "daily-sdr-skill-01-signal-v1-silent.mp4"

W, H = 1080, 1920
# The motion language is intentionally stylised / illustrated. Rendering at 12 fps,
# then duplicating to 24 fps in ffmpeg, keeps the file fast to make while retaining
# the hand-drawn feel of the radar and cards.
FPS = 12
DURATION = 42
FRAMES = FPS * DURATION

NAVY = (8, 29, 42)
INK = (14, 43, 53)
PAPER = (244, 250, 248)
AQUA = (151, 239, 223)
AQUA_DARK = (75, 189, 171)
MINT = (211, 255, 243)
ORANGE = (255, 136, 111)
VIOLET = (120, 101, 232)
MUTED = (185, 208, 204)

FONT_REGULAR = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_ITALIC = "/System/Library/Fonts/Supplemental/Arial Italic.ttf"


def font(size: int, bold: bool = False, italic: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_ITALIC if italic else FONT_REGULAR
    return ImageFont.truetype(path, size=size)


def clamp(value: float, low: float = 0, high: float = 1) -> float:
    return max(low, min(high, value))


def smooth(value: float) -> float:
    value = clamp(value)
    return value * value * (3 - 2 * value)


def enter(t: float, start: float, length: float = 0.55) -> float:
    return smooth((t - start) / length)


def leave(t: float, end: float, length: float = 0.4) -> float:
    return 1 - smooth((t - (end - length)) / length)


def scene_alpha(t: float, start: float, end: float) -> float:
    return enter(t, start) * leave(t, end)


def rgba(color: tuple[int, int, int], alpha: float = 1) -> tuple[int, int, int, int]:
    return (*color, int(255 * clamp(alpha)))


def cover(source: Image.Image, size: tuple[int, int]) -> Image.Image:
    ratio = max(size[0] / source.width, size[1] / source.height)
    resized = source.resize((round(source.width * ratio), round(source.height * ratio)), Image.Resampling.LANCZOS)
    x = (resized.width - size[0]) // 2
    y = (resized.height - size[1]) // 2
    return resized.crop((x, y, x + size[0], y + size[1]))


def text(layer: Image.Image, xy: tuple[int, int], value: str, size: int, color: tuple[int, int, int], alpha: float = 1,
         bold: bool = False, anchor: str | None = None, spacing: int = 6, stroke: int = 0) -> None:
    draw = ImageDraw.Draw(layer)
    draw.multiline_text(
        xy,
        value,
        font=font(size, bold=bold),
        fill=rgba(color, alpha),
        spacing=spacing,
        anchor=anchor,
        stroke_width=stroke,
        stroke_fill=rgba(NAVY, alpha * 0.6),
    )


def rounded(layer: Image.Image, box: tuple[float, float, float, float], radius: int, fill: tuple[int, int, int], alpha: float = 1,
            outline: tuple[int, int, int] | None = None, width: int = 1) -> None:
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle(tuple(round(v) for v in box), radius=radius, fill=rgba(fill, alpha), outline=rgba(outline, alpha) if outline else None, width=width)


def line(layer: Image.Image, points: list[tuple[float, float]], color: tuple[int, int, int], alpha: float = 1, width: int = 3) -> None:
    ImageDraw.Draw(layer).line([(round(x), round(y)) for x, y in points], fill=rgba(color, alpha), width=width, joint="curve")


def circle(layer: Image.Image, xy: tuple[float, float], radius: float, fill: tuple[int, int, int], alpha: float = 1,
           outline: tuple[int, int, int] | None = None, width: int = 1) -> None:
    x, y = xy
    ImageDraw.Draw(layer).ellipse((round(x - radius), round(y - radius), round(x + radius), round(y + radius)), fill=rgba(fill, alpha), outline=rgba(outline, alpha) if outline else None, width=width)


def draw_radar(layer: Image.Image, cx: float, cy: float, radius: float, sweep: float, alpha: float, progress: float = 1) -> None:
    for factor in (1.0, 0.66, 0.33):
        r = radius * factor * progress
        ImageDraw.Draw(layer).ellipse((cx - r, cy - r, cx + r, cy + r), outline=rgba(AQUA, alpha * (0.25 + factor * 0.35)), width=3)
    line(layer, [(cx - radius * progress, cy), (cx + radius * progress, cy)], AQUA, alpha * 0.28, 2)
    line(layer, [(cx, cy - radius * progress), (cx, cy + radius * progress)], AQUA, alpha * 0.28, 2)
    angle = sweep * math.tau
    ex = cx + math.cos(angle) * radius * progress
    ey = cy + math.sin(angle) * radius * progress
    line(layer, [(cx, cy), (ex, ey)], MINT, alpha, 5)
    blip_angle = 0.65
    bx = cx + math.cos(blip_angle) * radius * 0.53
    by = cy + math.sin(blip_angle) * radius * 0.53
    pulse = 1 + 0.5 * math.sin(sweep * math.tau * 1.6)
    circle(layer, (bx, by), 8 * pulse, AQUA, alpha * 0.18)
    circle(layer, (bx, by), 5, AQUA, alpha)
    circle(layer, (cx, cy), 8, MINT, alpha)


def draw_alert(layer: Image.Image, x: float, y: float, scale: float, alpha: float, p: float) -> None:
    w, h = 140 * scale, 116 * scale
    rounded(layer, (x, y, x + w, y + h), round(20 * scale), PAPER, alpha)
    # Bell / alert illustration drawn from primitives.
    cx, cy = x + 39 * scale, y + 52 * scale
    circle(layer, (cx, cy), 19 * scale, AQUA, alpha * p)
    rounded(layer, (cx - 9 * scale, cy - 8 * scale, cx + 9 * scale, cy + 12 * scale), round(8 * scale), NAVY, alpha * p)
    circle(layer, (cx, cy + 15 * scale), 3.5 * scale, NAVY, alpha * p)
    line(layer, [(cx - 14 * scale, cy + 12 * scale), (cx + 14 * scale, cy + 12 * scale)], NAVY, alpha * p, max(2, round(3 * scale)))
    text(layer, (x + 72 * scale, y + 35 * scale), "CHANGEMENT\nDÉTECTÉ", round(15 * scale), INK, alpha * p, bold=True, spacing=2)


def draw_phone(layer: Image.Image, x: float, y: float, scale: float, alpha: float, p: float) -> None:
    w, h = 105 * scale, 172 * scale
    rounded(layer, (x, y, x + w, y + h), round(16 * scale), PAPER, alpha * p, outline=AQUA, width=max(2, round(3 * scale)))
    rounded(layer, (x + 13 * scale, y + 23 * scale, x + w - 13 * scale, y + h - 27 * scale), round(8 * scale), NAVY, alpha * p)
    dot_y = y + 48 * scale
    for i, c in enumerate((AQUA, ORANGE, AQUA)):
        circle(layer, (x + 25 * scale + i * 26 * scale, dot_y), 5 * scale, c, alpha * p)
    line(layer, [(x + 27 * scale, y + 86 * scale), (x + 72 * scale, y + 86 * scale)], AQUA, alpha * p, max(2, round(3 * scale)))
    line(layer, [(x + 27 * scale, y + 105 * scale), (x + 59 * scale, y + 105 * scale)], AQUA, alpha * p * 0.7, max(2, round(3 * scale)))
    circle(layer, (x + w / 2, y + h - 12 * scale), 3 * scale, AQUA, alpha * p)


def draw_company_card(layer: Image.Image, x: float, y: float, scale: float, alpha: float, p: float) -> None:
    w, h = 285 * scale, 160 * scale
    rounded(layer, (x, y, x + w, y + h), round(22 * scale), PAPER, alpha * p)
    circle(layer, (x + 42 * scale, y + 45 * scale), 19 * scale, AQUA, alpha * p)
    line(layer, [(x + 30 * scale, y + 46 * scale), (x + 54 * scale, y + 46 * scale)], NAVY, alpha * p, max(2, round(3 * scale)))
    line(layer, [(x + 42 * scale, y + 34 * scale), (x + 42 * scale, y + 58 * scale)], NAVY, alpha * p, max(2, round(3 * scale)))
    text(layer, (x + 78 * scale, y + 29 * scale), "NOUVEAU SIGNAL", round(15 * scale), INK, alpha * p, bold=True)
    text(layer, (x + 78 * scale, y + 56 * scale), "Projet / recrutement\n/ investissement", round(15 * scale), (64, 91, 96), alpha * p, spacing=2)
    line(layer, [(x + 24 * scale, y + 127 * scale), (x + w - 24 * scale, y + 127 * scale)], (210, 225, 221), alpha * p, 2)
    text(layer, (x + 24 * scale, y + 136 * scale), "FAIT RÉCENT · À QUALIFIER", round(11 * scale), AQUA_DARK, alpha * p, bold=True)


def draw_chat(layer: Image.Image, x: float, y: float, width: float, alpha: float, p: float) -> None:
    h = 270
    rounded(layer, (x, y, x + width, y + h), 28, PAPER, alpha * p)
    # Little conversation pointer.
    ImageDraw.Draw(layer).polygon([(round(x + 44), round(y + h)), (round(x + 73), round(y + h)), (round(x + 52), round(y + h + 30))], fill=rgba(PAPER, alpha * p))
    text(layer, (x + 30, y + 29), "OUVERTURE DE CALL", 16, AQUA_DARK, alpha * p, bold=True)
    text(layer, (x + 30, y + 70), "« J'ai vu ce signal.\nQu'est-ce que cela change\npour votre équipe\naujourd'hui ? »", 29, INK, alpha * p, bold=True, spacing=5)


def draw_skill_card(layer: Image.Image, x: float, y: float, alpha: float, p: float) -> None:
    w, h = 470, 620
    rounded(layer, (x, y, x + w, y + h), 33, (17, 55, 67), alpha * p, outline=AQUA, width=3)
    rounded(layer, (x + 27, y + 26, x + 187, y + 64), 19, AQUA, alpha * p)
    text(layer, (x + 44, y + 37), "SKILL #01", 16, NAVY, alpha * p, bold=True)
    text(layer, (x + 30, y + 99), "SIGNAL\nRADAR", 56, PAPER, alpha * p, bold=True, spacing=0)
    draw_radar(layer, x + 236, y + 312, 115, (p * 1.8) % 1, alpha * p, min(1, p * 2))
    text(layer, (x + 31, y + 456), "1 MIN DE RECHERCHE", 17, AQUA, alpha * p, bold=True)
    text(layer, (x + 31, y + 488), "Un angle légitime.\nUn call plus utile.", 25, PAPER, alpha * p, bold=True, spacing=5)
    rounded(layer, (x + 30, y + 558, x + w - 30, y + 595), 18, AQUA, alpha * p)
    text(layer, (x + w / 2, y + 576), "INVOQUÉ", 15, NAVY, alpha * p, bold=True, anchor="mm")


def draw_xp(layer: Image.Image, x: float, y: float, alpha: float, p: float) -> None:
    rounded(layer, (x, y, x + 400, y + 184), 28, PAPER, alpha * p)
    text(layer, (x + 28, y + 28), "SKILL VALIDÉ", 16, AQUA_DARK, alpha * p, bold=True)
    text(layer, (x + 27, y + 59), "+100 XP", 54, INK, alpha * p, bold=True)
    text(layer, (x + 28, y + 127), "NIVEAU 1 · EXPLORATEUR\nDU SIGNAL", 17, (81, 103, 107), alpha * p, bold=True, spacing=2)
    for i in range(5):
        fill = AQUA if i == 0 else (217, 231, 227)
        rounded(layer, (x + 27 + i * 67, y + 160, x + 76 + i * 67, y + 170), 5, fill, alpha * p)
    # A few animated spark lines.
    for i, angle in enumerate((0.12, 1.6, 2.8, 4.0, 5.15)):
        r1 = 60 + 8 * math.sin(p * math.tau + i)
        r2 = r1 + 18 * p
        cx, cy = x + 324, y + 70
        line(layer, [(cx + math.cos(angle) * r1, cy + math.sin(angle) * r1), (cx + math.cos(angle) * r2, cy + math.sin(angle) * r2)], ORANGE, alpha * p, 3)


def dim_background(frame: Image.Image, amount: int = 150) -> None:
    overlay = Image.new("RGBA", (W, H), (*NAVY, amount))
    frame.alpha_composite(overlay)


def draw_header(layer: Image.Image, t: float) -> None:
    # Top mark, permanently visible after first frames.
    a = clamp(t / 0.45)
    circle(layer, (75, 87), 10, AQUA, a)
    text(layer, (102, 70), "DOCTOLEAD ACADEMY", 21, PAPER, a, bold=True)
    text(layer, (102, 101), "1 MINUTE SDR · SKILL DU JOUR", 13, AQUA, a, bold=True)
    line(layer, [(67, 140), (1015, 140)], AQUA, a * 0.54, 2)


def draw_footer(layer: Image.Image, alpha: float = 0.8) -> None:
    line(layer, [(66, 1780), (1015, 1780)], AQUA, alpha * 0.66, 2)
    text(layer, (68, 1807), "LEARN · CALL · REPEAT", 15, AQUA, alpha, bold=True)
    text(layer, (1014, 1807), "01 / 10", 15, PAPER, alpha, bold=True, anchor="ra")


def blend_in(frame: Image.Image, layer: Image.Image) -> None:
    frame.alpha_composite(layer)


def draw_avatar(frame: Image.Image, avatar: Image.Image, t: float, scene: int) -> None:
    # avatar is resized once before the render loop; only its position moves per frame.
    w, h = avatar.size
    x = 455 + round(9 * math.sin(t * 0.65))
    y = 592 + round(6 * math.sin(t * 1.1))
    frame.alpha_composite(avatar, (x, y))


def scene_for(t: float) -> int:
    if t < 5.5:
        return 1
    if t < 12.2:
        return 2
    if t < 20.5:
        return 3
    if t < 28.8:
        return 4
    if t < 36.4:
        return 5
    return 6


def render_frame(index: int, background: Image.Image, avatar: Image.Image) -> Image.Image:
    t = index / FPS
    # Subtle camera drift over the existing DoctoLead landscape / data network.
    bx = round((background.width - W) * (0.46 + 0.13 * math.sin(t * 0.13)))
    by = round((background.height - H) * (0.26 + 0.08 * math.cos(t * 0.11)))
    frame = background.crop((bx, by, bx + W, by + H)).convert("RGBA")
    dim_background(frame, 173)

    scene = scene_for(t)
    draw_avatar(frame, avatar, t, scene)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_header(layer, t)
    draw_footer(layer)

    # Scene 1 — Introduce the daily card and radar metaphor.
    if scene == 1:
        a = scene_alpha(t, 0, 5.5)
        p = enter(t, 0.2, 0.65)
        rounded(layer, (68, 205, 312, 247), 21, AQUA, a)
        text(layer, (89, 217), "SKILL DU JOUR · 01", 16, NAVY, a, bold=True)
        text(layer, (65, 304 - (1 - p) * 28), "LE\nSIGNAL", 86, PAPER, a, bold=True, spacing=-5)
        text(layer, (70, 499), "Repérer la raison\nd'appeler.", 35, MINT, a, bold=True, spacing=5)
        draw_radar(layer, 260, 810, 133, (t * 0.24) % 1, a, p)
        text(layer, (122, 1008), "Ne pars pas d'une liste.\nPars d'un changement.", 23, PAPER, a * 0.95, bold=True, spacing=4)

    # Scene 2 — Use a callout that changes, instead of a generic list.
    elif scene == 2:
        a = scene_alpha(t, 5.5, 12.2)
        p = enter(t, 5.55, 0.55)
        text(layer, (67, 231), "LE RÉFLEXE SDR", 18, AQUA, a, bold=True)
        text(layer, (64, 296 - (1 - p) * 25), "N'APPELLE PAS\nPAR HASARD.", 57, PAPER, a, bold=True, spacing=3)
        text(layer, (68, 476), "Appelle parce que\nquelque chose a changé.", 31, MINT, a, bold=True, spacing=5)
        draw_alert(layer, 70, 715, 1.18, a, p)
        draw_phone(layer, 247, 681, 0.9, a, p)
        # animated connection line
        q = clamp((t - 6.35) / 1.2)
        line(layer, [(143, 880), (143 + 244 * q, 880)], AQUA, a * 0.75, 4)
        circle(layer, (143 + 244 * q, 880), 7, ORANGE, a)
        text(layer, (68, 944), "CHANGEMENT", 17, AQUA, a, bold=True)
        text(layer, (68, 977), "→ conversation possible", 22, PAPER, a, bold=True)

    # Scene 3 — Examples of good observed signals.
    elif scene == 3:
        a = scene_alpha(t, 12.2, 20.5)
        p = enter(t, 12.2, 0.65)
        text(layer, (67, 225), "CHERCHE UN FAIT RÉCENT", 18, AQUA, a, bold=True)
        text(layer, (65, 288), "UN SIGNAL =\nUN CHANGEMENT.", 55, PAPER, a, bold=True, spacing=3)
        draw_company_card(layer, 68, 494, 1, a, p)
        examples = [("Nouveau projet", AQUA), ("Recrutement", ORANGE), ("Investissement", VIOLET), ("Appel d'offres", AQUA)]
        for i, (label, color) in enumerate(examples):
            q = clamp((t - (13.0 + i * 0.55)) / 0.45)
            yy = 706 + i * 76
            circle(layer, (90, yy), 10, color, a * q)
            text(layer, (118, yy - 12), label, 25, PAPER, a * q, bold=True)
        text(layer, (68, 1063), "Le signal ouvre une question.\nIl ne prouve jamais le besoin.", 22, MINT, a, bold=True, spacing=4)

    # Scene 4 — Concrete execution loop.
    elif scene == 4:
        a = scene_alpha(t, 20.5, 28.8)
        p = enter(t, 20.5, 0.65)
        text(layer, (66, 222), "AVANT LE CALL", 18, AQUA, a, bold=True)
        text(layer, (64, 286), "FAIT → QUESTION\n→ CONVERSATION", 48, PAPER, a, bold=True, spacing=4)
        steps = [("01", "Trouve le fait", "un changement concret"), ("02", "Vérifie", "qu'il est récent"), ("03", "Transforme", "en question ouverte")]
        for i, (no, title, copy) in enumerate(steps):
            q = clamp((t - (21.2 + i * 0.75)) / 0.42)
            y = 520 + i * 154
            rounded(layer, (67, y, 435, y + 117), 22, PAPER, a * q)
            rounded(layer, (86, y + 22, 137, y + 73), 15, AQUA if i != 1 else ORANGE, a * q)
            text(layer, (111, y + 48), no, 16, NAVY, a * q, bold=True, anchor="mm")
            text(layer, (158, y + 22), title, 24, INK, a * q, bold=True)
            text(layer, (158, y + 58), copy, 18, (81, 104, 108), a * q)
        draw_radar(layer, 248, 1070, 88, (t * 0.36) % 1, a, p)

    # Scene 5 — Call opener demonstrated as a hand-drawn chat callout.
    elif scene == 5:
        a = scene_alpha(t, 28.8, 36.4)
        p = enter(t, 28.8, 0.65)
        text(layer, (67, 220), "OUVRE LA DISCUSSION", 18, AQUA, a, bold=True)
        text(layer, (64, 282), "UNE QUESTION,\nPAS UNE SUPPOSITION.", 49, PAPER, a, bold=True, spacing=4)
        draw_chat(layer, 66, 500, 445, a, p)
        draw_phone(layer, 124, 874, 0.78, a, clamp((t - 30.3) / 0.5))
        text(layer, (253, 904), "Le prospect complète\nl'histoire avec ses mots.", 22, MINT, a, bold=True, spacing=4)

    # Scene 6 — The collection-card reward.
    else:
        a = scene_alpha(t, 36.4, 42)
        p = enter(t, 36.4, 0.55)
        text(layer, (66, 218), "OUTIL À INVOQUER", 18, AQUA, a, bold=True)
        draw_skill_card(layer, 66, 286, a, p)
        draw_xp(layer, 67, 982, a, clamp((t - 38.2) / 0.55))
        text(layer, (66, 1228), "TROUVE LE SIGNAL.\nLANCE LA CONVERSATION.", 33, PAPER, a, bold=True, spacing=5)
        text(layer, (67, 1329), "À demain pour le Skill #02.", 20, MINT, a, bold=True)

    blend_in(frame, layer)
    return frame


def main() -> None:
    if not BACKGROUND.exists() or not AVATAR.exists():
        raise SystemExit("Missing background or avatar asset.")
    source_background = Image.open(BACKGROUND).convert("RGB")
    background = cover(source_background, (round(W * 1.10), round(H * 1.10)))
    avatar_source = Image.open(AVATAR).convert("RGBA")
    avatar = avatar_source.resize((646, round(avatar_source.height * 646 / avatar_source.width)), Image.Resampling.LANCZOS)
    command = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-r", "24", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUTPUT),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        for index in range(FRAMES):
            frame = render_frame(index, background, avatar).convert("RGB")
            process.stdin.write(frame.tobytes())
            if index % FPS == 0:
                print(f"rendered {index // FPS:02d}/{DURATION}s", flush=True)
    finally:
        if process.stdin:
            process.stdin.close()
    if process.wait() != 0:
        raise SystemExit("ffmpeg failed while rendering the video")
    print(OUTPUT)


if __name__ == "__main__":
    main()
