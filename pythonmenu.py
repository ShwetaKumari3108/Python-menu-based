import streamlit as st
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import pywhatkit as kit
from twilio.rest import Client as TwilioClient
import requests
import tweepy
from linkedin_api import Linkedin
from instagrapi import Client as InstaClient
from PIL import Image
from datetime import datetime, timedelta
import threading
import os
import json
import base64

# ========== Page & CSS Config ==========
st.set_page_config(page_title="📡 All-in-One Communication Suite", layout="centered")

# background image styling
bg_url = "https://t3.ftcdn.net/jpg/07/52/70/74/360_F_752707422_6wyWHXR0SRmVyvmR2NCObNTW7RbCmSKq.jpg"
st.markdown(f"""
<style>
.stApp {{
    background: url("{bg_url}");
    background-size: cover;
    background-attachment: fixed;
    background-position: center;
}}
.stApp::before {{
  content: "";
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: -1;
}}
body {{
    color: white;
}}
.stButton > button {{
    background-color: #007bff;
    color: white;
    font-weight: bold;
    border-radius: 10px;
    padding: 10px 20px;
}}
.stButton > button:hover {{
    background-color: #0056b3;
}}
</style>
""", unsafe_allow_html=True)

# ========== Sidebar ==========
st.sidebar.image("https://img.icons8.com/fluency/100/share-2.png", width=100)
st.sidebar.title("📡 Communication Suite")
menu = st.sidebar.radio("📌 Choose a Feature", (
    "Send Email",
    "Send WhatsApp Message",
    "Send SMS",
    "Make Phone Call",
    "Social Media Poster"
))

def save_to_log(data, file="post_history.json"):
    try:
        if os.path.exists(file):
            with open(file, "r") as f:
                logs = json.load(f)
        else:
            logs = []
        logs.append(data)
        with open(file, "w") as f:
            json.dump(logs, f, indent=4)
    except Exception as e:
        st.warning(f"Failed to log: {e}")

# ========== FEATURE MODULES ==========
if menu == "Send Email":
    st.header("📩 Send Email via Gmail")
    sender_email = st.text_input("Your Gmail Address")
    app_password = st.text_input("Gmail App Password", type="password")
    receiver_email = st.text_input("Recipient Email")
    subject = st.text_input("Subject")
    body = st.text_area("Message")
    attachment = st.file_uploader("📎 Attach File (Optional)")

    if st.button("Send Email"):
        try:
            msg = MIMEMultipart()
            msg["From"], msg["To"], msg["Subject"] = sender_email, receiver_email, subject
            msg.attach(MIMEText(body, "plain"))
            if attachment:
                part = MIMEText(attachment.getvalue(), "base64", "utf-8")
                part.add_header("Content-Disposition", f"attachment; filename={attachment.name}")
                msg.attach(part)
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(sender_email, app_password)
                server.sendmail(sender_email, receiver_email, msg.as_string())
            st.success("✅ Email sent successfully!")
        except Exception as e:
            st.error(f"❌ Failed to send email: {e}")

elif menu == "Send WhatsApp Message":
    st.header("💬 Send WhatsApp Message")
    phone = st.text_input("Phone Number (e.g., +91XXXXXXXXXX)")
    message = st.text_area("Message")
    send_now = st.checkbox("Send Instantly")

    if not send_now:
        hour = st.number_input("Hour (24h)", 0, 23, 12)
        minute = st.number_input("Minute", 0, 59, 0)

    if st.button("Send WhatsApp"):
        try:
            if send_now:
                kit.sendwhatmsg_instantly(phone, message, wait_time=10, tab_close=True)
            else:
                kit.sendwhatmsg(phone, message, int(hour), int(minute))
            st.success("✅ WhatsApp message sent!")
        except Exception as e:
            st.error(f"❌ Error: {e}")

elif menu == "Send SMS":
    st.header("📲 Send SMS via Twilio")
    sid = st.text_input("Twilio SID")
    token = st.text_input("Auth Token", type="password")
    from_number = st.text_input("Twilio Number")
    to_number = st.text_input("Recipient Number")
    sms_text = st.text_area("Message")

    if st.button("Send SMS"):
        try:
            client = TwilioClient(sid, token)
            msg = client.messages.create(body=sms_text, from_=from_number, to=to_number)
            st.success(f"✅ SMS sent! SID: {msg.sid}")
        except Exception as e:
            st.error(f"❌ Failed to send SMS: {e}")

elif menu == "Make Phone Call":
    st.header("📞 Make Call via Twilio")
    sid = st.text_input("Twilio SID")
    token = st.text_input("Auth Token", type="password")
    from_number = st.text_input("Twilio Number")
    to_number = st.text_input("Recipient Number")
    voice_message = st.text_area("Message to Speak")

    if st.button("Make Call"):
        try:
            client = TwilioClient(sid, token)
            twiml = f'<Response><Say>{voice_message}</Say></Response>'
            call = client.calls.create(to=to_number, from_=from_number, twiml=twiml)
            st.success(f"✅ Call placed! SID: {call.sid}")
        except Exception as e:
            st.error(f"❌ Call failed: {e}")

elif menu == "Social Media Poster":
    st.title("📣 Social Media Poster")
    message = st.text_area("📝 Post Message")
    uploaded_image = st.file_uploader("📷 Image (optional)", type=["jpg","jpeg","png"])

    image_path = None
    if uploaded_image:
        image_path = f"temp_{uploaded_image.name}"
        with open(image_path, "wb") as f:
            f.write(uploaded_image.getbuffer())

    schedule_enabled = st.checkbox("⏰ Schedule Post")
    if schedule_enabled:
        scheduled_time = st.datetime_input("Scheduled Time", value=datetime.now() + timedelta(minutes=1))

    platform = st.multiselect("Platforms", ["Instagram", "Facebook", "Twitter", "LinkedIn"])
    config = {}
    if "Instagram" in platform:
        config.update(insta_user=st.text_input("Instagram Username"), insta_pass=st.text_input("Instagram Password", type="password"))
    if "Facebook" in platform:
        config.update(fb_token=st.text_input("Facebook Page Token"), fb_page_id=st.text_input("Facebook Page ID"))
    if "Twitter" in platform:
        config.update(consumer_key=st.text_input("Twitter API Key"), consumer_secret=st.text_input("Twitter API Secret"),
                      access_token=st.text_input("Twitter Access Token"), access_secret=st.text_input("Access Token Secret"))
    if "LinkedIn" in platform:
        config.update(li_user=st.text_input("LinkedIn Email"), li_pass=st.text_input("LinkedIn Password", type="password"))

    st.subheader("👁️ Preview")
    st.markdown(f"**Message:** {message}")
    if uploaded_image:
        st.image(uploaded_image, width=300)

    def post_to_all():
        try:
            if "Instagram" in platform:
                insta = InstaClient(); insta.login(config["insta_user"], config["insta_pass"])
                if image_path: insta.photo_upload(image_path, message)
                st.success("✅ Instagram: Posted")
            if "Facebook" in platform:
                url = f"https://graph.facebook.com/{config['fb_page_id']}/photos" if image_path else f"https://graph.facebook.com/{config['fb_page_id']}/feed"
                data = {'access_token': config['fb_token'], 'message': message}
                files = {'source': open(image_path, "rb")} if image_path else None
                r = requests.post(url, data=data, files=files)
                r.ok and st.success("✅ Facebook: Posted") or st.error(f"Facebook error: {r.text}")
            if "Twitter" in platform:
                auth = tweepy.OAuth1UserHandler(config['consumer_key'], config['consumer_secret'],
                                                config['access_token'], config['access_secret'])
                api = tweepy.API(auth)
                image_path and api.update_with_media(image_path, status=message) or api.update_status(status=message)
                st.success("✅ Twitter: Posted")
            if "LinkedIn" in platform:
                linkedin = Linkedin(config['li_user'], config['li_pass'])
                urn = f"urn:li:person:{linkedin.get_profile()['profile_id']}"
                linkedin.post_share(urn=urn, text=message)
                st.success("✅ LinkedIn: Posted")
            save_to_log({"time": str(datetime.now()), "platforms": platform, "message": message})
        except Exception as e:
            st.error(f"❌ Posting Error: {e}")
        finally:
            if image_path and os.path.exists(image_path): os.remove(image_path)

    if st.button("🚀 Post Now"):
        if not message:
            st.warning("⚠️ Enter a message.")
        elif schedule_enabled and scheduled_time:
            delay = (scheduled_time - datetime.now()).total_seconds()
            if delay > 0:
                threading.Timer(delay, post_to_all).start()
                st.success(f"✅ Scheduled for {scheduled_time}")
            else:
                st.warning("Please choose a future time.")
        else:
            post_to_all()
