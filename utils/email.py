import requests
from config import RESEND_API_KEY, EMAIL_FROM

def send_verification_email(to_email, verification_link):
    url = "https://api.resend.com/emails"
    headers = {
        "Authorization": f"Bearer {RESEND_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "from": EMAIL_FROM,
        "to": [to_email],
        "subject": "Verify your account",
        "html": f"<p>Click <a href='{verification_link}'>here</a> to verify your email.</p>"
    }
    response = requests.post(url, json=data, headers=headers)
    return response.status_code == 200
