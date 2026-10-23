"""Create demo PDFs from the samples: uv run python -m evaluation.make_sample_pdfs"""

from fpdf import FPDF

from evaluation.common import ROOT, load_documents


def main() -> None:
    folder = ROOT / "data" / "sample_pdfs"
    folder.mkdir(parents=True, exist_ok=True)
    for filename, pages in load_documents().items():
        pdf = FPDF()
        pdf.set_font("Helvetica", size=12)
        for text in pages:
            pdf.add_page()
            pdf.multi_cell(0, 7, text)
        pdf.output(str(folder / filename))
    print(f"PDFs written to {folder}")


if __name__ == "__main__":
    main()