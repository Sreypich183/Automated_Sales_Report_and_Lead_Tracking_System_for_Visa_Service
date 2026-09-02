
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from config.settings import NLP_OBJECTIONS_PATH
from reports.pdf_report import generate_pdf_report
from reports.email_sender import send_report_email


def run(recipient: str = None) -> str:
    """
    Generates the report and emails it. Returns the path to the generated PDF
    (useful for the dashboard to also offer a local download).
    """
    if not os.path.exists(NLP_OBJECTIONS_PATH):
        raise FileNotFoundError(
            f"{NLP_OBJECTIONS_PATH} not found — run `python pipeline/run_pipeline.py` first."
        )

    df = pd.read_csv(NLP_OBJECTIONS_PATH, encoding="utf-8-sig")
    pdf_path = generate_pdf_report(df)
    send_report_email(pdf_path, recipient=recipient)
    return pdf_path


if __name__ == "__main__":
    path = run()
    print(f"Done. Report: {path}")
