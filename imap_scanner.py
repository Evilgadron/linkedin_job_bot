"""IMAP Scanner to detect recruiter replies and update CRM status."""

import imaplib
import email
from email.utils import parseaddr
from datetime import datetime, timedelta

# Import your existing configurations and database tools
from config import SENDER_EMAIL, SENDER_PASSWORD
from database import update_crm_status, get_connection

def get_active_lead_emails() -> list[str]:
    """Fetches a list of emails for leads that are currently in the automated funnel."""
    with get_connection() as conn:
        cursor = conn.cursor()
        # We only look for replies from people we emailed, who haven't already replied.
        cursor.execute("SELECT recruiter_email FROM leads WHERE status IN ('Emailed', 'Followed Up 1', 'Followed Up 2')")
        return [row[0].lower().strip() for row in cursor.fetchall()]

def scan_inbox_for_replies(
    days_back: int = 3,
    sender_email: str = SENDER_EMAIL,
    sender_password: str = SENDER_PASSWORD,
) -> int:
    """Scans the Gmail inbox for replies from active leads."""
    
    active_emails = get_active_lead_emails()
    if not active_emails:
        print("[ℹ️] No active leads in the funnel to monitor.")
        return 0

    print(f"\n[*] Booting IMAP Scanner. Checking Gmail for replies in the last {days_back} days...")
    
    try:
        # Connect securely to Gmail's IMAP server
        mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
        mail.login(sender_email, sender_password)
        
        # Select the inbox in read-only mode so we don't accidentally mark things as read
        mail.select("inbox", readonly=True)

        # Format the date for the IMAP search query (e.g., "15-Aug-2023")
        search_date = (datetime.now() - timedelta(days=days_back)).strftime("%d-%b-%Y")
        
        # Search for all emails received SINCE that date
        status, messages = mail.search(None, f'(SINCE "{search_date}")')
        
        if status != "OK":
            print("[❌] Failed to execute IMAP search.")
            return 0

        # messages[0] contains a space-separated string of email IDs
        email_ids = messages[0].split()
        print(f"[*] Found {len(email_ids)} recent emails in inbox. Cross-referencing with CRM...")

        replies_found = 0

        for e_id in email_ids:
            # We use BODY.PEEK so we only download the headers (much faster) and don't trigger "Read" receipts
            res, msg_data = mail.fetch(e_id, '(BODY.PEEK[HEADER.FIELDS (FROM)])')
            
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    from_header = msg.get("From")
                    
                    if from_header:
                        # Parse "John Doe <john@doe.com>" into just "john@doe.com"
                        _, sender_email = parseaddr(from_header)
                        sender_email = sender_email.lower().strip()

                        # If this sender is in our active funnel!
                        if sender_email in active_emails:
                            print(f"    [🎉 SUCCESS] Reply detected from {sender_email}!")
                            
                            # Pull them out of the automated funnel
                            update_crm_status(sender_email, "Replied")
                            
                            # Remove them from our local list so we don't process them twice in this loop
                            active_emails.remove(sender_email) 
                            replies_found += 1

        mail.logout()
        print(f"[✓] Inbox scan complete. {replies_found} new replies updated in CRM.")
        return replies_found

    except imaplib.IMAP4.error as e:
        print(f"[❌] IMAP Authentication Error. Make sure IMAP is enabled in your Gmail settings: {e}")
        return 0
    except Exception as e:
        print(f"[❌] Unexpected IMAP Scanner Error: {e}")
        return 0