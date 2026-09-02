import os
import smtplib
import ssl
import sys
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_APP_PASSWORD, MANAGER_EMAIL


def send_report_email(pdf_path: str, recipient: str = None, subject: str = None, body: str = None) -> None:
    """
    Emails the given PDF file as an attachment via Gmail SMTP.
    Raises a clear error if credentials are missing, rather than failing silently.
    """
    recipient = recipient or MANAGER_EMAIL

    missing = [name for name, val in [
        ("SMTP_USER", SMTP_USER), ("SMTP_APP_PASSWORD", SMTP_APP_PASSWORD), ("MANAGER_EMAIL", recipient),
    ] if not val]
    if missing:
        raise RuntimeError(
            f"Missing email settings: {', '.join(missing)}. "
            f"Copy .env.example to .env in the project root and fill in real values."
        )

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    subject = subject or f"Client Objection Intelligence Report — {datetime.now().strftime('%d %b %Y')}"
    body = body or (
        "Hi,\n\n"
        "Please find attached the latest Client Objection Intelligence report, "
        "automatically generated from current pipeline data.\n\n"
        "— Explorer by SL Automated Reporting System"
    )

    msg = MIMEMultipart()
    msg["From"] = SMTP_USER
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    with open(pdf_path, "rb") as f:
        part = MIMEApplication(f.read(), _subtype="pdf")
        part.add_header("Content-Disposition", "attachment", filename=os.path.basename(pdf_path))
        msg.attach(part)

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context) as server:
        server.login(SMTP_USER, SMTP_APP_PASSWORD)
        server.sendmail(SMTP_USER, recipient, msg.as_string())

    print(f"✅ Report emailed to {recipient}")


if __name__ == "__main__":
    # Quick manual test: python reports/email_sender.py path/to/report.pdf
    if len(sys.argv) < 2:
        print("Usage: python reports/email_sender.py <path_to_pdf>")
        sys.exit(1)
    send_report_email(sys.argv[1])
