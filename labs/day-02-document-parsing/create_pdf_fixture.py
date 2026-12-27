from pathlib import Path
from reportlab.pdfgen import canvas


def create_fixture(path: Path) -> None:

    pdf = canvas.Canvas(
        str(path),
        pagesize=(595, 842),
    )

    # Page 1
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 780, "Annual Leave Policy")

    pdf.setFont("Helvetica", 12)

    pdf.drawString(50, 750, "Permanent employees receive 21 paid leave days per year.")

    pdf.drawString(50, 730, "Carry-forward limit: 5 days.")

    pdf.showPage()

    # Page 2
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 780, "Expense Reimbursement Policy")

    pdf.setFont("Helvetica", 12)

    # Write the left column first.
    for y, text in [
        (740, "Rule"),
        (715, "Submission deadline"),
        (690, "Finance approval"),
    ]:
        pdf.drawString(50, y, text)

    # Write the right column separately.
    for y, text in [
        (740, "Requirement"),
        (715, "30 days"),
        (690, "Above USD 500"),
    ]:
        pdf.drawString(300, y, text)

    pdf.showPage()

    # Page 3
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 780, "Remote Working Policy")

    pdf.setFont("Helvetica", 12)

    pdf.drawString(50, 750, "Up to 3 remote working days per week.")

    pdf.drawString(50, 730, "Department manager approval is required.")

    pdf.showPage()
    pdf.save()


if __name__ == "__main__":

    target = Path(__file__).parent / "data" / "hr_handbook.pdf"

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    create_fixture(target)
