# IVR AaaS Platform — Documentation Plan

> This document maps every piece of documentation to be produced for the platform,
> who it targets, and when it gets written relative to implementation milestones.

---

## Documentation Philosophy

- Docs live **inside the repo** (`docs/`) — never in a separate wiki
- Written **alongside code**, not after
- Each section is owned by the milestone that produces it
- Audience-specific: developer docs ≠ operator docs ≠ API consumer docs

---

## 1. Repository Root

| File | Audience | When | Content |
|------|----------|------|---------|
| `README.md` | All | Milestone 1 | Project overview, quick-start, links to deeper docs |
| `CONTRIBUTING.md` | Contributors | Milestone 1 | Dev setup, branching, commit conventions |
| `CHANGELOG.md` | All | Ongoing | Auto-generated from conventional commits |
| `.env.example` | Developers | Milestone 1 | All environment variables with descriptions |
| `LICENSE` | All | Milestone 1 | MIT or commercial license |

---

## 2. Architecture Documentation (`docs/architecture/`)

| File | Audience | When | Content |
|------|----------|------|---------|
| `overview.md` | Developers | Milestone 1 | System diagram, service map, data flow |
| `agent-pipeline.md` | Developers | Milestone 2 | Agent sequence, state object, iteration loop |
| `ivr-json-schema.md` | Integrators | Milestone 2 | Full schema reference with annotated examples |
| `simulation-engine.md` | Developers | Milestone 3 | Scoring formula, scenario generation logic |
| `deployment-architecture.md` | DevOps | Milestone 5 | Docker, Celery queues, scaling strategy |
| `cost-model.md` | PMs / CTOs | Milestone 5 | Per-flow LLM cost breakdown, optimization levers |

---

## 3. API Reference (`docs/api/`)

| File | Audience | When | Content |
|------|----------|------|---------|
| `endpoints.md` | API Consumers | Milestone 2 | All endpoints, request/response schemas, error codes |
| `authentication.md` | API Consumers | Milestone 1 | JWT + API key setup, scopes |
| `webhooks.md` | Integrators | Milestone 4 | Twilio/Exotel webhook payloads, retry logic |
| `error-codes.md` | API Consumers | Milestone 2 | Full list of platform error codes and remediation |
| `rate-limits.md` | API Consumers | Milestone 2 | Rate limits per plan tier, backoff guidance |

> FastAPI auto-generates OpenAPI JSON at `/docs`. The files above are human-readable
> guides that complement the auto-generated spec.

---

## 4. Agent Documentation (`docs/agents/`)

| File | Audience | When | Content |
|------|----------|------|---------|
| `README.md` | Developers | Milestone 2 | Agent pipeline overview, PipelineState contract |
| `sow-parser.md` | Developers | Milestone 2 | Input format, ExtractedRequirements schema, prompt template |
| `flow-architect.md` | Developers | Milestone 2 | Node generation rules, iteration loop, feedback format |
| `prompt-generator.md` | Developers | Milestone 2 | Multi-language generation, TTS engine selection |
| `routing-logic.md` | Developers | Milestone 2 | Condition matrix, escalation rule format |
| `qa-simulator.md` | Developers | Milestone 3 | Simulation scenarios, scoring formula |
| `deployment-agent.md` | Developers | Milestone 4 | Provider adapter interface, config output format |
| `adding-a-new-agent.md` | Developers | Milestone 2 | Step-by-step guide for extending the pipeline |

---

## 5. IVR Schema Reference (`docs/schema/`)

| File | Audience | When | Content |
|------|----------|------|---------|
| `ivr-flow.md` | Developers / Integrators | Milestone 2 | Full IVRFlow object reference |
| `node-types.md` | Developers / Integrators | Milestone 2 | play, menu, collect, transfer, voicemail, hangup |
| `transition-conditions.md` | Developers | Milestone 2 | Condition syntax, allowed keywords, expressions |
| `prompt-object.md` | Developers | Milestone 2 | LanguagePrompt fields, TTS engine options |
| `queue-object.md` | Developers | Milestone 2 | Queue config, operating hours format |
| `example-flows/` | All | Milestone 3 | Sample flows: banking, healthcare, e-commerce, telecom |

---

## 6. Integration Guides (`docs/integrations/`)

| File | Audience | When | Content |
|------|----------|------|---------|
| `twilio.md` | Integrators | Milestone 4 | Webhook setup, TwiML mapping, session management |
| `exotel.md` | Integrators | Milestone 4 | Adapter config, webhook format differences |
| `aws-polly.md` | DevOps | Milestone 2 | TTS engine setup, voice list, SSML guide |
| `s3-storage.md` | DevOps | Milestone 1 | Bucket setup, IAM permissions, pre-signed URLs |

---

## 7. Operations / Deployment (`docs/ops/`)

| File | Audience | When | Content |
|------|----------|------|---------|
| `local-setup.md` | Developers | Milestone 1 | Docker compose up, seed data, first flow |
| `environment-variables.md` | DevOps | Milestone 1 | Full env var reference, required vs optional |
| `database-migrations.md` | DevOps | Milestone 1 | Alembic workflow, rollback procedure |
| `celery-queues.md` | DevOps | Milestone 2 | Queue names, worker config, scaling triggers |
| `monitoring.md` | DevOps | Milestone 5 | Prometheus metrics, Flower dashboard, alert rules |
| `runbooks/` | On-call | Milestone 5 | Runbooks: flow stuck, worker down, DB overload |

---

## 8. Developer Guides (`docs/guides/`)

| File | Audience | When | Content |
|------|----------|------|---------|
| `generate-first-flow.md` | Developers | Milestone 2 | End-to-end: upload SOW → simulate → inspect JSON |
| `simulate-a-flow.md` | Developers | Milestone 3 | Writing custom scenarios, reading the report |
| `deploy-to-twilio.md` | Developers | Milestone 4 | Credentials setup, phone number binding, go-live |
| `adding-a-language.md` | Developers | Milestone 2 | Prompt generator extension, TTS voice mapping |
| `testing-strategy.md` | Developers | Milestone 1 | Unit vs integration vs e2e, fixtures, mocking LLMs |

---

## 9. Superpowers / Internal Plans (`docs/superpowers/`)

| File | Purpose |
|------|---------|
| `specs/2026-04-07-ivr-platform-design.md` | Original design spec (already written) |
| `plans/2026-04-07-ivr-platform-build.md` | Implementation plan (written alongside this doc) |

---

## Documentation Milestones

```
Milestone 1 — Foundation (Week 1)
  README, CONTRIBUTING, .env.example, local-setup, auth docs,
  environment-variables, database-migrations, testing-strategy

Milestone 2 — Agent Pipeline (Week 2-3)
  All agent docs, IVR schema reference, API endpoints,
  error-codes, rate-limits, AWS Polly, S3 integration

Milestone 3 — Simulation Engine (Week 3)
  simulation-engine.md, example-flows/, simulate-a-flow guide,
  qa-simulator agent doc

Milestone 4 — Telephony Integration (Week 4)
  Twilio + Exotel integration guides, webhooks.md,
  deploy-to-twilio guide, deployment-agent doc

Milestone 5 — Production Hardening (Week 5)
  deployment-architecture, cost-model, monitoring,
  runbooks, celery-queues
```

---

## Documentation Quality Standards

- Every code example must be tested and runnable
- Schema examples must validate against the Pydantic models
- No "TBD" or placeholder sections shipped in milestones
- Reviewed in the same PR as the feature code
- OpenAPI spec generated from running server (not hand-written)
