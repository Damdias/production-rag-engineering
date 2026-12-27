from pathlib import Path
from docx import Document


def create_fixture(path: Path) -> None:
    document = Document()

    document.add_heading("HR Handbook", level=0)
    document.add_paragraph("Internal policy reference")

    document.add_heading("Employment", level=1)

    document.add_paragraph("Review the following employee policies")

    document.add_heading("Annual Leave", level=2)
    document.add_paragraph("Permanent employees receive 21 paid leave" "days per year.")

    document.add_paragraph("Carry-forward limit: 5 days")

    document.add_heading("Expenses", level=2)
    document.add_paragraph("The following rules apply to expense claims")

    table = document.add_table(rows=0, cols=2)
    table.style = "Table Grid"

    for values in [
        ("Rule", "Requirement"),
        ("Submission deadline", "30 days from purchase"),
        ("Finance approval", "Above USD 500"),
    ]:
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = value

    document.add_paragraph("Original receipts are mandatory.")
    document.add_heading("Working Arrangements", level=1)
    document.add_paragraph(
        "Up ot 3 remote working days per week" "with department manager approval"
    )
    document.save(path)


if __name__ == "__main__":
    target = Path(__file__).parent / "data" / "hr_handbook.docx"

    target.parent.mkdir(parents=True, exist_ok=True)
    create_fixture(target)
