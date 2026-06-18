import os
import re
import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import RESUME_PATH, SENDER_EMAIL, SENDER_PASSWORD, SMTP_PORT, SMTP_SERVER
from master_profile import CANDIDATE_INFO


def _normalize_candidate_name() -> str:
    name = str(CANDIDATE_INFO.get("name", "Anand Kumar")).strip()
    return name if name else "Anand Kumar"


def _finalize_body(body: str) -> str:
    """
    Ensure the outgoing email body uses the candidate identity, not any stale placeholder.
    This is a fail-safe layer; the main generator should already produce the correct body.
    """
    candidate_name = _normalize_candidate_name()
    text = (body or "").replace("[Your Name]", candidate_name).strip()

    # Correct a final sign-off if an upstream step inserted the wrong name.
    signoff_pattern = re.compile(r"(?ims)^(best regards,?\s*\n)([^\n]+)\s*$")
    if signoff_pattern.search(text):
        text = signoff_pattern.sub(rf"\1{candidate_name}", text, count=1)
    elif "Best regards," not in text:
        text = f"{text}\n\nBest regards,\n{candidate_name}"

    return text.strip()


def dispatch_emails(valid_leads):
    """
    Connects securely to SMTP, attaches the resume PDF,
    and dispatches personalized pitches in real-time.
    """
    if not valid_leads:
        return

    print("\n" + "=" * 50)
    print("🛫 INITIALIZING OUTBOUND EMAIL DISPATCH ENGINE 🛫")
    print("=" * 50)

    if not os.path.exists(RESUME_PATH):
        print(f"[❌] Fatal Mailer Error: Resume file not found at path: {RESUME_PATH}")
        print("[⚠️] Aborting email dispatch to protect lead database.")
        return

    try:
        print(f"[*] Establishing secure handshake with {SMTP_SERVER}:{SMTP_PORT}...")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()

        print("[*] Logging into your mail gateway account...")
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        print("[✓] Mailbox Authentication Successful.")

        success_count = 0
        candidate_name = _normalize_candidate_name()

        for lead in valid_leads:
            recipient = lead["Recruiter Email"]
            subject = lead["Generated Subject"]

            # Use the body produced by the generator, but sanitize the signature as a safety net.
            body = _finalize_body(lead["Generated Body"])

            print(f"[*] Drafting package for: {recipient}...")

            msg = MIMEMultipart()
            msg["From"] = SENDER_EMAIL
            msg["To"] = recipient
            msg["Subject"] = subject

            msg.attach(MIMEText(body, "plain"))

            try:
                with open(RESUME_PATH, "rb") as attachment:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(attachment.read())

                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename={os.path.basename(RESUME_PATH)}",
                )
                msg.attach(part)

                server.send_message(msg)
                print(f"    [🚀 SENT] Pitch delivered cleanly to {recipient}!")
                success_count += 1

            except Exception as mail_err:  # noqa: BLE001
                print(f"    [❌ FAILED] Could not transmit package to {recipient}: {mail_err}")
                continue

        server.quit()
        print(f"\n🎉 SUCCESS: Outbound engine finished. Sent {success_count}/{len(valid_leads)} emails automatically!")

    except Exception as server_err:  # noqa: BLE001
        print(f"[❌] Mail Server Connection Failed: {server_err}")
        print("[💡] Fix Tip: Double check your App Password or internet connectivity settings.")
