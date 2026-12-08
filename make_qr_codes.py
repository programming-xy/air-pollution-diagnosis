"""Regenerate paper-ready QR codes for the public Chinese and English links.

Run after installing qrcode[pil]: python make_qr_codes.py
"""

from pathlib import Path

import qrcode
from qrcode.image.svg import SvgPathImage


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "qr_codes"
LINKS = {
    "zh": "https://air-pollution-diagnosis-emergency.streamlit.app/",
    "en": "https://air-pollution-diagnosis-emergency.streamlit.app/?lang=en",
}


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
        stem = OUTPUT / f"air_pollution_diagnosis_{language}"
        qr.make_image(fill_color="black", back_color="white").save(stem.with_suffix(".png"))
        qr.make_image(image_factory=SvgPathImage).save(stem.with_suffix(".svg"))
        print(language, url)


if __name__ == "__main__":
    main()
