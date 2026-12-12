"""Regenerate the publication QR codes with an AQ emblem.

Run after installing qrcode[pil]: python make_qr_codes.py
"""

from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont
import qrcode
from qrcode.image.svg import SvgPathImage


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "qr_codes"
TEAL = "#116A78"
LINKS = {
    "zh": "https://air-pollution-diagnosis-emergency.streamlit.app/",
    "en": "https://air-pollution-diagnosis-emergency.streamlit.app/?lang=en",
}


def font_for(size: int) -> ImageFont.FreeTypeFont:
    for path in (Path("C:/Windows/Fonts/arialbd.ttf"),
                 Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def create_png(qr: qrcode.QRCode, destination: Path) -> None:
    image: Image.Image = qr.make_image(fill_color="black", back_color="white").get_image().convert("RGB")
    width, height = image.size
    center = (width // 2, height // 2)
    outer_radius = round(width * 0.060)
    inner_radius = round(width * 0.053)
    draw = ImageDraw.Draw(image)
    for radius, fill in ((outer_radius, "white"), (inner_radius, TEAL)):
        draw.ellipse((center[0] - radius, center[1] - radius,
                      center[0] + radius, center[1] + radius), fill=fill)
    draw.text(center, "AQ", font=font_for(round(width * 0.048)),
              fill="white", anchor="mm")
    image.save(destination, format="PNG", optimize=True)


def create_svg(qr: qrcode.QRCode, destination: Path) -> None:
    svg = qr.make_image(image_factory=SvgPathImage).to_string().decode("utf-8")
    match = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
    if not match:
        raise ValueError("Generated QR code has no SVG viewBox")
    width, height = map(float, match.groups())
    x, y = width / 2, height / 2
    overlay = (
        f'<circle cx="{x:g}" cy="{y:g}" r="{width * 0.060:g}" fill="white"/>'
        f'<circle cx="{x:g}" cy="{y:g}" r="{width * 0.053:g}" fill="{TEAL}"/>'
        f'<text x="{x:g}" y="{y:g}" text-anchor="middle" '
        f'dominant-baseline="central" font-family="Arial, DejaVu Sans, sans-serif" '
        f'font-size="{width * 0.048:g}" font-weight="700" fill="white">AQ</text>'
    )
    destination.write_text(
        "<?xml version='1.0' encoding='UTF-8'?>\n"
        + svg.replace("</svg>", overlay + "</svg>"),
        encoding="utf-8",
    )


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    for language, url in LINKS.items():
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=16,
            border=4,
        )
        qr.add_data(url)
        qr.make(fit=True)
        stem = OUTPUT / f"air_pollution_diagnosis_{language}_branded"
        create_png(qr, stem.with_suffix(".png"))
        create_svg(qr, stem.with_suffix(".svg"))
        print(language, url)


if __name__ == "__main__":
    main()
