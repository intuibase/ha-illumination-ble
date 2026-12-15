"""Draw an original, simple string-lights icon. Development-only Pillow dependency."""

from pathlib import Path
from PIL import Image, ImageDraw

target = Path(__file__).resolve().parents[1] / "custom_components/illumination_ble/brand"
target.mkdir(parents=True, exist_ok=True)
scale = 4
image = Image.new("RGBA", (256 * scale, 256 * scale), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)
def coords(values):
    return tuple(round(value * scale) for value in values)

draw.rounded_rectangle(coords((10, 10, 246, 246)), radius=48 * scale, fill="#183a2e")
wire = [(x, 65 + 0.0036 * (x - 128) ** 2) for x in range(35, 223)]
draw.line([coords(point) for point in wire], fill="#99bba3", width=5 * scale)
for x, length in ((65, 30), (128, 62), (191, 30)):
    start = 65 + 0.0036 * (x - 128) ** 2
    y = start + length
    draw.line([coords((x, start)), coords((x, y))], fill="#99bba3", width=4 * scale)
    draw.rounded_rectangle(coords((x - 9, y - 2, x + 9, y + 11)), radius=3 * scale, fill="#87a58c")
    draw.ellipse(coords((x - 16, y + 7, x + 16, y + 45)), fill="#ead2a2")
    draw.ellipse(coords((x - 8, y + 13, x - 2, y + 26)), fill="#fff3d4")
for x, y, size in ((42, 166, 5), (211, 165, 5), (90, 201, 4), (173, 202, 3)):
    draw.polygon([coords((x, y - size)), coords((x + size, y)), coords((x, y + size)), coords((x - size, y))], fill="#ead2a2")
image.resize((256, 256), Image.Resampling.LANCZOS).save(target / "icon.png")
image.resize((512, 512), Image.Resampling.LANCZOS).save(target / "icon@2x.png")
