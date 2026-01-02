
import os
import yaml
import smtplib
import streamlit as st
from llm import call_llm 
from email import encoders
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from pdf_reader import pdf_to_markdown
import streamlit_authenticator as stauth
from streamlit import session_state as state
from email.mime.multipart import MIMEMultipart

# ------------------------------
# Load Resume
# ------------------------------
def load_resume(name):
    """
    Loads the resume for a given user and converts it to markdown.
    Includes full exception handling for invalid profile and file issues.
    """
    try:
        path = ""

        # -----------------------------------------
        # Validate name and map to resume path
        # -----------------------------------------
        if not name or not isinstance(name, str):
            return "❌ ERROR: Invalid profile name."

        if name.lower() == "saransh":
            path = st.secrets["saransh_path"]

        elif name.lower() == "akshay":
            path = st.secrets["akshay_path"]

        else:
            return f"❌ ERROR: Unknown profile '{name}'."

        # -----------------------------------------
        # Ensure the file path exists
        # -----------------------------------------
        if not path or not os.path.exists(path):
            return f"❌ ERROR: Resume file not found for profile '{name}'. Path → {path}"

        # -----------------------------------------
        # Convert PDF to markdown
        # (pdf_to_markdown already has exception handling)
        # -----------------------------------------
        resume_md = pdf_to_markdown(path)

        if not resume_md or "❌" in resume_md:
            # propagate error coming from pdf_to_markdown
            return f"❌ ERROR: Failed to read resume for '{name}'.\n{resume_md}"

        return resume_md

    except Exception as e:
        return f"❌ Unexpected error in load_resume(): {str(e)}"

# ------------------------------
# LLM FUNCTION
# ------------------------------
def generate_mail(jd_text, resume, email=None, remark=None, edit=False):
    """
    Generates an email using the LLM.
    Includes full exception handling for prompt creation and API errors.
    """

    try:
        # ----------------------------------------------------
        # Input validation
        # ----------------------------------------------------
        if not jd_text or not isinstance(jd_text, str):
            return "❌ ERROR: Job description text is missing."

        if not resume or not isinstance(resume, str):
            return "❌ ERROR: Resume text is missing."

        if edit:
            # For edit mode we must have email + remark
            if not email or not isinstance(email, str):
                return "❌ ERROR: Original email content is missing."

            if remark is None:
                remark = ""  # allow empty remarks safely

        # ----------------------------------------------------
        # Create prompt safely
        # ----------------------------------------------------
        try:
            if edit:
                prompt = st.secrets["Email_corrector"].format(
                    email=email,
                    jd=jd_text,
                    resume=resume,
                    remark=remark,
                    json_format=st.secrets["json_format"]
                )
            else:
                prompt = st.secrets["Email_generator"].format(
                    jd=jd_text,
                    resume=resume,
                    json_format=st.secrets["json_format"]
                )

        except Exception as e:
            return f"❌ ERROR: Failed to build LLM prompt → {str(e)}"

        # ----------------------------------------------------
        # LLM Call (already has exception handling internally)
        # ----------------------------------------------------
        response = call_llm(prompt)

        if not response or "❌" in response:
            print("response nahi bana LLm se aaya hai ")
            return f"❌ ERROR: LLM failed to generate email.\n{response}"

        return response

    except Exception as e:
        return f"❌ Unexpected error in generate_mail(): {str(e)}"

# ------------------------------
# SEND EMAIL FUNCTION
# ------------------------------
def send_email(subject, name, body, receiver):
    """
    Sends an email with subject, body, receiver, and resume attachment.
    Includes full exception handling for credentials, SMTP errors, attachment issues, etc.
    """

    try:
        # ----------------------------------------------------
        # Validate Inputs
        # ----------------------------------------------------
        # ----------------------------------------------------
        # Load Gmail Credentials
        # ----------------------------------------------------
        if name=="saransh":
            resume_path = st.secrets["saransh_path"] 
            sender_email = st.secrets["SENDER_EMAIL"]
            app_password = st.secrets["APP_PASSWORD"]
        else:
            resume_path = st.secrets["akshay_path"]
            sender_email = st.secrets["SENDER_EMAIL"]
            app_password = st.secrets["APP_PASSWORD"]

        if not subject or not isinstance(subject, str):
            return False, "❌ ERROR: Subject cannot be empty."

        if not body or not isinstance(body, str):
            return False, "❌ ERROR: Email body cannot be empty."

        if not receiver or "@" not in receiver:
            return False, "❌ ERROR: Invalid receiver email address."

        if not resume_path:
            return False, "❌ ERROR: Resume file path missing."

        if not os.path.exists(resume_path):
            return False, f"❌ ERROR: Resume file not found at {resume_path}"

        
        

        if not sender_email or not app_password:
            return False, "❌ ERROR: Missing Gmail credentials in .env"

        # ----------------------------------------------------
        # Build Email Message
        # ----------------------------------------------------
        try:
            msg = MIMEMultipart()
            msg["From"] = sender_email
            msg["To"] = receiver
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))
        except Exception as e:
            return False, f"❌ ERROR creating email object → {str(e)}"

        # ----------------------------------------------------
        # Attach Resume PDF
        # ----------------------------------------------------
        try:
            with open(resume_path, "rb") as file:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(file.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f'attachment; filename="{os.path.basename(resume_path)}"',
            )
            msg.attach(part)
        except Exception as e:
            return False, f"❌ ERROR attaching resume → {str(e)}"

        # ----------------------------------------------------
        # Send Email
        # ----------------------------------------------------
        try:
            server = smtplib.SMTP("smtp.gmail.com", 587)
            server.starttls()

            try:
                server.login(sender_email, app_password)
            except Exception as e:
                server.quit()
                return False, f"❌ ERROR logging into Gmail → {str(e)}"

            try:
                server.sendmail(sender_email, receiver, msg.as_string())
            except Exception as e:
                server.quit()
                return False, f"❌ ERROR sending email → {str(e)}"

            server.quit()
            return True, "✔ Email Sent Successfully"

        except Exception as e:
            return False, f"❌ ERROR connecting to Gmail server → {str(e)}"

    except Exception as e:
        return False, f"❌ Unexpected error in send_email(): {str(e)}"

# ------------------------------
# Authentication Code
# ------------------------------
# Load credentials from secrets instead of config.yaml
import streamlit as st
import streamlit_authenticator as stauth

# Must be first Streamlit command
st.set_page_config(layout="wide")

# Load credentials from Streamlit secrets and convert to mutable dict
# This is necessary because streamlit_authenticator modifies the credentials
config = {
    'credentials': {
        'usernames': {
            username: {
                'name': user_data['name'],
                'email': user_data['email'],
                'password': user_data['password']
            }
            for username, user_data in st.secrets["credentials"]["usernames"].items()
        }
    },
    'cookie': {
        'name': st.secrets["cookie"]["name"],
        'key': st.secrets["cookie"]["key"],
        'expiry_days': st.secrets["cookie"]["expiry_days"]
    }
}

authenticator = stauth.Authenticate(
    config['credentials'],
    config['cookie']['name'],
    config['cookie']['key'],
    config['cookie']['expiry_days']
)

# Login
authenticator.login(location='main')


# Check authentication status from session state
if st.session_state.get("authentication_status"):
    authenticator.logout('Logout', 'sidebar')
    st.sidebar.write(f"Welcome *{st.session_state['name']}*")
    # ------------------------------
    # BEAUTIFUL UI
    # ------------------------------
    st.set_page_config(layout="wide")
    st.title("📩 Auto Job-Application Mail Generator App")

    # --------------------------------------------
    # PROFILE SELECTION
    # --------------------------------------------
    st.markdown("### 👤 Select Profile")
    name = st.selectbox("Select Profile", ["Select", "saransh", "akshay"])

    if name != "Select":

        # ----------------------------------------------------
        # Load Resume Safely
        # ----------------------------------------------------
        resume_text = load_resume(name)

        if not resume_text or "❌" in resume_text:
            st.error(resume_text)
        else:

            # -----------------------------
            # MAIN TWO COLUMNS (JD + PREVIEW)
            # -----------------------------
            col1, col2 = st.columns([1, 1], gap="large")

            # --------------------------------------------
            # LEFT → JOB DESCRIPTION
            # --------------------------------------------
            with col1:
                st.markdown("### 📝 Job Description")

                jd_input = st.text_area(
                    "",
                    placeholder="Paste the Job Description here...",
                    height=350
                )

                # SHOW GENERATE BUTTON ONLY IF EMAIL NOT YET GENERATED
                if "email_body" not in state:
                    if st.button("Generate Email", use_container_width=True):
                        if jd_input.strip() == "":
                            st.error("Please paste the job description.")
                        else:
                            with st.spinner("Generating email..."):

                                response = generate_mail(
                                    jd_text=jd_input,
                                    resume=resume_text
                                )

                                # If LLM returned an error
                                if "❌" in response:
                                    st.error(response)
                                else:
                                    # Try parsing JSON from LLM
                                    import json
                                    try:
                                        email_json = response
                                        state.email_body = email_json.get("body", "")
                                        state.email_subject = email_json.get("subject", "")
                                        state.email_to = email_json.get("mailto", "")
                                        state.jd = jd_input
                                        state.resume = resume_text
                                    except Exception as e:
                                        st.error("❌ Invalid JSON returned from LLM.")
                                        st.error(str(e))

                            st.rerun()

            # --------------------------------------------
            # RIGHT → EMAIL PREVIEW
            # --------------------------------------------
            with col2:

                if "email_body" in state:
                    st.markdown("### 📬 Email Preview")

                    preview_html = f"""
                    <div style="
                        border:1px solid #cccccc;
                        padding:15px;
                        border-radius:10px;
                        height:350px;
                        overflow-y:scroll;
                        background-color:#ffffff;
                        color:#000000;
                    ">
                        <b>📧 To:</b> {state.email_to}<br>
                        <b>📝 Subject:</b> {state.email_subject}<br>
                        <hr>
                        <pre style="white-space:pre-wrap; font-size:15px; color:#000000;">
    {state.email_body}
                        </pre>
                    </div>
                    """

                    st.markdown(preview_html, unsafe_allow_html=True)

            # ================================================================
            #   BELOW TWO MAIN BOXES → NEW SECTION (SIDE-BY-SIDE)
            # ================================================================
            if "email_body" in state:

                sec1, sec2 = st.columns([1, 1], gap="large")

                # --------------------------------------------
                # LEFT → IMPROVE EMAIL
                # --------------------------------------------
                with sec1:
                    st.markdown("### ✏️ Improve Email")

                    user_remark = st.text_area(
                        "",
                        key="remark_box",
                        placeholder="Write your remarks here...",
                        height=150
                    )

                    if st.button("Regenerate with Remarks", use_container_width=True):
                        with st.spinner("Updating email..."):

                            updated_res = generate_mail(
                                jd_text=state.jd,
                                resume=state.resume,
                                email=state.email_body,
                                remark=user_remark,
                                edit=True
                            )

                            # If LLM returned error message
                            if "❌" in updated_res:
                                st.error(updated_res)
                            else:
                                import json
                                try:
                                    updated_json = updated_res
                                    state.email_body = updated_json.get("body", "")
                                    state.email_subject = updated_json.get("subject", "")
                                    state.email_to = updated_json.get("mailto", "")
                                except Exception as e:
                                    st.error("❌ LLM returned invalid JSON.")
                                    st.error(str(e))

                        st.rerun()

                # --------------------------------------------
                # RIGHT → SEND EMAIL
                # --------------------------------------------
                with sec2:
                    st.markdown("### 📤 Send Email")

                    subject = st.text_input("Subject:", state.get("email_subject", ""))
                    recipient = st.text_input("Receiver Email:", state.get("email_to", ""))

                    if st.button("Send Email Now", type="primary", use_container_width=True):

                        if recipient.strip() == "":
                            st.error("Enter receiver email.")
                        else:
                            with st.spinner("Sending..."):

                                

                                success, message = send_email(
                                    subject=subject,
                                    name=name,
                                    body=state.email_body,
                                    receiver=recipient,
                                    
                                )

                                if success:
                                    st.success(message)
                                    # Only clear email-related keys, NOT authentication keys
                                    keys_to_clear = ['email_body', 'email_subject', 'email_to', 'jd', 'resume']
                                    for key in keys_to_clear:
                                        if key in st.session_state:
                                            del st.session_state[key]
                                    st.rerun()
                                    
elif st.session_state.get("authentication_status") == False:
    st.error("❌ Username/password is incorrect")
    
else:
    st.warning("⚠️ Please enter your username and password")

