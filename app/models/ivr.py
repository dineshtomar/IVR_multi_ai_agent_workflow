from __future__ import annotations
from enum import Enum
from typing import Any, ClassVar, Literal
from pydantic import BaseModel, Field, field_validator, model_validator
import uuid


class NodeType(str, Enum):
    PLAY = "play"
    MENU = "menu"
    COLLECT = "collect"
    TRANSFER = "transfer"
    VOICEMAIL = "voicemail"
    HANGUP = "hangup"
    CONDITION = "condition"


class TTSEngine(str, Enum):
    POLLY = "aws_polly"
    GOOGLE = "google_tts"
    ELEVENLABS = "elevenlabs"
    AZURE = "azure_tts"


class LanguagePrompt(BaseModel):
    text: str
    ssml: str | None = None
    voice: str = "Joanna"
    tts_engine: TTSEngine = TTSEngine.POLLY
    audio_url: str | None = None
    tts_cache_key: str | None = None


class InputConfig(BaseModel):
    type: Literal["dtmf", "speech", "hybrid"] = "dtmf"
    max_digits: int = Field(default=1, ge=1, le=20)
    timeout_sec: int = Field(default=8, ge=1, le=60)
    finish_on_key: str = "#"
    speech_model: str | None = None
    collect_field: str | None = None


_ALLOWED_CONDITIONS: frozenset[str] = frozenset({
    "always", "no_input", "invalid_input", "max_retries_exceeded",
    "agent_answered", "queue_timeout", "queue_empty",
    "recording_complete", "input_valid",
})


class TransitionCondition(BaseModel):
    condition: str
    next_node: str | None = None
    action: str | None = None
    value: str | None = None
    retry: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("condition")
    @classmethod
    def validate_condition(cls, v: str) -> str:
        if v in _ALLOWED_CONDITIONS:
            return v
        if v.startswith("input ==") or v.startswith("input !="):
            return v
        raise ValueError(f"Invalid condition: '{v}'")


class ValidationConfig(BaseModel):
    type: Literal["regex", "length", "enum", "numeric"] = "regex"
    pattern: str | None = None
    min_length: int | None = None
    max_length: int | None = None
    allowed_values: list[str] | None = None
    on_fail_node: str | None = None


class IVRNode(BaseModel):
    id: str = Field(default_factory=lambda: f"node_{uuid.uuid4().hex[:8]}")
    type: NodeType
    name: str
    prompts: dict[str, LanguagePrompt] = Field(default_factory=dict)
    input: InputConfig | None = None
    validation: ValidationConfig | None = None
    queue_id: str | None = None
    transitions: list[TransitionCondition] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_node_requirements(self) -> "IVRNode":
        if self.type == NodeType.MENU and self.input is None:
            raise ValueError("Menu nodes must have input config")
        if self.type == NodeType.TRANSFER and self.queue_id is None:
            raise ValueError("Transfer nodes must specify queue_id")
        return self


class OperatingHours(BaseModel):
    timezone: str = "UTC"
    schedule: dict[str, str]
    on_closed: str


class IVRQueue(BaseModel):
    id: str
    name: str
    priority: int = Field(default=5, ge=1, le=10)
    wait_music_url: str | None = None
    announce_position: bool = True
    announce_wait_time: bool = True
    max_wait_sec: int = 300
    on_max_wait: Literal["voicemail", "callback", "hangup"] = "voicemail"
    overflow_queue_id: str | None = None
    operating_hours: OperatingHours | None = None


class GlobalFallback(BaseModel):
    on_no_input: dict[str, Any] = Field(default_factory=lambda: {"action": "repeat", "max_retries": 3})
    on_invalid_input: dict[str, Any] = Field(default_factory=lambda: {"action": "repeat", "max_retries": 2})
    on_max_retries_exceeded: dict[str, Any]
    on_system_error: dict[str, Any]


class IVRFlowSettings(BaseModel):
    max_call_duration_sec: int = 600
    dtmf_timeout_sec: int = 8
    speech_timeout_sec: int = 5
    tts_engine: TTSEngine = TTSEngine.POLLY
    asr_engine: str = "google_speech"
    no_input_max_retries: int = 3
    invalid_input_max_retries: int = 2


class IVRFlow(BaseModel):
    flow_id: str = Field(default_factory=lambda: f"f_{uuid.uuid4().hex[:8]}")
    version: str = "1.0.0"
    schema_version: str = "2.1"
    name: str
    tenant_id: str
    language_default: str = "en-US"
    supported_languages: list[str] = Field(default_factory=lambda: ["en-US"])
    entry_node: str
    settings: IVRFlowSettings = Field(default_factory=IVRFlowSettings)
    global_fallback: GlobalFallback
    nodes: list[IVRNode]
    queues: list[IVRQueue] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_flow_integrity(self) -> "IVRFlow":
        node_ids = {n.id for n in self.nodes}
        queue_ids = {q.id for q in self.queues}

        if len(node_ids) != len(self.nodes):
            raise ValueError("Duplicate node IDs detected in flow")

        if self.entry_node not in node_ids:
            raise ValueError(f"entry_node '{self.entry_node}' not found in nodes")

        for node in self.nodes:
            for t in node.transitions:
                if t.next_node and t.next_node not in node_ids:
                    raise ValueError(
                        f"Node '{node.id}' references unknown node '{t.next_node}'"
                    )
            if node.queue_id and node.queue_id not in queue_ids:
                raise ValueError(
                    f"Node '{node.id}' references unknown queue '{node.queue_id}'"
                )
        return self
