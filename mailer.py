import os
import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import SENDER_EMAIL, SENDER_PASSWORD, SMTP_PORT, SMTP_SERVER
from master_profile import CANDIDATE_INFO

# NEW IMPORT: Pulling in the CRM update tool from our upgraded database
from database import update_crm_status

def _normalize_candidate_name() -> str:
    name = str(CANDIDATE_INFO.get("name", "Abhimanyu")).strip()
    return name if name else "Abhimanyu"

def dispatch_emails(
    valid_leads: list[dict],
    global_cc: str = "",
    smtp_server: str = SMTP_SERVER,
    smtp_port: int = SMTP_PORT,
    sender_email: str = SENDER_EMAIL,
    sender_password: str = SENDER_PASSWORD,
) -> None:
    """Dispatches customized emails using uniquely generated resumes per lead."""
    if not valid_leads:
        print("[ℹ️] No new valid leads to email. Sleeping.")
        return

    print(f"\n[*] Booting SMTP engine for {len(valid_leads)} deliveries...")
    success_count = 0

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        print("[✓] SMTP Handshake Successful.")

        for lead in valid_leads:
            recipient = lead["Email"]
            subject = lead["Generated Subject"]
            body = lead["Generated Body"]
            resume_path = lead.get("Resume Path")

            print(f"[*] Drafting package for: {recipient}...")

            msg = MIMEMultipart()
            msg["From"] = sender_email
            msg["To"] = recipient
            msg["Subject"] = subject

            all_recipients = [recipient]
            
            lead_cc = lead.get("CC", global_cc)
            if lead_cc:
                msg["Cc"] = lead_cc
                cc_list = [cc.strip() for cc in lead_cc.split(",") if cc.strip()]
                all_recipients.extend(cc_list)

            msg.attach(MIMEText(body, "plain"))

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
                server.send_message(msg, to_addrs=all_recipients)
                print(f"    [🚀 SENT] Pitch delivered cleanly to {recipient}! (CC: {lead_cc})")
                success_count += 1
            except Exception as mail_err:
                print(f"    [❌ FAILED] Could not transmit package to {recipient}: {mail_err}")
                continue

        server.quit()
        print(f"\n🎉 SUCCESS: Outbound engine finished. Sent {success_count}/{len(valid_leads)} emails automatically!")

    except Exception as server_err:
        print(f"[❌] Mail Server Connection Failed: {server_err}")


# ==============================================================================
# NEW: DRIP CAMPAIGN / FOLLOW-UP MAILER
# ==============================================================================

def dispatch_followups(
    followup_leads: list[dict],
    global_cc: str = "",
    smtp_server: str = SMTP_SERVER,
    smtp_port: int = SMTP_PORT,
    sender_email: str = SENDER_EMAIL,
    sender_password: str = SENDER_PASSWORD,
) -> None:
    """Dispatches automated follow-up emails to non-responsive recruiters."""
    if not followup_leads:
        print("[ℹ️] No follow-ups due at this time.")
        return

    print(f"\n[*] Booting SMTP engine for {len(followup_leads)} FOLLOW-UP deliveries...")
    success_count = 0
    candidate_name = _normalize_candidate_name()
    candidate_linkedin = CANDIDATE_INFO.get("linkedin", "")

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        print("[✓] SMTP Handshake Successful.")
        
        for lead in followup_leads:
            recipient = lead["Email"]
            role = lead["Target Role"]
            current_count = lead["Follow_Up_Count"]
            
            print(f"[*] Drafting Follow-up #{current_count + 1} for: {recipient}...")

            msg = MIMEMultipart()
            msg["From"] = sender_email
            msg["To"] = recipient
            
            # Setup CCs for follow-ups
            all_recipients = [recipient]
            if global_cc:
                msg["Cc"] = global_cc
                cc_list = [cc.strip() for cc in global_cc.split(",") if cc.strip()]
                all_recipients.extend(cc_list)

            # --- DYNAMIC FOLLOW-UP TEXT GENERATOR ---
            # If this is the FIRST follow-up
            if current_count == 0:
                msg["Subject"] = f"Following up: {role} Application - {candidate_name}"
                body = (
                    f"Hi {lead.get('Name', 'there')},\n\n"
                    f"I wanted to quickly follow up on my recent application for the {role} position. "
                    f"I know things can get incredibly busy, so I'm floating this to the top of your inbox.\n\n"
                    f"I am still very interested in the role and would love to discuss how my background aligns with your team's current needs.\n\n"
                    f"Best regards,\n"
                    f"{candidate_name}\n"
                    f"{candidate_linkedin}"
                )
            
            # If this is the SECOND (and final) follow-up
            else:
                msg["Subject"] = f"Checking in: {role} Application - {candidate_name}"
                body = (
                    f"Hi {lead.get('Name', 'there')},\n\n"
                    f"I'm writing to check in one last time regarding the {role} opportunity. "
                    f"If the position has already been filled or you are moving forward with other candidates, no worries at all!\n\n"
                    f"Please feel free to keep my resume on file for any future C2C/Contract roles that match my profile.\n\n"
                    f"Thank you for your time,\n"
                    f"{candidate_name}\n"
                    f"{candidate_linkedin}"
                )

            msg.attach(MIMEText(body, "plain"))

            try:
                server.send_message(msg, to_addrs=all_recipients)
                
                # --- UPDATE THE DATABASE CRM STATUS ---
                # This increases the follow-up count and logs the timestamp so they don't get spammed tomorrow
                new_status = f"Followed Up {current_count + 1}"
                update_crm_status(recipient, new_status, increment_followup=True)
                
                print(f"    [🚀 SENT] Follow-up delivered to {recipient}!")
                success_count += 1
            except Exception as mail_err:
                print(f"    [❌ FAILED] Could not transmit follow-up to {recipient}: {mail_err}")
                continue

        server.quit()
        print(f"\n🎉 SUCCESS: Follow-up engine finished. Sent {success_count}/{len(followup_leads)} nudges!")

    except Exception as server_err:
        print(f"[❌] Mail Server Connection Failed: {server_err}")