import os
import smtplib
from email.mime.text import MIMEText
import requests
 
 
def send_email(to_email, subject, body):
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS")
    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", 587))
 
    if not smtp_user or not smtp_pass:
        print("SMTP not configured; skipping email.")
        return False
 
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = to_email
 
    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, [to_email], msg.as_string())
        return True
    except Exception as e:
        print(f"Email send failed: {e}")
        return False
 
 
def send_sms(to_phone, message):
    client_id = os.environ.get("HUBTEL_CLIENT_ID")
    client_secret = os.environ.get("HUBTEL_CLIENT_SECRET")
    sender_id = os.environ.get("HUBTEL_SENDER_ID", "GuestHouse")
 
    if not client_id or not client_secret:
        print("Hubtel not configured; skipping SMS.")
        return False
 
    url = "https://smsc.hubtel.com/v1/messages/send"
    params = {"clientid": client_id, "clientsecret": client_secret,
              "from": sender_id, "to": to_phone, "content": message}
    try:
        resp = requests.get(url, params=params, timeout=10)
        return resp.status_code == 200
    except Exception as e:
        print(f"SMS send failed: {e}")
        return False
