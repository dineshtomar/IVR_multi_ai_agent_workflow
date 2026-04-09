"""
TwilioAdapter: Converts IVR flow config + session state into TwiML responses.

Uses Redis to store per-call session state (current node, language, retry counts).
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

from twilio.twiml.voice_response import VoiceResponse, Gather, Dial


class TwilioAdapter:
    """Stateful IVR adapter that serves TwiML based on flow config and call session."""

    SESSION_KEY_PREFIX = "ivr:session:"
    SESSION_TTL = 3600  # seconds

    def __init__(self, redis_client: Any, base_webhook_url: str) -> None:
        self.redis = redis_client
        self.base_webhook_url = base_webhook_url.rstrip("/")

    # ------------------------------------------------------------------
    # Session helpers
    # ------------------------------------------------------------------

    async def get_session(self, call_sid: str) -> dict:
        raw = await self.redis.get(f"{self.SESSION_KEY_PREFIX}{call_sid}")
        if raw is None:
            return {}
        if isinstance(raw, (bytes, bytearray)):
            raw = raw.decode()
        return json.loads(raw)

    async def set_session(self, call_sid: str, session: dict, ttl: int = SESSION_TTL) -> None:
        await self.redis.setex(
            f"{self.SESSION_KEY_PREFIX}{call_sid}",
            ttl,
            json.dumps(session),
        )

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    async def handle_request(
        self,
        flow_id: str,
        flow_config: dict,
        call_sid: str,
        digits: str | None = None,
        speech_result: str | None = None,
    ) -> str:
        try:
            node_map: dict[str, dict] = {
                n["id"]: n for n in flow_config.get("nodes", [])
            }
            settings = flow_config.get("settings", {})
            language_default = flow_config.get("language_default", "en-US")
            entry_node = flow_config.get("entry_node", "")

            # Load or initialise session
            session = await self.get_session(call_sid)
            if not session:
                session = {
                    "current_node": entry_node,
                    "language": language_default,
                    "no_input_count": 0,
                    "invalid_count": 0,
                    "call_path": [],
                }

            current_node_id: str = session["current_node"]
            node = node_map.get(current_node_id)
            if node is None:
                return self._error_twiml()

            # Resolve transition when input is present
            input_value = digits or speech_result
            if input_value is not None or _node_requires_input(node):
                next_node_id = self._resolve_transition(
                    node=node,
                    digits=input_value,
                    session=session,
                    settings=settings,
                    flow_config=flow_config,
                )
                if next_node_id:
                    session["call_path"].append(current_node_id)
                    session["current_node"] = next_node_id
                    current_node_id = next_node_id
                    node = node_map.get(current_node_id)
                    if node is None:
                        return self._error_twiml()

            await self.set_session(call_sid, session)

            language: str = session.get("language", language_default)
            return self._node_to_twiml(
                node=node,
                flow_id=flow_id,
                call_sid=call_sid,
                language=language,
            )
        except Exception:
            logger.exception(
                "TwilioAdapter.handle_request failed for call_sid=%s flow_id=%s",
                call_sid, flow_id,
            )
            return self._error_twiml()

    # ------------------------------------------------------------------
    # Transition resolution  (mirrors SimulationEngine priority logic)
    # ------------------------------------------------------------------

    def _resolve_transition(
        self,
        node: dict,
        digits: str | None,
        session: dict,
        settings: dict,
        flow_config: dict,
    ) -> str | None:
        transitions = node.get("transitions", [])
        no_input_count: int = session.get("no_input_count", 0)
        invalid_count: int = session.get("invalid_count", 0)
        max_no_input: int = settings.get("no_input_max_retries", 3)
        max_invalid: int = settings.get("invalid_input_max_retries", 2)

        # Priority 1: max_retries_exceeded — escalation overrides retry loops
        for t in transitions:
            cond = t.get("condition", "")
            if cond == "max_retries_exceeded" and (
                no_input_count >= max_no_input or invalid_count >= max_invalid
            ):
                session["no_input_count"] = 0
                session["invalid_count"] = 0
                return t.get("next_node")

        # Priority 2a: exact input match (takes precedence over always)
        for t in transitions:
            cond = t.get("condition", "")
            m = re.match(r"input == '(.+)'", cond)
            if m and digits is not None and m.group(1) == digits:
                session["no_input_count"] = 0
                session["invalid_count"] = 0
                return t.get("next_node")

        # Priority 2b: always (unconditional forward — checked after explicit matches)
        for t in transitions:
            if t.get("condition", "") == "always":
                return t.get("next_node")

        # Priority 3: catch-all conditions (no_input / invalid_input)
        for t in transitions:
            cond = t.get("condition", "")
            if digits is None and cond == "no_input":
                session["no_input_count"] = no_input_count + 1
                return t.get("next_node")
            if digits is not None and cond == "invalid_input":
                session["invalid_count"] = invalid_count + 1
                return t.get("next_node")

        # No matching transition found
        return None

    # ------------------------------------------------------------------
    # TwiML generation
    # ------------------------------------------------------------------

    def _get_prompt_text(self, node: dict, language: str) -> str | None:
        """Extract prompt text from node.prompts dict, falling back gracefully."""
        prompts = node.get("prompts", {})
        if not prompts:
            return None
        # Direct language match
        prompt = prompts.get(language)
        if prompt is None:
            # Fallback: first available language
            prompt = next(iter(prompts.values()), None)
        if prompt is None:
            return None
        # prompt may be a dict (raw) or a LanguagePrompt-like object
        if isinstance(prompt, dict):
            return prompt.get("text")
        return getattr(prompt, "text", None)

    def _webhook_url(self, flow_id: str, call_sid: str) -> str:  # noqa: ARG002
        return f"{self.base_webhook_url}/{flow_id}"

    def _node_to_twiml(
        self,
        node: dict,
        flow_id: str,
        call_sid: str,
        language: str,
    ) -> str:
        node_type: str = node.get("type", "")
        prompt_text = self._get_prompt_text(node, language)
        response = VoiceResponse()
        webhook = self._webhook_url(flow_id, call_sid)

        if node_type == "play":
            if prompt_text:
                response.say(prompt_text)
            response.redirect(webhook)

        elif node_type in ("menu", "collect"):
            input_cfg = node.get("input", {})
            timeout = input_cfg.get("timeout_sec", 8) if isinstance(input_cfg, dict) else getattr(input_cfg, "timeout_sec", 8)
            max_digits = input_cfg.get("max_digits", 1) if isinstance(input_cfg, dict) else getattr(input_cfg, "max_digits", 1)
            gather = Gather(
                num_digits=max_digits,
                timeout=timeout,
                action=webhook,
                method="POST",
            )
            if prompt_text:
                gather.say(prompt_text)
            response.append(gather)
            # Fallback if no input received: redirect back to same endpoint
            response.redirect(webhook)

        elif node_type == "transfer":
            queue_id = node.get("queue_id")
            if not queue_id:
                return self._error_twiml()
            if prompt_text:
                response.say(prompt_text)
            dial = Dial()
            dial.queue(queue_id)
            response.append(dial)

        elif node_type == "voicemail":
            if prompt_text:
                response.say(prompt_text)
            response.record(
                action=webhook,
                method="POST",
                max_length=120,
                play_beep=True,
                finish_on_key="#",
            )

        elif node_type == "hangup":
            if prompt_text:
                response.say(prompt_text)
            response.hangup()

        else:
            # Unknown/condition node — redirect to allow flow to continue
            response.redirect(webhook)

        return str(response)

    def _error_twiml(self) -> str:
        response = VoiceResponse()
        response.say("We are experiencing technical difficulties. Please try again later.")
        response.hangup()
        return str(response)


# ---------------------------------------------------------------------------
# Module-level helper
# ---------------------------------------------------------------------------

def _node_requires_input(node: dict) -> bool:
    return bool(node.get("input"))
