# CFB Stat Game 2.0

A standalone redesign of the CFB Stat Game. The old Streamlit app and original repository are unchanged; this repository is a separate import of the original, including the workbook and historical recaps.

## Update the scores
1. Continue the existing Excel workflow. Recalculate and save `Stat Upload.xlsx` in Excel so formula values are cached.
2. Replace the workbook in this repository (not the old one).
3. The GitHub Pages workflow builds the static app from the workbook and deploys it. Monitor the **Actions** tab.

The scoreboard uses the workbook's existing calculated scores, with lower scores ranking higher. Unscored selections are not counted. The submission link uses the existing Google Form, so submitting a pick here is a real submission.

## Local development
Install Python 3 and openpyxl, PyMuPDF, and Pillow:
```sh
python -m pip install openpyxl==3.1.5 PyMuPDF==1.26.6 Pillow==12.0.0
python scripts/build_site.py --output docs
python -m http.server 8000 --directory docs
```
Open `http://localhost:8000`. Change `site/index.template.html` to edit the app. The workbook is never modified by the build.

## CFB Chaos

Upload the weekly recap PDF to `assets/recaps/` as before (for example, `Week 15 Recap.pdf` or `Bowls Recap.pdf`). The deployment automatically renders image-dominant collage pages into a full-size WebP slideshow and smaller thumbnails. The original PDF and its collage order stay intact. Text-heavy standings and write-up pages are excluded. The gallery opens with the newest recap and supports filtering by week. The masthead also rotates individual embedded recap photos behind a dark gradient. The individual photos were hand-selected from all 15 weekly recaps; the crop coordinates live in `site/header_crops.json` because many PDF collage pages are flattened into image strips. To add more header photos, upload individual JPG, PNG, or WebP pictures to `assets/header-photos/`, or add reviewed crop coordinates for another recap page. The full collage gallery still updates automatically for new recap PDFs. The header is static when reduced motion is enabled and can be paused.

The published site is generated in `dist/` by GitHub Actions. The checked-in `docs/index.html` is an older standalone snapshot; run the local build above to regenerate `docs/` with the complete gallery and current workbook.
