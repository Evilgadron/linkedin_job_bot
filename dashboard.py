import streamlit as st
import pandas as pd
import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from db_manager import get_connection

# Configure the web page settings
st.set_page_config(page_title="LinkedIn Job Bot | Command Center", page_icon="🤖", layout="wide")

def update_lead_status(lead_id, new_status):
    """Updates the execution status of a lead inside the SQLite database."""
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE leads SET status = ? WHERE id = ?", (new_status, lead_id))
    except Exception as e:
        st.error(f"Database update failed: {e}")

def send_outbound_email(smtp_server, smtp_port, sender_email, sender_password, sender_name, recipient_email, subject, body, resume_bytes, resume_filename):
    """Securely dispatches outbound email campaigns with attachments via TLS encryption."""
    msg = MIMEMultipart()
    msg['From'] = f"{sender_name} <{sender_email}>"
    msg['To'] = recipient_email
    msg['Subject'] = subject
    
    # Render sender name variable dynamically
    final_body = body.replace("[Your Name]", sender_name)
    msg.attach(MIMEText(final_body, 'plain'))
    
    if resume_bytes:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(resume_bytes)
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f"attachment; filename={resume_filename}")
        msg.attach(part)
        
    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)

def load_data():
    """Fetches real-time structured data directly from the local SQLite Database."""
    try:
        with get_connection() as conn:
            df = pd.read_sql_query("SELECT * FROM leads ORDER BY id DESC", conn)
        return df
    except Exception as e:
        st.error(f"Could not load database. Make sure 'leads_database.db' exists. Run 'main.py' first! Error: {e}")
        return pd.DataFrame()

def get_resume_status(email):
    """Checks the local file directory to verify if an AI tailored resume exists."""
    safe_email = email.replace("@", "_at_").replace(".", "_")
    custom_resume_path = f"custom_resumes/resume_{safe_email}.pdf"
    return os.path.exists(custom_resume_path), custom_resume_path

# --- SIDEBAR: SENDER CAMPAIGN CONFIGURATION ---
st.sidebar.title("👤 Outbound Sender Profile")
st.sidebar.markdown("Configure your execution parameters and email provider nodes below.")

user_name = st.sidebar.text_input("Your Name", value="Anand Kumar", help="Replaces [Your Name] in generated AI pitches.")
user_email = st.sidebar.text_input("Your Email (SMTP Username)", placeholder="yourname@gmail.com")
email_password = st.sidebar.text_input("App Password / Token", type="password", help="For Gmail, input your generated 16-digit Google App Password.")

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
uploaded_resume = st.sidebar.file_uploader("Upload Backup Resume", type=["pdf"], help="Deploys only if local Llama-3.2 failed to generate an asset.")

# --- MAIN WORKSPACE ---
st.title("🤖 Outbound Campaign Command Center")
st.markdown("Review AI-optimized resumes, manage generated pitches, and dispatch targeted C2C campaigns.")

df = load_data()

if df.empty:
    st.info("💡 No leads discovered in the pipeline yet. Execute 'main.py' to harvest target recruiter openings!")
else:
    # Set default values for status if it is blank or missing
    if 'status' not in df.columns:
        df['status'] = 'Pending Review'
    df['status'] = df['status'].fillna('Pending Review')

    # --- CAMPAIGN HEALTH METRICS ROW ---
    st.subheader("📊 Campaign Diagnostics")
    m_col1, m_col2, m_col3 = st.columns(3)
    
    total_captured = len(df)
    emailed_count = len(df[df['status'].str.lower() == 'emailed'])
    pending_count = total_captured - emailed_count
    
    m_col1.metric("Total Extracted Leads", total_captured)
    m_col2.metric("Pitches Dispatched Successfully", emailed_count, delta=f"{emailed_count} sent", delta_color="inverse")
    m_col3.metric("Leads Staged (Pending Action)", pending_count)

    st.divider()

    # --- FILTERING & STRATEGY DESIGN ---
    st.subheader("🚀 Campaign Targeting Setup")
    
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        roles = ["All Categories"] + list(df['target_role'].unique())
        selected_role = st.selectbox("Filter pipeline view by target role:", roles)
    
    display_df = df if selected_role == "All Categories" else df[df['target_role'] == selected_role]
    
    with col_f2:
        target_mode = st.radio(
            "Select application dispatch mode:",
            ["Bulk Campaign (Send to ALL matching recruiters below)", "Selective Campaign (Cherry-pick targets manually)"]
        )
    
    # Isolate targets that haven't been contacted yet
    uncontacted_display_df = display_df[display_df['status'] != 'Emailed']
    target_leads_df = pd.DataFrame()
    
    if target_mode == "Bulk Campaign (Send to ALL matching recruiters below)":
        target_leads_df = uncontacted_display_df
        st.success(f"🎯 Strategy Engaged: Ready to message **{len(target_leads_df)}** fresh, uncontacted recruiters.")
    else:
        # Create readable choices for manual selection
        uncontacted_display_df['selection_card'] = uncontacted_display_df['recruiter_name'] + " (" + uncontacted_display_df['recruiter_email'] + ") - " + uncontacted_display_df['target_role']
        selected_cards = st.multiselect("Cherry-pick target recruiters to queue:", options=uncontacted_display_df['selection_card'].tolist())
        target_leads_df = uncontacted_display_df[uncontacted_display_df['selection_card'].isin(selected_cards)]
        st.info(f"🎯 Strategy Engaged: Ready to message **{len(target_leads_df)}** selected recruiters.")

    # --- EXECUTOR TRIGGER BUTTON ---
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
                    status_text.markdown(f"📨 *Deploying pitch {idx}/{total_targets} to {row['recruiter_name']} ({row['recruiter_email']})...*")
                    
                    # Call file system scanner
                    has_custom_resume, custom_resume_path = get_resume_status(row['recruiter_email'])
                    resume_bytes = None
                    resume_name = ""
                    
                    if has_custom_resume:
                        with open(custom_resume_path, "rb") as f:
                            resume_bytes = f.read()
                        resume_name = f"{user_name.replace(' ', '_')}_{row['target_role'].replace(' ', '_')}_Resume.pdf"
                    elif uploaded_resume:
                        resume_bytes = uploaded_resume.read()
                        resume_name = uploaded_resume.name
                        uploaded_resume.seek(0)
                    
                    # Fire execution block via SMTP server
                    send_outbound_email(
                        smtp_server=smtp_server,
                        smtp_port=smtp_port,
                        sender_email=user_email,
                        sender_password=email_password,
                        sender_name=user_name,
                        recipient_email=row['recruiter_email'],
                        subject=row['generated_subject'],
                        body=row['generated_body'],
                        resume_bytes=resume_bytes,
                        resume_filename=resume_name
                    )
                    
                    update_lead_status(row['id'], "Emailed")
                    success_count += 1
                    
                except Exception as send_err:
                    st.error(f"❌ Delivery Failure to {row['recruiter_email']}: {send_err}")
                
                # Advance progress metrics seamlessly
                progress_bar.progress(int((idx / total_targets) * 100))
                
            status_text.empty()
            st.success(f"🎉 Sequence Completed! Successfully dispatched {success_count} personalized C2C pitches.")
            # Trigger real-time visual UI update
            df = load_data()
            display_df = df if selected_role == "All Categories" else df[df['target_role'] == selected_role]

    st.divider()

    # --- MAIN MANAGEMENT DATA GRID ---
    st.subheader("🗂️ Live Lead Pipeline Records")
    
    # Map visual asset validation strings onto the UI dataframe rows dynamically
    ui_df = display_df.copy()
    ui_df['AI Resume File'] = ui_df['recruiter_email'].apply(lambda e: "✅ Generated" if get_resume_status(e)[0] else "❌ Missing")
    
    st.dataframe(
        ui_df[['date_found', 'target_role', 'recruiter_name', 'recruiter_email', 'AI Resume File', 'status', 'generated_subject']],
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --- PITCH & ARTIFACT PREVIEWER ---
    st.subheader("✉️ Custom AI Pitch Review Panel")
    selected_preview_email = st.selectbox("Choose a recruiter to inspect their localized AI assets:", display_df['recruiter_email'].unique())
    
    if selected_preview_email:
        lead_details = display_df[display_df['recruiter_email'] == selected_preview_email].iloc[0]
        has_resume, resume_path = get_resume_status(selected_preview_email)
        
        col_v1, col_v2 = st.columns([2, 1])
        with col_v1:
            st.markdown(f"**To:** {lead_details['recruiter_name']} (`{lead_details['recruiter_email']}`)")
            st.markdown(f"**Subject:** *{lead_details['generated_subject']}*")
            
            # Preview the customized cover pitch body
            preview_body = lead_details['generated_body'].replace("[Your Name]", user_name)
            st.text_area("Tailored Email Content Preview:", preview_body, height=220)
            
        with col_v2:
            st.markdown("##### 📁 Targeted Asset Status")
            if has_resume:
                st.success(f"**AI Resume File Ready**\n\n📍 File location:\n`{resume_path}`")
            else:
                st.warning("**AI Resume File Missing**\n\nRun 'main.py' again or verify Ollama connectivity to recompile this specific resume.")
                
            with st.expander("Show Original LinkedIn Post Snippet"):
                st.caption(lead_details['raw_snippet'])