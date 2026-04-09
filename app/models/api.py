from pydantic import BaseModel, Field
from typing import Literal
from uuid import UUID


class FlowGenerationConfig(BaseModel):
    languages: list[str] = ["en-US"]
    telephony_provider: Literal["twilio", "exotel", "generic"] = "twilio"
    max_menu_depth: int = Field(default=3, ge=1, le=5)
    enable_speech_input: bool = False
    webhook_base_url: str = "https://api.example.com"


class GenerateFlowRequest(BaseModel):
    project_id: UUID
    source: Literal["document", "prompt"]
    document_id: UUID | None = None
    prompt: str | None = None
    config: FlowGenerationConfig = Field(default_factory=FlowGenerationConfig)


class GenerateFlowResponse(BaseModel):
    flow_id: str
    task_id: str
    status: str
    estimated_completion_sec: int
    poll_url: str


class SimulationScenario(BaseModel):
    name: str
    inputs: list[str]
    expected_outcome: str = "transfer"


class SimulateRequest(BaseModel):
    scenarios: list[SimulationScenario] | None = None
    auto_generate_scenarios: bool = True
    num_auto_scenarios: int = Field(default=20, ge=1, le=100)


class DeployRequest(BaseModel):
    provider: Literal["twilio", "exotel"]
    credentials_id: str
    phone_number: str
    environment: Literal["staging", "production"] = "staging"


class FlowResponse(BaseModel):
    flow_id: str
    status: str
    quality_score: float | None
    version: int = 0
    generation_meta: dict
    config: dict

    model_config = {"from_attributes": True}
