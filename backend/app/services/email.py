import structlog

logger = structlog.get_logger()

async def send_high_severity_alert(attack_data: dict, to_email: str = "admin@threatpulse.com"):
    """
    Sends an email alert for high severity attacks.
    For demonstration purposes, this will simply log the alert.
    If actual SMTP is configured later, it would integrate here.
    """
    logger.warning(
        "EMAIL_ALERT_TRIGGERED", 
        subject="[ThreatPulse] High Severity Attack Detected!",
        to=to_email,
        attack_ip=attack_data.get('source_ip'),
        username_attempted=attack_data.get('username'),
        severity=attack_data.get('severity')
    )
    # E.g. aiosmtplib.send(...)
    return True
