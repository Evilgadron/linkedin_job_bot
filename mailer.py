import os
import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import SENDER_EMAIL, SENDER_PASSWORD, SMTP_PORT, SMTP_SERVER
from master_profile import CANDIDATE_INFO

def _normalize_candidate_name() -> str:
    name = str(CANDIDATE_INFO.get("name", "Anand Kumar")).strip()
    return name if name else "Anand Kumar"

def dispatch_emails(valid_leads: list[dict]) -> None:
    """Dispatches customized emails using uniquely generated resumes per lead."""
    if not valid_leads:
        print("[ℹ️] No new valid leads to email. Sleeping.")
        return

    print(f"\n[*] Booting SMTP engine for {len(valid_leads)} deliveries...")
    success_count = 0

    try:
        server = smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT)
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        print("[✓] SMTP Handshake Successful.")

        for lead in valid_leads:
            recipient = lead["Email"]
            subject = lead["Generated Subject"]
            body = lead["Generated Body"]
            # Dynamically pull the unique resume path for THIS specific lead
            resume_path = lead.get("Resume Path")

            print(f"[*] Drafting package for: {recipient}...")

            msg = MIMEMultipart()
            msg["From"] = SENDER_EMAIL
            msg["To"] = recipient
            msg["Subject"] = subject

            msg.attach(MIMEText(body, "plain"))

            # Ensure the specific tailored resume exists before attaching
            if resume_path and os.path.exists(resume_path):
                try:
                    with open(resume_path, "rb") as attachment:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(attachment.read())

                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f"attachment; filename={os.path.basename(resume_path)}",
                    )
                    msg.attach(part)
                except Exception as e:
                    print(f"    [⚠️] Failed to attach dynamic resume {resume_path}: {e}")
            else:
                print(f"    [⚠️] Resume file not found at {resume_path}. Sending without attachment.")

            try:
                server.send_message(msg)
                print(f"    [🚀 SENT] Pitch delivered cleanly to {recipient}!")
                success_count += 1
            except Exception as mail_err:
                print(f"    [❌ FAILED] Could not transmit package to {recipient}: {mail_err}")
                continue

        server.quit()
        print(f"\n🎉 SUCCESS: Outbound engine finished. Sent {success_count}/{len(valid_leads)} emails automatically!")

    except Exception as server_err:
        print(f"[❌] Mail Server Connection Failed: {server_err}")