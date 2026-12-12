"""Create optional, publication-ready QR codes with a small AQ emblem.

Run after make_qr_codes.py. Original QR files are left untouched.
"""

from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent / "qr_codes"
TEAL = "#116A78"


def font_for(size: int) -> ImageFont.FreeTypeFont:
    for path in (Path("C:/Windows/Fonts/arialbd.ttf"),
                 Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def create_png(source: Path, destination: Path) -> None:
    with Image.open(source) as original:
        image = original.convert("RGB")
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


def create_svg(source: Path, destination: Path) -> None:
    svg = source.read_text(encoding="utf-8")
    match = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
    if not match:
        raise ValueError(f"Missing SVG viewBox: {source}")
    width, height = map(float, match.groups())
    x, y = width / 2, height / 2
    overlay = (
        f'<circle cx="{x:g}" cy="{y:g}" r="{width * 0.060:g}" fill="white"/>'
        f'<circle cx="{x:g}" cy="{y:g}" r="{width * 0.053:g}" fill="{TEAL}"/>'
        f'<text x="{x:g}" y="{y:g}" text-anchor="middle" '
        f'dominant-baseline="central" font-family="Arial, DejaVu Sans, sans-serif" '
        f'font-size="{width * 0.048:g}" font-weight="700" fill="white">AQ</text>'
    )
    destination.write_text(svg.replace("</svg>", overlay + "</svg>"), encoding="utf-8")


def main() -> None:
    for language in ("en", "zh"):
        stem = ROOT / f"air_pollution_diagnosis_{language}"
        branded = ROOT / f"air_pollution_diagnosis_{language}_branded"
        create_png(stem.with_suffix(".png"), branded.with_suffix(".png"))
        create_svg(stem.with_suffix(".svg"), branded.with_suffix(".svg"))
        print(branded)


if __name__ == "__main__":
    main()
