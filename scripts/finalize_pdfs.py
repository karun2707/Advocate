"""Set PDF metadata, validate the PDFs, and build the Devpost upload pack.

Usage: python scripts/finalize_pdfs.py
Run after `node scripts/make_pdf.mjs`.
"""
from pathlib import Path
import zipfile

import fitz

ROOT = Path(__file__).resolve().parent.parent
SUBMISSION = ROOT / "submission"

JOBS = [
    (
        SUBMISSION / "Advocate-GenHacks-2026.pdf",
        "Advocate — GenHacks 2026 Submission Dossier",
        8,
    ),
    (
        SUBMISSION / "Advocate-One-Pager.pdf",
        "Advocate — GenHacks 2026 One-Pager",
        1,
    ),
]
LETTER = (612, 792)


def main() -> None:
    for path, title, expected_pages in JOBS:
        doc = fitz.open(path)
        assert doc.page_count == expected_pages, (
            f"{path.name}: expected {expected_pages} pages, found {doc.page_count}"
        )
        size = (round(doc[0].rect.width), round(doc[0].rect.height))
        assert size == LETTER, f"{path.name}: expected US Letter {LETTER}, found {size}"
        doc.set_metadata(
            {
                "title": title,
                "author": "Team Advocate",
                "subject": "GenHacks 2026 · Healthcare & Environmental",
                "keywords": "Advocate, GenHacks 2026, caregivers, prior authorization, Agentboxd, Deployxa",
                "creator": "Advocate submission build (HTML + headless Chrome + PyMuPDF)",
            }
        )
        tmp = path.with_name(path.stem + ".meta.pdf")
        doc.save(tmp, garbage=3, deflate=True)
        doc.close()
        tmp.replace(path)
        print(f"ok {path.name}: {expected_pages} page(s), {round(path.stat().st_size / 1024)} KB")

    pack = SUBMISSION / "Advocate-GenHacks-Submission-Pack.zip"
    with zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as z:
        for path, *_ in JOBS:
            z.write(path, path.name)
    size_mb = pack.stat().st_size / (1024 * 1024)
    assert size_mb < 35, f"upload pack is {size_mb:.1f} MB (limit 35 MB)"
    with zipfile.ZipFile(pack) as z:
        names = z.namelist()
        assert z.testzip() is None
    print(f"ok {pack.name}: {names}, {size_mb:.2f} MB")


if __name__ == "__main__":
    main()
