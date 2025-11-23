import streamlit as st
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from openai import OpenAI
import constant as const
from pdf_reader import pdf_to_markdown
import prompt_store as ps
import os
from email.mime.base import MIMEBase
from email import encoders
from dotenv import load_dotenv
from llm import call_llm 
load_dotenv()  # Load Gmail credentials


# ------------------------------
# Load Resume
# ------------------------------
def load_resume(name):
    path=""
    # ------------------------------
    # add here for more people
    # ------------------------------
    if name=="saransh":
        path=const.saransh_path

    # ------------------------------

    resume_md=pdf_to_markdown(path)
    return resume_md

# ------------------------------
# LLM FUNCTION
# ------------------------------
def generate_mail(jd_text,resume,email=None,remark=None,edit=False):
    prompt=""
    if edit:
        prompt=ps.Email_corrector.format(email=email,jd=jd_text,resume=resume,remark=remark)
    else:
        prompt=ps.Email_generator.format(jd=jd_text,resume=resume)
    
    response=call_llm(prompt=prompt)
    print(response)
    return response

# ------------------------------
# SEND EMAIL FUNCTION
# ------------------------------
def send_email(subject,name,body, receiver, resume_path):
    """
    Sends an email with subject, body, receiver, and resume attachment.
    """
    if name=="saransh":
        sender_email = os.getenv("SENDER_EMAIL")
        app_password = os.getenv("APP_PASSWORD")
    else:
        sender_email = os.getenv("SENDER_EMAIL")
        app_password = os.getenv("APP_PASSWORD")


    if not sender_email or not app_password:
        print("❌ ERROR: Missing Gmail credentials in .env")
        return False

    # Prepare email
    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = receiver
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    # --------------------------------------
    # Attach Resume PDF
    # --------------------------------------
    try:
        with open(resume_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        
        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f'attachment; filename="{os.path.basename(resume_path)}"',
        )
        
        msg.attach(part)

    except Exception as e:
        print("❌ Failed to attach resume:", e)
        return False

    # --------------------------------------
    # Send Email
    # --------------------------------------
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, receiver, msg.as_string())
        server.quit()

        print("✔ Email Sent Successfully")
        return True

    except Exception as e:
        print("❌ Error sending email:", e)
        return False

# ------------------------------
# STREAMLIT UI
# ------------------------------
st.title("📩 Auto Job-Application Mail Generator App")

# Container for preview — updated independently
preview_container = st.container()

# Step 1 — Select Person
name = st.selectbox("Select Profile", ["Select", "saransh", "akshay"])

if name != "Select":
    resume_text = load_resume(name)

    # Step 2 — JD Input
    jd_input = st.text_area("Paste Job Description", height=250)

    # Step 3 — Generate Email
    if st.button("Generate Email"):
        if jd_input.strip() == "":
            st.error("Please paste the job description.")
        else:
            with st.spinner("Generating email..."):
                response = generate_mail(jd_text=jd_input, resume=resume_text)

                try:
                    import json
                    email_json = json.loads(response) if isinstance(response, str) else response

                    st.session_state["email_body"] = email_json.get("body", "")
                    st.session_state["email_subject"] = email_json.get("subject", "")
                    st.session_state["email_to"] = email_json.get("mailto", "")
                    st.session_state["jd"] = jd_input
                    st.session_state["resume"] = resume_text

                except:
                    st.error("❌ Invalid JSON returned from LLM")
                    st.stop()

            st.rerun()  # Refresh only UI state

    # Step 4 — Email Preview + Remarks + Regenerate (Always visible)
    if "email_body" in st.session_state:

        # Always re-render preview inside container
        with preview_container:
            st.subheader("Preview Email")

            preview_markdown = f"""
### 📬 Email Preview  
---

**📧 To:** {st.session_state['email_to']}

**📝 Subject:** {st.session_state['email_subject']}

---

### ✉️ Body:
{st.session_state['email_body']}
"""
            st.markdown(preview_markdown)

        # Remark Box (persists)
        user_remark = st.text_area(
            "Any changes you want? (Remarks)",
            key="remark_box",
            height=120
        )

        # Regenerate with remarks (updates preview only)
        if st.button("Regenerate with Remarks"):
            with st.spinner("Updating email..."):
                updated_res = generate_mail(
                    jd_text=st.session_state["jd"],
                    resume=st.session_state["resume"],
                    email=st.session_state["email_body"],
                    remark=user_remark,
                    edit=True
                )

                try:
                    import json
                    updated_json = json.loads(updated_res)

                    # Update session values → UI auto refreshes via rerun
                    st.session_state["email_body"] = updated_json.get("body", "")
                    st.session_state["email_subject"] = updated_json.get("subject", "")
                    st.session_state["email_to"] = updated_json.get("mailto", "")

                except:
                    st.error("❌ LLM returned invalid JSON.")

            st.rerun()  # Only preview container refreshes visually

        # Step 5 — Send Email Section (clears after sending)
        st.subheader("Send Email")

        subject = st.text_input("Subject:", st.session_state.get("email_subject", ""))
        recipient = st.text_input("Receiver Email:", st.session_state.get("email_to", ""))

        if st.button("Send Email Now"):
            if recipient.strip() == "":
                st.error("Enter receiver email.")
            else:
                with st.spinner("Sending..."):
                    resume_path = const.saransh_path if name == "saransh" else const.akshay

                    success = send_email(
                        subject=subject,
                        name=name,
                        body=st.session_state["email_body"],
                        receiver=recipient,
                        resume_path=resume_path
                    )
                    # success = send_email(subject, st.session_state["email_body"], recipient)
                    if success:
                        st.success("✅ Email Sent Successfully!")
                        st.session_state.clear()  # Clear only after send
                        st.rerun()
                    else:
                        st.error("❌ Failed to send email. Check credentials.")
