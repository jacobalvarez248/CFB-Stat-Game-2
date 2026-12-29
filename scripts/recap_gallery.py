"""Render the actual image-dominant collage pages in each weekly recap."""
from pathlib import Path
import re
from urllib.parse import quote

import pymupdf
from PIL import Image


def week_number(week):
    return 17 if week == "Bowls" else int(week.split()[-1])


def render_gallery(recap_dir: Path, output: Path, repo: str, header_photos: list | None = None):
    """Generate WebP slides and thumbnails, leaving the PDFs unchanged.

    The existing recaps have a text-heavy intro and results, followed by
    image-only or image-dominant collage pages. Only those pages are included.
    The image bounding boxes trim unused paper margin, not any image content.
    """
    gallery_dir = output / "gallery"
    gallery_dir.mkdir(parents=True, exist_ok=True)
    for old in gallery_dir.glob("*-p*.webp"):
        old.unlink()
    slides = []
    photo_dir = output / "header-photos"
    if header_photos is not None:
        photo_dir.mkdir(parents=True, exist_ok=True)
        for old in photo_dir.glob("*.webp"):
            old.unlink()
    seen_photos = set()
    for pdf in sorted(recap_dir.glob("*.pdf")):
        match = re.match(r"^(Week \d+|Bowls)\b", pdf.name, re.I)
        if not match:
            continue
        week = match.group(1).title()
        if week != "Bowls" and not 1 <= week_number(week) <= 16:
            continue
        wp = "bowls" if week == "Bowls" else f"week-{week_number(week):02d}"
        group = []
        with pymupdf.open(pdf) as doc:
            for i, page in enumerate(doc):
                # A standings chart/graph is never a collage by itself.
                if i == 0 or len(page.get_text().strip()) > 120:
                    continue
                images = page.get_image_info(hashes=header_photos is not None)
                boxes = [pymupdf.Rect(im["bbox"]) & page.rect for im in images]
                boxes = [box for box in boxes if not box.is_empty and box.get_area() > 0]
                if not boxes or sum(b.get_area() for b in boxes) < 0.16 * page.rect.get_area():
                    continue
                bounds = pymupdf.Rect(boxes[0])
                for box in boxes[1:]:
                    bounds |= box
                clip = pymupdf.Rect(bounds.x0 - 3, bounds.y0 - 3,
                                   bounds.x1 + 3, bounds.y1 + 3) & page.rect
                scale = min(1280 / clip.width, 1750 / clip.height, 3)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale),
                                      clip=clip, alpha=False, colorspace=pymupdf.csRGB)
                full = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                key = f"{wp}-p{i+1:02d}"
                full.save(gallery_dir / f"{key}.webp", quality=88, method=4)
                thumb = full.copy()
                thumb.thumbnail((320, 320), Image.Resampling.LANCZOS)
                thumb.save(gallery_dir / f"{key}-thumb.webp", quality=78, method=4)
                # Each picture is extracted at its original placement. Single-image
                # pages may be flattened collages, so do not guess at their borders.
                if header_photos is not None and len(images) > 1:
                    for k, im in enumerate(images, 1):
                        rect = pymupdf.Rect(im["bbox"]) & page.rect
                        digest = im.get("digest")
                        if (rect.is_empty or rect.width < 70 or rect.height < 60
                                or im["width"] < 300 or im["height"] < 180
                                or not .75 <= rect.width / rect.height <= 3.5
                                or (digest is not None and digest in seen_photos)):
                            continue
                        ratio = min(640 / rect.width, 420 / rect.height, 3)
                        pic = page.get_pixmap(matrix=pymupdf.Matrix(ratio, ratio),
                                             clip=rect, alpha=False, colorspace=pymupdf.csRGB)
                        photo = Image.frombytes("RGB", (pic.width, pic.height), pic.samples)
                        filename = f"{key}-i{k:02d}.webp"
                        photo.save(photo_dir / filename, quality=80, method=4)
                        if digest is not None:
                            seen_photos.add(digest)
                        header_photos.append({"src": f"header-photos/{filename}",
                                              "week": week, "page": i + 1})
                group.append({
                    "id": key, "week": week, "page": i + 1,
                    "src": f"gallery/{key}.webp", "thumb": f"gallery/{key}-thumb.webp",
                    "width": full.width, "height": full.height,
                    "pdfUrl": f"https://raw.githubusercontent.com/{repo}/main/assets/recaps/{quote(pdf.name)}",
                })
        for j, slide in enumerate(group, 1):
            slide["ordinal"] = j
            slide["count"] = len(group)
            slides.append(slide)
    # Newest recap first, original collage order within each week.
    return sorted(slides, key=lambda s: (-week_number(s["week"]), s["page"]))
