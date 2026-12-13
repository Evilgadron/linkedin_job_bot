"""Streamlit dashboard for executing and managing the LinkedIn outbound pipeline.

Notes:
- Campaign Role is the role you searched for and stored in the database.
- Detected Role is the classifier's best guess from the post text.
- This split prevents the dashboard from drifting to an unrelated role category.
"""

from __future__ import annotations

import os
import smtplib
import sys
from datetime import datetime
from io import StringIO
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import pandas as pd
import streamlit as st
from playwright.sync_api import sync_playwright

# --- UPDATED IMPORTS FOR CRM ---
from config import get_chrome_browser_context
from database import get_connection, init_db, get_leads_for_followup
from main import orchestrate_bot
from imap_scanner import scan_inbox_for_replies
from mailer import dispatch_followups

st.set_page_config(page_title="LinkedIn Job Bot | Command Center", page_icon="🤖", layout="wide")

init_db()

def _role_column(df: pd.DataFrame) -> str:
    """Return the role column used for campaign filtering."""
    if "target_role" in df.columns:
        return "target_role"
    return "role" if "role" in df.columns else df.columns[0]


def _display_role_value(value: object) -> str:
    text = str(value).strip()
    return text if text else "Unknown Role"


def update_lead_status(lead_id: int, new_status: str) -> None:
    """Update the execution status of a lead inside the SQLite database."""
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE leads SET status = ?, last_contact_date = ? WHERE id = ?",
                (new_status, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), lead_id),
            )
    except Exception as e:  # noqa: BLE001
        st.error(f"Database update failed: {e}")


def send_outbound_email(
    smtp_server,
    smtp_port,
    sender_email,
    sender_password,
    sender_name,
    recipient_email,
    subject,
    body,
    resume_bytes,
    resume_filename,
    cc_emails="",  
):
    """Securely dispatch outbound email campaigns with attachments and dynamic CCs."""
    msg = MIMEMultipart()
    msg["From"] = f"{sender_name} <{sender_email}>"
    msg["To"] = recipient_email
    msg["Subject"] = subject
    
    # Establish base routing list
    all_recipients = [recipient_email]

    # Process multiple CCs safely
    if cc_emails:
        msg["Cc"] = cc_emails
        cc_list = [cc.strip() for cc in cc_emails.split(",") if cc.strip()]
        all_recipients.extend(cc_list)

    final_body = body.replace("[Your Name]", sender_name)
    msg.attach(MIMEText(final_body, "plain"))

    if resume_bytes:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(resume_bytes)
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f"attachment; filename={resume_filename}")
        msg.attach(part)

    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(sender_email, sender_password)
        # Transmit payload to primary recipient AND all CCs
        server.send_message(msg, to_addrs=all_recipients)

def load_data() -> pd.DataFrame:
    """Fetch real-time structured data directly from the local SQLite database."""
    try:
        with get_connection() as conn:
            return pd.read_sql_query("SELECT * FROM leads ORDER BY id DESC", conn)
    except Exception as e:  # noqa: BLE001
        st.error(f"Could not load database. Make sure 'leads_database.db' exists. Error: {e}")
        return pd.DataFrame()

def load_funnel_data() -> pd.DataFrame:
    try:
        with get_connection() as conn:
            query = """
                SELECT
                    date_fetched,
                    target_category,
                    recruiter_name,
                    status
                FROM job_logs
                ORDER BY id DESC
            """
            return pd.read_sql_query(query, conn)
    except Exception as e:  # noqa: BLE001
        st.error(f"Could not load funnel analytics. Error: {e}")
        return pd.DataFrame()


def get_resume_status(resume_path: str):
    """Check if the stored resume path exists."""
    if not resume_path or not isinstance(resume_path, str):
        return False, ""
    return os.path.exists(resume_path), resume_path


class StreamlitCapture(StringIO):
    """Redirect sys.stdout into a Streamlit text element for live monitoring."""

    def __init__(self, st_placeholder):
        super().__init__()
        self.st_placeholder = st_placeholder
        self.content = ""

    def write(self, msg):
        self.content += msg
        self.st_placeholder.code(self.content, language="bash")
        return len(msg)


st.sidebar.title("👤 Outbound Sender Profile")
st.sidebar.markdown("Configure your execution parameters and email provider nodes below.")

user_name = st.sidebar.text_input(
    "Your Name",
    value="Bijili Sameeth",
    help="Replaces [Your Name] in generated AI pitches.",
)
user_email = st.sidebar.text_input("Your Email (SMTP Username)", placeholder="yourname@gmail.com")
email_password = st.sidebar.text_input(
    "App Password / Token",
    type="password",
    help="For Gmail, input your generated 16-digit Google App Password.",
)

st.sidebar.markdown("---")
st.sidebar.subheader("✉️ Additional Routing (CC)")

# 1. Initialize the memory state for the number of CC boxes (default is 1)
if "cc_count" not in st.session_state:
    st.session_state.cc_count = 1

# List to temporarily hold whatever the user types into the boxes
raw_cc_inputs = []

# 2. Draw the text boxes dynamically based on session_state
for i in range(st.session_state.cc_count):
    cc_val = st.sidebar.text_input(
        f"CC Email {i + 1}", 
        key=f"cc_input_{i}", 
        placeholder="manager@agency.com"
    )
    raw_cc_inputs.append(cc_val)

# 3. The "Add CC" Button
if st.sidebar.button("➕ Add Another CC"):
    st.session_state.cc_count += 1
    st.rerun()  # Instantly refreshes the dashboard to show the new box

# 4. Clean up the list (remove blank boxes) and join them into a single string
valid_ccs = [cc.strip() for cc in raw_cc_inputs if cc.strip()]
final_cc_string = ",".join(valid_ccs)

st.sidebar.markdown("---")
st.sidebar.subheader("⚙️ Server Routing")
provider = st.sidebar.selectbox("Email Provider Gateway", ["Gmail", "Outlook / Office365", "Custom Settings"])

if provider == "Gmail":
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
elif provider == "Outlook / Office365":
    smtp_server = "smtp.office365.com"
    smtp_port = 587
else:
    smtp_server = st.sidebar.text_input("SMTP Server", value="smtp.mail.com")
    smtp_port = st.sidebar.number_input("SMTP Port", value=587)

st.sidebar.markdown("---")
st.sidebar.subheader("📄 Fallback Asset Link")
uploaded_resume = st.sidebar.file_uploader(
    "Upload Backup Resume",
    type=["pdf"],
    help="Deploys only if local Llama-3.2 failed to generate an asset.",
)

st.title("🤖 LinkedIn Job Bot | Operations Center")

# --- NEW TAB ADDED HERE ---
tab1, tab_crm, tab2, tab3 = st.tabs(["✉️ Outbound Campaigns", "🔄 CRM & Follow-Ups", "🕷️ Scraper Engine", "📈 Funnel Analytics"])


with tab1:
    st.markdown(
        "Review AI-optimized resumes, manage generated pitches, and dispatch targeted C2C campaigns."
    )
    df = load_data()

    if df.empty:
        st.info(
            "💡 No leads discovered in the pipeline yet. Head to the 'Scraper Engine' tab to harvest target recruiter openings!"
        )
    else:
        if "status" not in df.columns:
            df["status"] = "Pending Review"
        df["status"] = df["status"].fillna("Pending Review")

        role_col = _role_column(df)
        detected_col = "detected_role" if "detected_role" in df.columns else None
        name_col = "recruiter_name" if "recruiter_name" in df.columns else None
        email_col = "recruiter_email" if "recruiter_email" in df.columns else None

        st.subheader("📊 Campaign Diagnostics")
        m_col1, m_col2, m_col3 = st.columns(3)

        total_captured = len(df)
        emailed_count = len(df[df["status"].str.lower() == "emailed"])
        pending_count = total_captured - emailed_count

        m_col1.metric("Total Extracted Leads", total_captured)
        m_col2.metric("Pitches Dispatched Successfully", emailed_count, delta=f"{emailed_count} sent", delta_color="inverse")
        m_col3.metric("Leads Staged (Pending Action)", pending_count)

        st.divider()

        st.subheader("🚀 Campaign Targeting Setup")
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            roles = ["All Categories"] + sorted(
                {
                    _display_role_value(value)
                    for value in df[role_col].dropna().tolist()
                }
            )
            selected_role = st.selectbox("Filter pipeline view by campaign role:", roles)

        display_df = df.copy() if selected_role == "All Categories" else df[df[role_col] == selected_role].copy()

        with col_f2:
            target_mode = st.radio(
                "Select application dispatch mode:",
                ["Bulk Campaign (Send to ALL matching recruiters below)", "Selective Campaign (Cherry-pick targets manually)"],
            )

        uncontacted_display_df = display_df[~display_df["status"].isin(["Emailed", "Followed Up 1", "Followed Up 2", "Replied"])].copy()
        target_leads_df = pd.DataFrame()

        if target_mode == "Bulk Campaign (Send to ALL matching recruiters below)":
            target_leads_df = uncontacted_display_df
            st.success(f"🎯 Strategy Engaged: Ready to message **{len(target_leads_df)}** fresh, uncontacted recruiters.")
        else:
            if name_col and email_col:
                uncontacted_display_df["selection_card"] = (
                    uncontacted_display_df[name_col].fillna("Candidate")
                    + " ("
                    + uncontacted_display_df[email_col].fillna("")
                    + ") - "
                    + uncontacted_display_df[role_col].fillna("Unknown Role")
                )
                selected_cards = st.multiselect(
                    "Cherry-pick target recruiters to queue:",
                    options=uncontacted_display_df["selection_card"].tolist(),
                )
                target_leads_df = uncontacted_display_df[
                    uncontacted_display_df["selection_card"].isin(selected_cards)
                ].copy()
            st.info(f"🎯 Strategy Engaged: Ready to message **{len(target_leads_df)}** selected recruiters.")

        if st.button("🔥 LAUNCH OUTBOUND CAMPAIGN", type="primary", use_container_width=True):
            if not user_email or not email_password:
                st.error("❌ Action Blocked: Enter your Sender Email and Password/App Token in the sidebar profile block!")
            elif target_leads_df.empty:
                st.warning("⚠️ Action Blocked: No targets found in the pipeline matching your parameters.")
            else:
                progress_bar = st.progress(0)
                status_text = st.empty()

                success_count = 0
                total_targets = len(target_leads_df)

                for idx, (_, row) in enumerate(target_leads_df.iterrows(), 1):
                    try:
                        recipient_name = row.get(name_col, "Candidate") if name_col else "Candidate"
                        recipient_email = row.get(email_col, "") if email_col else ""
                        role_name = row.get(role_col, "Unknown Role")

                        status_text.markdown(
                            f"📨 *Deploying pitch {idx}/{total_targets} to {recipient_name} ({recipient_email})...*"
                        )

                        custom_resume_path = row.get("resume_path")
                        resume_bytes = None
                        resume_name = ""

                        if isinstance(custom_resume_path, str) and custom_resume_path and os.path.exists(custom_resume_path):
                            with open(custom_resume_path, "rb") as f:
                                resume_bytes = f.read()
                            resume_name = f"Resume_{str(role_name).replace(' ', '_')}.pdf"
                        elif uploaded_resume is not None:
                            resume_bytes = uploaded_resume.read()
                            resume_name = uploaded_resume.name
                            uploaded_resume.seek(0)
                        
                        try:
                            # --- FIXED VARIABLE NAMES HERE ---
                            send_outbound_email(
                                smtp_server=smtp_server,
                                smtp_port=smtp_port,
                                sender_email=user_email,
                                sender_password=email_password,
                                sender_name=user_name,
                                recipient_email=recipient_email,
                                subject=row.get("generated_subject", "Application for Contract Role"),
                                body=row.get("generated_body", ""),
                                resume_bytes=resume_bytes,
                                resume_filename=resume_name,
                                cc_emails=final_cc_string  
                            )
                        except Exception as e:
                            st.error(f"Failed to send: {e}")
                            raise e

                        update_lead_status(int(row["id"]), "Emailed")
                        success_count += 1

                    except Exception as send_err:  # noqa: BLE001
                        st.error(f"❌ Delivery Failure to {row.get(email_col, 'unknown') if email_col else 'unknown'}: {send_err}")

                    progress_bar.progress(int((idx / total_targets) * 100))

                status_text.empty()
                st.success(f"🎉 Sequence Completed! Successfully dispatched {success_count} personalized C2C pitches.")
                
                # Give a quick refresh button to reload the DB status
                if st.button("Refresh Pipeline"):
                    st.rerun()

        st.divider()

        st.subheader("🗂️ Live Lead Pipeline Records")
        ui_df = display_df.copy()
        if "resume_path" in ui_df.columns:
            ui_df["AI Resume File"] = ui_df["resume_path"].apply(lambda p: "✅ Generated" if get_resume_status(str(p))[0] else "❌ Missing")
        else:
            ui_df["AI Resume File"] = "❌ Missing"

        display_columns = []
        for col in ["date_found", role_col, detected_col, name_col, email_col, "AI Resume File", "status", "generated_subject"]:
            if col and col in ui_df.columns:
                display_columns.append(col)

        rename_map = {
            "date_found": "Date Found",
            role_col: "Campaign Role",
            "detected_role": "Detected Role",
            "recruiter_name": "Candidate Name",
            "recruiter_email": "Lead Email",
            "generated_subject": "Subject",
            "status": "Status",
        }
        ui_df = ui_df.rename(columns=rename_map)

        st.dataframe(
            ui_df[[rename_map.get(c, c) for c in display_columns]],
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        st.subheader("✉️ Custom AI Pitch Review Panel")
        if email_col:
            selected_preview_email = st.selectbox(
                "Choose a recruiter to inspect their localized AI assets:",
                display_df[email_col].dropna().unique(),
            )
        else:
            selected_preview_email = None

        if selected_preview_email:
            lead_details = display_df[display_df[email_col] == selected_preview_email].iloc[0]
            has_resume, resume_path = get_resume_status(str(selected_preview_email))

            col_v1, col_v2 = st.columns([2, 1])
            with col_v1:
                st.markdown(f"**To:** {lead_details.get(name_col, 'Candidate')} (`{lead_details.get(email_col, '')}`)")
                st.markdown(f"**Subject:** *{lead_details.get('generated_subject', '')}*")
                preview_body = str(lead_details.get("generated_body", "")).replace("[Your Name]", user_name)
                st.text_area("Tailored Email Content Preview:", preview_body, height=220)

            with col_v2:
                st.markdown("##### 📁 Targeted Asset Status")
                if has_resume:
                    st.success(f"**AI Resume File Ready**\n\n📍 File location:\n`{resume_path}`")
                else:
                    st.warning("**AI Resume File Missing**\n\nVerify Ollama connectivity to recompile this specific resume.")

                with st.expander("Show Original LinkedIn Post Snippet"):
                    st.caption(lead_details.get("raw_snippet", ""))


# =====================================================================
# 🌟 NEW CRM / FOLLOW UP TAB
# =====================================================================
with tab_crm:
    st.markdown("Monitor your inbox for recruiter replies and automate follow-up drip campaigns for unresponsive leads.")

    st.subheader("📥 1. Scan Inbox for Replies")
    st.write("Securely check your Gmail for replies from recruiters. Leads who replied will be automatically marked as 'Replied' and removed from the automated follow-up queue.")
    
    col_scan1, col_scan2 = st.columns([1, 3])
    with col_scan1:
        days_to_scan = st.number_input("Days back to scan", min_value=1, max_value=30, value=5)
    
    if st.button("🔍 Run IMAP Inbox Scan", use_container_width=True):
        if not user_email or not email_password:
             st.error("❌ Enter your Sender Email and Password/App Token in the sidebar profile block first!")
        else:
            with st.spinner(f"Scanning inbox for recent replies over the last {days_to_scan} days..."):
                try:
                    replies_found = scan_inbox_for_replies(
                        days_back=days_to_scan,
                        sender_email=user_email,
                        sender_password=email_password,
                    )
                    st.success(f"✅ Inbox scan complete! Found {replies_found} new replies from your active leads.")
                except Exception as e:
                    st.error(f"Scan failed. Make sure IMAP is enabled in your Gmail settings. Error: {e}")

    st.divider()

    st.subheader("🚀 2. Execute Follow-Up Nudges")
    st.write("The system will pull any leads who were emailed 3+ days ago and have not yet replied or reached their maximum follow-up limits.")
    
    # Fetch leads due for a nudge
    followup_leads = get_leads_for_followup(days_threshold=3)
    
    if not followup_leads:
        st.info("No leads are currently due for a follow-up. Check back tomorrow or ensure you have run the inbox scanner!")
    else:
        st.warning(f"🎯 **{len(followup_leads)} leads** are currently in the queue and due for a follow-up email.")
        st.dataframe(pd.DataFrame(followup_leads), use_container_width=True, hide_index=True)
        
        if st.button("🔥 SEND ALL FOLLOW-UPS", type="primary", use_container_width=True):
            if not user_email or not email_password:
                st.error("❌ Enter your Sender Email and Password/App Token in the sidebar profile block!")
            else:
                with st.spinner("Dispatching contextual follow-up emails..."):
                    try:
                        dispatch_followups(
                            followup_leads,
                            global_cc=final_cc_string,
                            smtp_server=smtp_server,
                            smtp_port=smtp_port,
                            sender_email=user_email,
                            sender_password=email_password,
                        )
                        st.success(f"✅ Successfully dispatched {len(followup_leads)} follow-up emails! Database CRM status updated.")
                        st.balloons()
                    except Exception as e:
                        st.error(f"Failed to send follow-ups: {e}")


with tab2:
    st.markdown("Configure search targets and launch the data ingestion pipeline directly from the dashboard.")

    st.subheader("🔑 1. LinkedIn Authentication")
    st.info(
        "You only need to do this once. A browser window will open. **Log into LinkedIn, then manually close the browser window** to save your session securely."
    )

    if st.button("🔑 Authenticate / Login to LinkedIn", use_container_width=True):
        with st.spinner("Launching browser window... Please log in and close the window when finished."):
            try:
                with sync_playwright() as p:
                    context = get_chrome_browser_context(
                        p,
                        headless=False,
                        viewport={"width": 1440, "height": 900},
                    )
                    page = context.pages[0] if len(context.pages) > 0 else context.new_page()
                    page.goto("https://www.linkedin.com/login")
                    page.wait_for_event("close", timeout=0)
                    context.close()

                st.success("✅ Chrome profile session opened successfully. Log in and close the window to save the state.")
            except FileNotFoundError as exc:
                st.error(f"❌ Chrome profile not found: {exc}")
            except Exception as exc:
                st.error(f"❌ Browser launch failed: {exc}")

    st.divider()

    st.subheader("🚀 2. Execute Data Pipeline")
    col_s1, col_s2 = st.columns([3, 1])
    with col_s1:
        target_roles_input = st.text_input(
            "Search Query Targets (comma-separated)",
            value="Quantitative Developer C2C, ML Engineer C2C, AI Engineer C2C, Software Engineer C2C, Python Developer C2C, Financial Analyst C2C, Data Analyst C2C, Investment Banking Analyst C2C",
            help="Enter the role name only. The engine will append strict C2C/contract filters and exclude hotlist/fulltime/bench posts.",
        )
    with col_s2:
        st.write("")
        st.write("")
        headless_mode = st.checkbox(
            "Run Silently (Headless)",
            value=True,
            help="Uncheck to view the browser window navigating LinkedIn.",
        )

    if st.button("🚀 EXECUTE PIPELINE", type="primary", use_container_width=True):
        targets = [t.strip() for t in target_roles_input.split(",") if t.strip()]

        if not targets:
            st.error("Please provide at least one search target.")
        else:
            st.info("Pipeline initialized. Monitoring system standard output...")

            log_container = st.empty()

            original_stdout = sys.stdout
            capture = StreamlitCapture(log_container)
            sys.stdout = capture

            try:
                orchestrate_bot(targets, headless=headless_mode)
            except Exception as e:  # noqa: BLE001
                print(f"\n[ERROR] Critical Pipeline Error: {e}")
            finally:
                sys.stdout = original_stdout

            st.success("Execution Completed! Check the Outbound Campaigns tab to view new leads.")


with tab3:
    st.markdown("Visualize drop-off rates and pipeline efficiency via the tracking tables.")
    df_logs = load_funnel_data()

    if df_logs.empty:
        st.info("No tracking metrics found. Run the scraper engine first to generate funnel insights.")
    else:
        st.subheader("Filter Rejection Reasons")

        c1, c2 = st.columns([1, 2])
        with c1:
            status_counts = df_logs["status"].value_counts()
            st.bar_chart(status_counts)
        with c2:
            st.dataframe(df_logs[["date_fetched", "target_category", "recruiter_name", "status"]], use_container_width=True)