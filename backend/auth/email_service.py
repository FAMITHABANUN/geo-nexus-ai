
import logging
import os
import re
import smtplib
import html

from email.message import EmailMessage
from dotenv import load_dotenv
from urllib.parse import urlsplit
from backend.auth.config import PASSWORD_RESET_FRONTEND_URL


load_dotenv()

logger = logging.getLogger("geo_nexus.email")

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD")


def send_welcome_email(receiver_email: str, full_name: str):

    if not EMAIL_ADDRESS or not EMAIL_APP_PASSWORD:
        logger.warning("Email credentials are not configured.")
        return False

    if not isinstance(receiver_email, str) or not isinstance(full_name, str):
        logger.warning("Welcome email could not be sent: invalid input.")
        return False

    receiver_email = receiver_email.strip()
    full_name = full_name.strip()

    if (
        not receiver_email
        or len(receiver_email) > 254
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", receiver_email)
    ):
        logger.warning("Welcome email could not be sent: invalid email address.")
        return False

    if not full_name or len(full_name) > 150:
        logger.warning("Welcome email could not be sent: invalid name.")
        return False

    safe_name = html.escape(full_name)

    message = EmailMessage()

    message["Subject"] = "🎉 Welcome to GEO NEXUS AI!"
    message["From"] = EMAIL_ADDRESS
    message["To"] = receiver_email

    # Plain-text fallback
    message.set_content(
        f"""
Hello {full_name}! 👋

🎉 Welcome to GEO NEXUS AI!

Your account has been successfully created.

🌍 Explore geological documents.
🔍 Discover valuable geological information.
📊 Generate intelligent reports.
🧠 Experience smarter geological knowledge discovery.

We're excited to have you on this journey!

🚀 Explore. Discover. Analyze.

Best regards,
💜 GEO NEXUS AI Team

One Platform. Intelligent Geological Insights.
"""
    )

    # Premium HTML welcome email
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <body style="
        margin: 0;
        padding: 30px 12px;
        background-color: #090711;
        font-family: Arial, Helvetica, sans-serif;
        color: #f8fafc;
    ">
        <div style="
            max-width: 600px;
            margin: auto;
            background: #151020;
            border: 1px solid #49316f;
            border-radius: 18px;
            overflow: hidden;
        ">

            <div style="
                padding: 38px 25px;
                text-align: center;
                background: linear-gradient(135deg, #32105e, #17102d, #12304b);
            ">
                <div style="margin-bottom:18px;"><img src="cid:geo-nexus-logo" alt="GEO NEXUS AI Logo" width="110" style="display:block;width:110px;max-width:100%;height:auto;margin:0 auto;border:0;"></div>

                <h1 style="
                    color: #ffffff;
                    font-size: 28px;
                    letter-spacing: 2px;
                    margin: 15px 0 8px;
                ">
                    GEO NEXUS AI
                </h1>

                <p style="
                    color: #d8b4fe;
                    font-size: 13px;
                    letter-spacing: 2px;
                    margin: 0;
                ">
                    INTELLIGENT GEOLOGICAL INSIGHTS
                </p>
            </div>

            <div style="padding: 35px 30px;">

                <h2 style="
                    color: #c4b5fd;
                    font-size: 25px;
                    text-align: center;
                ">
                    🎉 Welcome Aboard!
                </h2>

                <p style="font-size: 16px; line-height: 1.7;">
                    Hello <strong style="color: #c4b5fd;">{safe_name}</strong>! 👋
                </p>

                <p style="color: #d1d5db; line-height: 1.8;">
                    Your GEO NEXUS AI account has been successfully created.
                    We're delighted to have you join us on a smarter journey
                    through geological knowledge and discovery.
                </p>

                <div style="
                    background: #211735;
                    border: 1px solid #49316f;
                    border-radius: 12px;
                    padding: 22px;
                    margin: 25px 0;
                ">
                    <h3 style="color: #c4b5fd; margin-top: 0;">
                        🚀 Discover What's Ahead
                    </h3>

                    <p style="color: #e5e7eb; line-height: 1.9;">
                        📄 <strong>Document Intelligence</strong><br>
                        Explore geological documents with ease.<br><br>

                        🔍 <strong>Information Discovery</strong><br>
                        Extract meaningful geological information.<br><br>

                        📊 <strong>Smart Reporting</strong><br>
                        Generate structured geological reports.<br><br>

                        🧠 <strong>Knowledge Discovery</strong><br>
                        Turn document data into useful insights.
                    </p>
                </div>

                <p style="
                    text-align: center;
                    color: #e9d5ff;
                    font-size: 17px;
                    font-weight: bold;
                    line-height: 1.7;
                ">
                    🌍 Explore. Discover. Analyze. 🚀
                </p>

                <p style="
                    color: #9ca3af;
                    text-align: center;
                    line-height: 1.7;
                ">
                    Thank you for being part of our journey!
                    <br>
                    We're excited to explore new possibilities with you. 💜
                </p>

            </div>

            <div style="
                background: #0d0a16;
                padding: 22px;
                text-align: center;
                border-top: 1px solid #35234e;
            ">
                <p style="
                    color: #c4b5fd;
                    font-size: 14px;
                    font-weight: bold;
                ">
                    💜 GEO NEXUS AI Team
                </p>

                <p style="
                    color: #9ca3af;
                    font-size: 12px;
                ">
                    One Platform. Intelligent Geological Insights.
                </p>
            </div>

        </div>
    </body>
    </html>
    """

    message.add_alternative(html_content, subtype="html")

    # Embed GEO NEXUS AI logo inside the welcome email
    html_part = message.get_payload()[-1]
    logo_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "public", "geo-nexus-logo.png")
    )

    if os.path.isfile(logo_path):
        try:
            with open(logo_path, "rb") as logo_file:
                logo_data = logo_file.read()

            html_part.add_related(
                logo_data,
                maintype="image",
                subtype="png",
                cid="<geo-nexus-logo>",
                disposition="inline",
                filename="geo-nexus-logo.png"
            )
        except OSError:
            logger.warning("Welcome email logo could not be loaded.")
    else:
        logger.warning("Welcome email logo file was not found.")

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_APP_PASSWORD)
            server.send_message(message)

        logger.info("Welcome email sent successfully.")
        return True

    except (smtplib.SMTPException, OSError):
        logger.warning("Welcome email delivery failed.")
        return False


def send_password_reset_email(
    receiver_email: str,
    full_name: str,
    reset_url: str
) -> bool:
    """Send a password-reset link through the configured Gmail account."""

    if not EMAIL_ADDRESS or not EMAIL_APP_PASSWORD:
        logger.warning("Email credentials are not configured.")
        return False

    if not all(isinstance(value, str) for value in (
        receiver_email, full_name, reset_url
    )):
        logger.warning("Password-reset email input is invalid.")
        return False

    receiver_email = receiver_email.strip()
    full_name = full_name.strip()

    if (
        not receiver_email
        or len(receiver_email) > 254
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", receiver_email)
        or not full_name
        or len(full_name) > 150
    ):
        logger.warning("Password-reset email recipient details are invalid.")
        return False

    try:
        expected = urlsplit(PASSWORD_RESET_FRONTEND_URL)
        supplied = urlsplit(reset_url)

        if (
            supplied.scheme != expected.scheme
            or supplied.netloc != expected.netloc
            or supplied.path != "/"
            or supplied.fragment
            or not supplied.query.startswith("reset_token=")
        ):
            logger.warning("Password-reset URL failed validation.")
            return False
    except ValueError:
        logger.warning("Password-reset URL failed validation.")
        return False

    safe_name = html.escape(full_name)
    safe_url = html.escape(reset_url, quote=True)

    message = EmailMessage()
    message["Subject"] = "Reset your GEO NEXUS AI password"
    message["From"] = EMAIL_ADDRESS
    message["To"] = receiver_email

    message.set_content(
        f"""Hello {full_name},

We received a request to reset your GEO NEXUS AI password.

Use this secure link to choose a new password:
{reset_url}

This link expires in 30 minutes and can only be used once.

If you did not request this change, you can safely ignore this email.

Regards,
GEO NEXUS AI Team
"""
    )

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:30px 12px;background:#090711;
                 font-family:Arial,Helvetica,sans-serif;color:#f8fafc;">
      <div style="max-width:600px;margin:auto;background:#151020;
                  border:1px solid #49316f;border-radius:18px;padding:32px;">
        <h2 style="color:#e9d5ff;text-align:center;">
          GEO NEXUS AI
        </h2>
        <h3 style="color:#f8fafc;">Password reset request</h3>
        <p>Hello {safe_name},</p>
        <p>We received a request to reset your account password.</p>
        <p style="text-align:center;margin:30px 0;">
          <a href="{safe_url}"
             style="background:#d6a84f;color:#17111f;padding:14px 24px;
                    border-radius:9px;text-decoration:none;font-weight:bold;">
            Reset my password
          </a>
        </p>
        <p style="color:#c4b5fd;">
          This link expires in 30 minutes and can only be used once.
        </p>
        <p style="color:#9ca3af;">
          If you did not request this change, ignore this email.
          Your password will remain unchanged.
        </p>
        <hr style="border:0;border-top:1px solid #35234e;">
        <p style="color:#9ca3af;font-size:12px;text-align:center;">
          GEO NEXUS AI Team ? Intelligent Geological Insights
        </p>
      </div>
    </body>
    </html>
    """

    message.add_alternative(html_content, subtype="html")


    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_APP_PASSWORD)
            server.send_message(message)

        logger.info("Password-reset email sent successfully.")
        return True

    except (smtplib.SMTPException, OSError):
        logger.warning("Password-reset email delivery failed.")
        return False
