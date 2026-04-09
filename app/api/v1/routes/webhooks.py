from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import Response
from uuid import UUID
from app.core.config import settings
from app.core.redis import get_redis
from app.db.repositories.flow_repo import FlowRepository
from app.api.dependencies import get_db
from app.integrations.twilio.adapter import TwilioAdapter
from app.integrations.twilio.webhook_handler import validate_twilio_signature

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def _canonical_url(request: Request) -> str:
    """Reconstruct the public-facing URL Twilio signed, from settings."""
    base = settings.WEBHOOK_BASE_URL.rstrip("/")
    path = request.url.path
    qs = request.url.query
    return f"{base}{path}?{qs}" if qs else f"{base}{path}"


@router.post("/twilio/{flow_id}")
async def twilio_webhook(
    flow_id: UUID,
    request: Request,
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    form_data = dict(await request.form())
    call_sid = form_data.get("CallSid", "")
    digits = form_data.get("Digits") or None
    speech_result = form_data.get("SpeechResult") or None

    signature = request.headers.get("X-Twilio-Signature", "")
    if not validate_twilio_signature(_canonical_url(request), form_data, signature):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature")

    repo = FlowRepository(db)
    flow = await repo.get(flow_id)
    if not flow or not flow.flow_config:
        from twilio.twiml.voice_response import VoiceResponse
        r = VoiceResponse()
        r.say("Flow not found.")
        r.hangup()
        return Response(content=str(r), media_type="application/xml")

    adapter = TwilioAdapter(
        redis_client=redis,
        base_webhook_url=f"{settings.WEBHOOK_BASE_URL}/webhooks/twilio",
    )
    twiml = await adapter.handle_request(
        flow_id=str(flow_id),
        flow_config=flow.flow_config,
        call_sid=call_sid,
        digits=digits,
        speech_result=speech_result,
    )
    return Response(content=twiml, media_type="application/xml")
