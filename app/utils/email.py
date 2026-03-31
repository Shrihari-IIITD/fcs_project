"""
Email utilities for sending OTP and notifications
For development, uses console output or local SMTP server
For production, configure real SMTP settings
"""
import logging
from typing import Optional
import asyncio

from app.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    """
    Email service for sending OTPs and notifications
    Uses simulation mode for development
    """
    
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD
        self.from_email = settings.EMAIL_FROM
        self.simulation_mode = True  # Set to False in production
    
    async def send_email(
        self, 
        to_email: str, 
        subject: str, 
        body: str,
        html_body: Optional[str] = None
    ) -> bool:
        """
        Send an email
        Returns True if successful, False otherwise
        """
        if self.simulation_mode:
            # In simulation mode, log the email instead of sending
            logger.info(f"""
            ============ SIMULATED EMAIL ============
            To: {to_email}
            Subject: {subject}
            Body: {body}
            ==========================================
            """)
            print(f"""
            ============ SIMULATED EMAIL ============
            To: {to_email}
            Subject: {subject}
            Body: {body}
            ==========================================
            """)
            return True
        
        try:
            # Production email sending would go here
            # Using aiosmtplib for async email sending
            import aiosmtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            message = MIMEMultipart("alternative")
            message["From"] = self.from_email
            message["To"] = to_email
            message["Subject"] = subject
            
            # Add plain text part
            part1 = MIMEText(body, "plain")
            message.attach(part1)
            
            # Add HTML part if provided
            if html_body:
                part2 = MIMEText(html_body, "html")
                message.attach(part2)
            
            await aiosmtplib.send(
                message,
                hostname=self.smtp_host,
                port=self.smtp_port,
                username=self.smtp_user if self.smtp_user else None,
                password=self.smtp_password if self.smtp_password else None,
            )
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False
    
    async def send_otp_email(self, to_email: str, otp: str, purpose: str = "verification") -> bool:
        """
        Send OTP email for verification
        """
        subject = f"Your Secure Job Platform {purpose.title()} Code"
        body = f"""
Hello,

Your one-time password (OTP) for {purpose} is: {otp}

This code will expire in {settings.OTP_EXPIRY_MINUTES} minutes.

If you did not request this code, please ignore this email.

Best regards,
Secure Job Search Platform Team
        """
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6;">
            <h2 style="color: #2c3e50;">Secure Job Search Platform</h2>
            <p>Hello,</p>
            <p>Your one-time password (OTP) for {purpose} is:</p>
            <div style="background-color: #f4f4f4; padding: 20px; text-align: center; margin: 20px 0;">
                <span style="font-size: 32px; font-weight: bold; letter-spacing: 5px; color: #3498db;">
                    {otp}
                </span>
            </div>
            <p>This code will expire in <strong>{settings.OTP_EXPIRY_MINUTES} minutes</strong>.</p>
            <p style="color: #7f8c8d; font-size: 12px;">
                If you did not request this code, please ignore this email.
            </p>
            <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
            <p style="color: #95a5a6; font-size: 11px;">
                This is an automated message from Secure Job Search Platform.
            </p>
        </body>
        </html>
        """
        
        return await self.send_email(to_email, subject, body, html_body)
    
    async def send_welcome_email(self, to_email: str, first_name: str) -> bool:
        """
        Send welcome email after successful registration
        """
        subject = "Welcome to Secure Job Search Platform!"
        body = f"""
Hello {first_name},

Welcome to Secure Job Search Platform! Your account has been successfully created and verified.

You can now:
- Complete your professional profile
- Upload your resume securely
- Search and apply for jobs
- Connect with other professionals

Best regards,
Secure Job Search Platform Team
        """
        
        return await self.send_email(to_email, subject, body)


# Create singleton instance
email_service = EmailService()


class SMSService:
    """
    SMS service for phone OTP verification
    Uses simulation mode for development
    """
    
    def __init__(self):
        self.simulation_mode = True  # Set to False in production
    
    async def send_sms(self, phone_number: str, message: str) -> bool:
        """
        Send SMS message
        Returns True if successful
        """
        if self.simulation_mode:
            logger.info(f"""
            ============ SIMULATED SMS ============
            To: {phone_number}
            Message: {message}
            =======================================
            """)
            print(f"""
            ============ SIMULATED SMS ============
            To: {phone_number}
            Message: {message}
            =======================================
            """)
            return True
        
        # Production SMS sending would go here (Twilio, AWS SNS, etc.)
        return False
    
    async def send_otp_sms(self, phone_number: str, otp: str) -> bool:
        """
        Send OTP via SMS
        """
        message = f"Your Secure Job Platform verification code is: {otp}. Valid for {settings.OTP_EXPIRY_MINUTES} minutes."
        return await self.send_sms(phone_number, message)


# Create singleton instance
sms_service = SMSService()
