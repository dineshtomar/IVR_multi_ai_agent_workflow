from twilio.request_validator import RequestValidator
from app.core.config import settings


def validate_twilio_signature(request_url: str, params: dict, signature: str) -> bool:
    if not settings.TWILIO_AUTH_TOKEN:
        return True  # Skip validation in dev
    validator = RequestValidator(settings.TWILIO_AUTH_TOKEN)
    return validator.validate(request_url, params, signature)
