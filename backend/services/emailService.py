import base64
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from email.message import EmailMessage
from core.config import settings
from asyncio import to_thread
def _get_gmail_service():
  creds_data = json.loads(settings.gmail_token_json)
  creds = Credentials.from_authorized_user_info(creds_data)
  if creds and creds.expired and creds.refresh_token:
    from google.auth.transport.requests import Request
    creds.refresh(Request())
  return build('gmail', 'v1', credentials=creds)
async def sendOtpEmail(toEmail: str, code: str, purpose: str) -> None:
  subjectMap = {"register": "Pulmo — Email Verification Code", "reset": "Pulmo — Password Reset Code"}
  bodyIntro = "Verify Your Email Address" if purpose == "register" else "Reset Your Password"
  subject = subjectMap.get(purpose, "Pulmo — Verification Code")
  htmlBody = f"""<div style="font-family:Arial,sans-serif;max-width:480px;margin:0 auto;padding:32px;background:#f8fafc;border-radius:12px;"><div style="text-align:center;margin-bottom:24px;"><h2 style="color:#0f766e;margin:0;">PulmoScan<span style="color:#1e293b;">AI</span></h2></div><div style="background:#ffffff;border-radius:8px;padding:32px;box-shadow:0 1px 3px rgba(0,0,0,0.08);"><p style="color:#334155;font-size:15px;margin-top:0;">Please Use The Following 6-Digit Code To {bodyIntro}:</p><div style="text-align:center;margin:28px 0;"><span style="display:inline-block;background:#f0fdfa;border:2px solid #0f766e;color:#0f766e;font-size:36px;font-weight:700;letter-spacing:12px;padding:16px 28px;border-radius:8px;">{code}</span></div><p style="color:#64748b;font-size:13px;margin-bottom:0;">This Code Expires In <strong>15 Minutes</strong>. Do Not Share It With Anyone!</p></div><p style="text-align:center;color:#94a3b8;font-size:12px;margin-top:20px;">Pulmo — AI-Powered Lung Cancer Detection</p></div>"""
  service = await to_thread(_get_gmail_service)
  message = EmailMessage()
  message.set_content(htmlBody, subtype='html')
  message['To'] = toEmail
  message['From'] = settings.gmail_sender_email
  message['Subject'] = subject
  encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
  await to_thread(service.users().messages().send(userId="me", body={'raw': encoded_message}).execute)
async def sendSubscriptionExpiredEmail(toEmail: str, oldPlanName: str, newPlanName: str) -> None:
  subject = "Pulmo — Subscription Expired"
  htmlBody = f"""<div style="font-family:Arial,sans-serif;max-width:480px;margin:0 auto;padding:32px;background:#f8fafc;border-radius:12px;"><div style="text-align:center;margin-bottom:24px;"><h2 style="color:#0f766e;margin:0;">PulmoScan<span style="color:#1e293b;">AI</span></h2></div><div style="background:#ffffff;border-radius:8px;padding:32px;box-shadow:0 1px 3px rgba(0,0,0,0.08);"><h3 style="color:#0f766e;margin-top:0;font-size:20px;">Subscription Expired</h3><p style="color:#334155;font-size:15px;line-height:1.6;">Your <strong>{oldPlanName}</strong> Subscription Has Expired! Your Account Has Been Reverted To The <strong>{newPlanName}</strong> Plan!</p><div style="margin:24px 0;padding:16px;background:#f0fdfa;border-radius:8px;border:1px solid #ccfbf1;color:#0f766e;font-size:14px;text-align:center;font-weight:600;">You Can Upgrade Again At Any Time To Restore Premium Features!</div><p style="color:#64748b;font-size:13px;margin-bottom:0;">Thank You For Using PulmoScanAI!</p></div><p style="text-align:center;color:#94a3b8;font-size:12px;margin-top:20px;">Pulmo — AI-Powered Lung Cancer Detection</p></div>"""
  service = await to_thread(_get_gmail_service)
  message = EmailMessage()
  message.set_content(htmlBody, subtype='html')
  message['To'] = toEmail
  message['From'] = settings.gmail_sender_email
  message['Subject'] = subject
  encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
  await to_thread(service.users().messages().send(userId="me", body={'raw': encoded_message}).execute)