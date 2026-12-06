from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).parent
OUT = ROOT / "media" / "promo-frames"
OUT.mkdir(parents=True, exist_ok=True)
SOURCE = ROOT / "media" / "agent-ia-promo-background.png"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
SIZE = (1080, 1920)

SCENES = [
    ("AGENT IA · INTELLIGENCE COMMERCIALE", "L’information\nne manque pas.", "L’avance, oui."),
    ("LES DONNÉES DU GROUPE, EN ACTION", "Chaque signal devient\nune opportunité\nà travailler.", ""),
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
    frame = base.copy()
    overlay = Image.new("RGBA", SIZE, (6, 25, 35, 0))
    pixels = overlay.load()
    for y in range(SIZE[1]):
        alpha = int(165 + 56 * (1 - abs(y / SIZE[1] - .5) * 2))
        for x in range(SIZE[0]):
            pixels[x, y] = (6, 25, 35, alpha)
    frame = Image.alpha_composite(frame.convert("RGBA"), overlay)
    canvas = ImageDraw.Draw(frame)
    canvas.rounded_rectangle((68, 132, 88, 152), radius=10, fill=(151, 239, 223, 255))
    canvas.text((102, 127), kicker, fill=(151, 239, 223, 255), font=font(22), spacing=2)
    canvas.multiline_text((68, 300), headline, fill=(255, 255, 255, 255), font=font(69), spacing=6)
    if copy:
        canvas.multiline_text((72, 805), copy, fill=(221, 241, 236, 255), font=font(36), spacing=8)
    canvas.line((70, 1675, 1010, 1675), fill=(151, 239, 223, 145), width=2)
    canvas.text((70, 1720), "Doctolead Agent", fill=(151, 239, 223, 255), font=font(31))
    canvas.text((70, 1763), "AGENT IA · VOTRE AVANTAGE COMMERCIAL", fill=(210, 225, 221, 255), font=font(18))
    canvas.text((1010, 1763), f"0{number}", fill=(151, 239, 223, 255), font=font(18), anchor="ra")
    frame.convert("RGB").save(OUT / f"scene-{number:02d}.png", quality=96)

print(f"Rendered {len(SCENES)} frames to {OUT}")
