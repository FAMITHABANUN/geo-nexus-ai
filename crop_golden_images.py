
from pathlib import Path
from PIL import Image

# Original collage location
source = Path.home() / "Downloads" / "Golden_Geology.webp"

# GEO NEXUS image destination
output = (
    Path(__file__).parent
    / "frontend"
    / "public"
    / "images"
    / "geology"
)

if not source.exists():
    raise FileNotFoundError(
        f"Original image not found: {source}"
    )

output.mkdir(parents=True, exist_ok=True)

image = Image.open(source).convert("RGB")
width, height = image.size

# Original collage: 3 columns x 2 rows
x = [0, width // 3, (2 * width) // 3, width]
y = [0, height // 2, height]

filenames = [
    "knowledge-graph.webp",
    "geo-assistant.webp",
    "reports.webp",
    "user-management.webp",
    "settings.webp",
    "geology-texture.webp",
]

for row in range(2):
    for col in range(3):
        index = row * 3 + col

        left = x[col] + (2 if col > 0 else 0)
        right = x[col + 1] - (2 if col < 2 else 0)
        top = y[row] + (2 if row > 0 else 0)
        bottom = y[row + 1] - (2 if row < 1 else 0)

        cropped = image.crop((left, top, right, bottom))

        destination = output / filenames[index]

        cropped.save(
            destination,
            "WEBP",
            quality=95,
            method=6
        )

        print(f"Created: {destination}")

print("\nSUCCESS: All six original illustrations are ready!")
