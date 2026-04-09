import uuid
from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Integer,
    Numeric, String, Text, func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from app.db.base import Base


class Tenant(Base):
    __tablename__ = "tenants"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False)
    api_key = Column(String(64), unique=True, nullable=False)
    plan = Column(String(50), default="starter")
    settings = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    projects = relationship("Project", back_populates="tenant")


class Project(Base):
    __tablename__ = "projects"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(String(50), default="active")
    metadata_ = Column("metadata", JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    tenant = relationship("Tenant", back_populates="projects")
    flows = relationship("Flow", back_populates="project")
    source_documents = relationship("SourceDocument", back_populates="project")


class SourceDocument(Base):
    __tablename__ = "source_documents"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    s3_key = Column(String(1000), nullable=False)
    extracted_text = Column(Text)
    parse_status = Column(String(50), default="pending")
    parse_metadata = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    project = relationship("Project", back_populates="source_documents")


class Flow(Base):
    __tablename__ = "flows"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    source_document_id = Column(UUID(as_uuid=True), ForeignKey("source_documents.id"), nullable=True)
    name = Column(String(255), nullable=False)
    version = Column(Integer, default=1)
    status = Column(String(50), default="draft")
    flow_config = Column(JSONB, nullable=False, default=dict)
    generation_meta = Column(JSONB, default=dict)
    quality_score = Column(Numeric(5, 2))
    deployed_at = Column(DateTime(timezone=True))
    deployed_to = Column(String(100))
    external_flow_id = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    project = relationship("Project", back_populates="flows")
    simulations = relationship("Simulation", back_populates="flow")
    call_logs = relationship("CallLog", back_populates="flow")
    agent_runs = relationship("AgentRun", back_populates="flow")


class Simulation(Base):
    __tablename__ = "simulations"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flow_id = Column(UUID(as_uuid=True), ForeignKey("flows.id"), nullable=False, index=True)
    status = Column(String(50), default="pending")
    quality_score = Column(Numeric(5, 2))
    total_scenarios = Column(Integer, default=0)
    passed = Column(Integer, default=0)
    failed = Column(Integer, default=0)
    broken_paths = Column(JSONB, default=list)
    dead_ends = Column(JSONB, default=list)
    recommendations = Column(JSONB, default=list)
    raw_report = Column(JSONB, default=dict)
    duration_ms = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    flow = relationship("Flow", back_populates="simulations")


class CallLog(Base):
    __tablename__ = "call_logs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flow_id = Column(UUID(as_uuid=True), ForeignKey("flows.id"), nullable=False, index=True)
    external_call_id = Column(String(255), nullable=False)
    caller_number = Column(String(30))
    duration_sec = Column(Integer)
    path_traversed = Column(JSONB, default=list)
    final_outcome = Column(String(100))
    dtmf_inputs = Column(JSONB, default=list)
    language_used = Column(String(10))
    no_input_events = Column(Integer, default=0)
    invalid_input_events = Column(Integer, default=0)
    started_at = Column(DateTime(timezone=True))
    ended_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    flow = relationship("Flow", back_populates="call_logs")


class AgentRun(Base):
    __tablename__ = "agent_runs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flow_id = Column(UUID(as_uuid=True), ForeignKey("flows.id"), nullable=True, index=True)
    agent_name = Column(String(100), nullable=False)
    model_used = Column(String(100))
    input_tokens = Column(Integer)
    output_tokens = Column(Integer)
    cost_usd = Column(Numeric(10, 6))
    latency_ms = Column(Integer)
    success = Column(Boolean, default=True)
    error = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    flow = relationship("Flow", back_populates="agent_runs")
