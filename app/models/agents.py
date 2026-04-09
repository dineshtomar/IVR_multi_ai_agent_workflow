from pydantic import BaseModel, Field


class BusinessIntent(BaseModel):
    name: str
    description: str
    keywords: list[str]
    priority: int = Field(ge=1, le=5)


class ExtractedRequirements(BaseModel):
    business_name: str
    industry: str
    intents: list[BusinessIntent]
    departments: list[str]
    languages: list[str]
    operating_hours: dict[str, str]
    escalation_rules: list[str]
    compliance_notes: list[str]
    max_menu_depth: int = 3
    special_requirements: list[str]
