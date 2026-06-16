import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from config import SENDER_EMAIL, SENDER_PASSWORD, SMTP_SERVER, SMTP_PORT, RESUME_PATH, YOUR_NAME

def dispatch_emails(valid_leads):
    """
    Connects securely to SMTP, attaches your resume PDF, 
    and dispatches personalized pitches in real-time.
    """
    if not valid_leads:
        return

    print("\n" + "="*50)
    print("🛫 INITIALIZING OUTBOUND EMAIL DISPATCH ENGINE 🛫")
    print("="*50)

    # Pre-flight check: Verify resume exists before logging into mail servers
    if not os.path.exists(RESUME_PATH):
        print(f"[❌] Fatal Mailer Error: Resume file not found at path: {RESUME_PATH}")
        print("[⚠️] Aborting email dispatch to protect lead database.")
        return

    try:
        print(f"[*] Establishing secure handshake with {SMTP_SERVER}:{SMTP_PORT}...")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls() # Secure encrypt connection
        
        print("[*] Logging into your mail gateway account...")
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        print("[✓] Mailbox Authentication Successful.")
        
        success_count = 0
        
        for lead in valid_leads:
            recipient = lead["Recruiter Email"]
            subject = lead["Generated Subject"]
            # Swap out the dynamic placeholder name tag with your actual name
            body = lead["Generated Body"].replace("[Your Name]", YOUR_NAME)
            
            print(f"[*] Drafting package for: {recipient}...")
            
            # Construct standard MIMEMultipart email structure
            msg = MIMEMultipart()
            msg['From'] = SENDER_EMAIL
            msg['To'] = recipient
            msg['Subject'] = subject
            
            # Attach the dynamic body text
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach the PDF Resume file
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
                
                # Transmit the completed email
                server.send_message(msg)
                print(f"    [🚀 SENT] Pitch delivered cleanly to {recipient}!")
                success_count += 1
                
            except Exception as mail_err:
                print(f"    [❌ FAILED] Could not transmit package to {recipient}: {mail_err}")
                continue
                
        # Close connection gracefully
        server.quit()
        print(f"\n🎉 SUCCESS: Outbound engine finished. Sent {success_count}/{len(valid_leads)} emails automatically!")
        
    except Exception as server_err:
        print(f"[❌] Mail Server Connection Failed: {server_err}")
        print("[💡] Fix Tip: Double check your App Password or internet connectivity settings.")