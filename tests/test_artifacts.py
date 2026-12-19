import base64
from pathlib import Path

import nbformat
from pypdf import PdfReader


def test_sanitized_notebook():
    book = nbformat.read("analysis.ipynb", 4)
    nbformat.validate(book)
    codes = [cell for cell in book.cells if cell.cell_type == "code"]
    assert [cell.execution_count for cell in codes] == list(range(1, len(codes) + 1))
    charts = []
    for cell in codes:
        for out in cell.outputs:
            assert out.output_type in {"stream", "display_data"}
            if out.output_type == "display_data":
                assert set(out.data) == {"text/plain", "image/png"}
                charts.append(base64.b64decode(out.data["image/png"]))
    assert len(charts) == 10
    assert set(charts) == {p.read_bytes() for p in Path("figures").glob("*.png")}


def test_report_structure_and_references():
    doc = PdfReader("report/analysis.pdf")
    assert len(doc.pages) == 17
    pages = [p.extract_text() for p in doc.pages]
    assert "Author omitted" in pages[0]
    assert all(
        x in pages[1]
        for x in ["Abstract", "Table of contents", "List of tables", "List of figures"]
    )
    assert all(f"{i}. " in pages[i + 1] for i in range(1, 16))
    for i, page in enumerate([3, 4, 5, 6, 7, 8, 8, 10, 11, 12, 13, 14, 15, 15], 1):
        assert f"TABLE {i}" in pages[page - 1]
    for i, page in enumerate([5, 5, 6, 7, 7, 9, 11, 14, 16, 16], 1):
        assert f"FIGURE {i}" in pages[page - 1]
    assert "Exact agreement was 6 of 20 (30%)" in pages[9]
    assert "Blind review confusion matrix" in pages[1]
    assert "Blind review confusion matrix" in pages[9]
    assert "no completed labels" not in " ".join(pages)
    assert "human evaluation pending" not in " ".join(pages)
    assert "29.2%" in pages[9]
    assert "developer access only" in pages[11]
    assert "excluded the new reply scores" in " ".join(pages[11].split())
    assert "22 of 34" in pages[1] and "11/35" in pages[10]
    assert "No new comment text entered VADER" not in " ".join(pages)
    assert "Screening by event and link type" in pages[1]
    assert "20.95" in pages[3] and "14 exact word counts" in pages[3]
    flow = " ".join(pages[12].split())
    assert "Total 4 7 125 118 109 9" in flow
    assert "All 55 December rows trace to a single story" in flow
    assert "37 November records" in flow and "no December records" in flow
    assert "no scores from the new replies" in " ".join(pages[13].split())
    assert "Nov. linked 3 1 2 0 -0.1405" in " ".join(pages[13].split())
    assert "Dec. linked 1 0 1 0" in " ".join(pages[13].split())
    assert "9 to 33" in " ".join(pages[15].split())
    assert "Shared lengths 83 36 50.60 69.44 +18.84" in " ".join(pages[14].split())
    assert "Common weights 83 36 50.65 71.60 +20.95" in " ".join(pages[14].split())
    assert "Bibliography" in pages[16]
    assert not any("Review draft" in page or "remains open" in page for page in pages)
    assert "Partial Fulfillment of the" in pages[0]
    assert "Requirements for the Degree of Master of Science in Statistics" in pages[0]
    assert "Specialization in Data Science (MSDS)" in pages[0]
    assert pages[0].strip().endswith("December 2026")
    targets = {page.indirect_reference.idnum: i for i, page in enumerate(doc.pages, 1)}
    links = [targets[a.get_object()["/Dest"][0].idnum] for a in doc.pages[1]["/Annots"]]
    assert links == [
        *range(2, 18),
        3,
        4,
        5,
        6,
        7,
        8,
        8,
        10,
        11,
        12,
        13,
        14,
        15,
        15,
        5,
        5,
        6,
        7,
        7,
        9,
        11,
        14,
        16,
        16,
    ]
    assert "Historical gaps and uncertainty" in pages[1]
    assert "Linked and remaining headlines" in pages[1]
    assert "Outside date rule" in pages[11]
    assert (
        len(
            [
                a
                for a in doc.pages[11]["/Annots"]
                if a.get_object().get("/A", {}).get("/URI")
            ]
        )
        == 4
    )
    urls = {
        a.get_object().get("/A", {}).get("/URI", "") for a in doc.pages[-1]["/Annots"]
    }
    assert len(urls) == 9 and all(url.startswith("https://") for url in urls)
