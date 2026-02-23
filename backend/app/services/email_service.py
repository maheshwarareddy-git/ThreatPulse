import aiosmtplib
from email.message import EmailMessage
from jinja2 import Environment, FileSystemLoader, select_autoescape
import structlog
import os
from app.core.config import settings

logger = structlog.get_logger()

# Set up Jinja2 environment for email templates
template_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
if not os.path.exists(template_dir):
    os.makedirs(template_dir)

env = Environment(
    loader=FileSystemLoader(template_dir),
    autoescape=select_autoescape(['html', 'xml'])
)

async def send_email(to_email: str, subject: str, template_name: str, context: dict):
    """
    Sends an async email using aiosmtplib and Jinja2 templates.
    """
    if not settings.SMTP_SERVER or not settings.SMTP_USER:
        logger.warning("email_skipped_no_config", to_email=to_email, subject=subject)
        return False
        
    try:
        # Load and render the template
        template = env.get_template(template_name)
        html_content = template.render(**context)
        
        # Construct the email
        message = EmailMessage()
        message["From"] = settings.FROM_EMAIL
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content("Please enable HTML to view this message.")
        message.add_alternative(html_content, subtype='html')
        
        # Send using async SMTP client
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_SERVER,
            port=settings.SMTP_PORT,
            start_tls=True if settings.SMTP_PORT == 587 else False,
            use_tls=True if settings.SMTP_PORT == 465 else False,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD
        )
        
        logger.info("email_sent", to=to_email, subject=subject)
        return True
        
    except Exception as e:
        logger.error("email_failed", error=str(e), to=to_email)
        return False
