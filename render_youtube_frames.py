from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT = ROOT / "media" / "youtube-frames"
OUT.mkdir(parents=True, exist_ok=True)
SOURCE = ROOT / "media" / "agent-ia-youtube-background.png"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
SIZE = (1920, 1080)

SCENES = [
    ("AGENT IA · INTELLIGENCE COMMERCIALE", "L’information ne manque pas.", "L’avance, oui."),
    ("LES DONNÉES DU GROUPE, EN ACTION", "Chaque signal devient\nune opportunité à travailler.", ""),
    ("DÉTECTION EN AMONT", "Projets publics & privés.", "Construction. Rénovation. Immobilier."),
    ("ANALYSE AUTOMATIQUE", "DCE. CCTP.\nCahiers des charges.", "Le besoin devient clair."),
    ("CIRCUIT DE DÉCISION", "Qui appeler ?", "Qui peut faire avancer l’affaire ?"),
    ("POUR VOS SDR", "Le bon contact.\nLe bon angle.\nLa bonne action.", ""),
    ("LE BÉNÉFICE", "Moins de recherche.\nPlus de rendez-vous.\nPlus de pipeline.", ""),
    ("Doctolead Agent", "Nos données,\nvotre avantage.", ""),
]

def font(size):
    return ImageFont.truetype(FONT, size=size)

def cover(image, size):
    ratio = max(size[0] / image.width, size[1] / image.height)
    scaled = image.resize((round(image.width * ratio), round(image.height * ratio)), Image.Resampling.LANCZOS)
    x = (scaled.width - size[0]) // 2
    y = (scaled.height - size[1]) // 2
    return scaled.crop((x, y, x + size[0], y + size[1]))

base = cover(Image.open(SOURCE).convert("RGB"), SIZE)
for number, (kicker, headline, copy) in enumerate(SCENES, start=1):
    frame = base.copy().convert("RGBA")
    shade = Image.new("RGBA", SIZE, (4, 20, 30, 0))
    pixels = shade.load()
    for y in range(SIZE[1]):
        for x in range(SIZE[0]):
            left_bias = max(0, 1 - x / 1120)
            pixels[x, y] = (4, 20, 30, int(70 + 175 * left_bias))
    frame = Image.alpha_composite(frame, shade)
    canvas = ImageDraw.Draw(frame)
    canvas.rounded_rectangle((100, 113, 120, 133), radius=10, fill=(151, 239, 223, 255))
    canvas.text((137, 108), kicker, fill=(151, 239, 223, 255), font=font(21))
    canvas.multiline_text((100, 240), headline, fill=(255, 255, 255, 255), font=font(68), spacing=6)
    if copy:
        canvas.multiline_text((104, 535), copy, fill=(221, 241, 236, 255), font=font(31), spacing=6)
    canvas.line((100, 914, 880, 914), fill=(151, 239, 223, 170), width=2)
    canvas.text((100, 945), "Doctolead Agent", fill=(151, 239, 223, 255), font=font(30))
    canvas.text((100, 984), "AGENT IA · VOTRE AVANTAGE COMMERCIAL", fill=(216, 231, 227, 255), font=font(16))
    canvas.text((1820, 984), f"0{number}", fill=(151, 239, 223, 255), font=font(16), anchor="ra")
    frame.convert("RGB").save(OUT / f"scene-{number:02d}.png", quality=96)

print(f"Rendered {len(SCENES)} YouTube frames to {OUT}")
