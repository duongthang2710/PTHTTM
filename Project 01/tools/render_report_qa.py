"""Contact sheets for visual QA of the compiled Project 01 report."""

import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
temp = root / "tmp/pdfs/project-report"
temp.mkdir(parents=True, exist_ok=True)
pdf = root / "reports/Project01_CT_03_ThangDT.752.pdf"
subprocess.run(
    ["pdftoppm", "-r", "80", "-png", str(pdf), str(temp / "page")], check=True
)
pages = sorted(temp.glob("page-*.png"))
for offset in range(0, len(pages), 9):
    sheet = Image.new("RGB", (1260, 1800), "#dce2e5")
    for index, path in enumerate(pages[offset : offset + 9]):
        page = Image.open(path).convert("RGB")
        page.thumbnail((400, 560))
        x = (index % 3) * 420 + 10
        y = (index // 3) * 600 + 25
        sheet.paste(page, (x, y))
        ImageDraw.Draw(sheet).text(
            (x, y - 18), f"Page {offset + index + 1}", fill="black"
        )
    sheet.save(temp / f"contact-{offset // 9 + 1:02d}.jpg", quality=93)
print("Rendered", len(pages), "pages and created contact sheets:", temp)
