# CLAUDE.md — T-Mobile L&D Multi-Agent Ecosystem

This file gives Claude Code persistent context for this repo. Read this first in every session
before writing or changing code. Always review **⚠️ Known problems & open decisions** before
starting a task, and keep this file updated as described in **Maintaining this file**.

---

## Maintaining this file (required on every task)

Update `CLAUDE.md` in the same commit as any change, for every task, before reporting the task
done. At minimum:

1. **Current repo layout**: add, move or remove entries for any files or directories changed.
2. **Current status**: tick completed items and add new ones, with test files and caveats.
3. **Known problems & open decisions**: add every new source-document problem (P#), decision
   needed (D#) or environment issue. Mark resolved items with the date and resolution; never
   delete them.
4. **Next steps**: strike through finished steps and adjust the plan if it changed.
5. **Confirmed dependencies**: update if a dependency was added (only after the user approved it).

If a task changes nothing in this file's sections, say so explicitly in the task summary.

---

## Current repo layout (as of this writing)

```
tmobile-id-multiagent/
├── app/
│   └── main.py                      # Skills Data Service scaffold, verbatim from v6 §8
├── agents/
│   ├── intake/                      # prompt.md (verbatim v6 pp. 3–10) + contract.json
│   ├── discovery/                   # prompt.md (verbatim v6 pp. 3, 10–17, 26–27) + contract.json
│   │   └── tools/
│   │       └── get_skill_evidence.json  # v6 §13 tool contract → maps args onto the §5.4 request
│   └── learner_data/                # prompt.md (verbatim v6 pp. 3, 29–34) + contract.json
├── schemas/
│   ├── canonical/                   # JSON Schemas for the 7 canonical objects (verbatim from v6)
│   └── services/
│       └── skill_evidence_request.schema.json  # SkillEvidenceRequest, verbatim v6 §5.4 (p. 20)
├── tests/
│   ├── test_canonical_schemas.py    # Checks the 7 schemas are valid Draft 2020-12 (stdlib unittest)
│   └── test_agent_contracts.py      # Agent contracts ($refs resolve, gates not self-satisfiable,
│                                     # Learner Data read-only) + get_skill_evidence ↔ §5.4 mapping
├── docs/
│   └── source/                      # The two source PDFs (v6 + v3), plus doc.txt placeholder
├── requirements.txt                 # fastapi, uvicorn[standard], pydantic, jsonschema,
│                                     # openapi-spec-validator — installed and confirmed working
├── dependencies.md                  # Explains each dependency and how they interact at runtime
├── project-structure.md             # Skills Data Service target layout (v6 §9), inline comments
├── project-structure-detailed.md    # Same structure, with an explanation of each file + request flow
├── project-structure-v2.md          # Copy of project-structure.md + full multi-agent repo tree
│                                     # (schemas/, agents/, orchestrator/, tests/ with ✅/🆕/⬜ status)
├── project-structure-detailed-v2.md # Copy of project-structure-detailed.md + the same full tree
└── CLAUDE.md                        # this file
```

This repo currently holds the Skills Data Service build, the canonical schemas, the Skill Evidence
Request schema, and the Intake, Discovery and Learner Data agent definitions. It is not yet the full multi-agent mesh; the remaining agents,
`orchestrator/`, and the other services come later — see
`project-structure-v2.md` for the planned full-repo tree and what exists vs. what's planned.

---

## Source of truth

Two PDFs in `docs/source/` define this project's requirements. Read the relevant section of the
PDF itself before implementing anything from it — do not paraphrase from memory of this file for
exact schemas or code scaffolds.

1. **`T-Mobile_ID_Multi_Agent_Architecture_v6_Skills_Data_Service_API.pdf`**
   The primary architecture doc. Contains:
   - Full case-lifecycle agent mesh (Intake → Discovery → Brief-Writer → Stakeholder Review →
     Learning Architecture → Content Builder → QA/Accessibility → Scheduler/Batch →
     Notification/Nudge → Analytics & Impact → Content Iteration), governed by an Orchestrator Agent.
   - The 7 canonical data objects (Intake Object, Diagnosis Object, Skill Gap Evidence Record,
     Learner Context Object, Learning Solution Brief, QA Review Object, Impact Evidence Object).
   - **Section 8, "FastAPI Reference Implementation"** — the actual scaffold to start `app/main.py`
     from: `app = FastAPI(...)`, the `Population` / `DiagnosticContext` / `Options` /
     `SkillEvidenceRequest` Pydantic models, and the `POST /v1/skills/evidence` route.
   - **Section 9, "Suggested Codebase Structure"** — a more elaborate file tree than this repo
     currently uses; treat it as a reference, not a requirement to match exactly.
   - Security/privacy/auth requirements (Entra ID app-only tokens, least-privilege TechWolf scopes,
     aggregate-only evidence, audit logging).

2. **`T-Mobile_ID_Multi_Agent_Architecture_v3_JSON_Developer.pdf`**
   The developer/JSON-contract companion doc — Fill-In JSON references, Production Output Templates,
   and full JSON Schemas (Draft 2020-12) for every agent's input/output.

**Which doc wins for schemas:** v6. It contains every v3 agent schema unchanged, and replaces v3's
"Skills Agent" contract with the Skills Data Service's Skill Gap Evidence Record (v6 §6.3) — v6
notes two defects in the old v3 contract. Copy schemas from the PDF text, never retype them; see
`schemas/canonical/README.md` for the object → file → page mapping.

---

## Current status

- [x] Python environment created, dependencies installed and confirmed (`pip list` verified):
      `fastapi`, `uvicorn[standard]`, `pydantic`, `jsonschema`, `openapi-spec-validator`
- [x] Both source PDFs committed to `docs/source/`
- [x] `app/main.py` written as a verbatim copy of the v6 §8 scaffold; boots, serves `/docs` (200),
      and `POST /v1/skills/evidence` returns 501 "TechWolf tenant adapter not configured".
      Note: per §8, `authorize_request()` returns `True` (pass-through stub — NOT real auth);
      only `techwolf_query()` and `normalize_and_validate()` raise `NotImplementedError`
- [x] `schemas/canonical/`: the 7 canonical object schemas, extracted from the v6 PDF and
      cross-checked against the v6 .docx (identical). Tested by `tests/test_canonical_schemas.py`
- [x] `agents/intake/` and `agents/discovery/`: `prompt.md` (verbatim from v6, checked against the
      PDF text) + `contract.json` (inputs/outputs `$ref` canonical schemas, allowed tools, human
      gates, must-never rules, orchestrator checks). Tested by `tests/test_agent_contracts.py`.
      Source discrepancies are listed under "Implementation notes" at the end of each prompt.md
      and tracked as P1–P6 / D1–D4 in **⚠️ Known problems & open decisions**
- [x] `agents/learner_data/`: `prompt.md` (verbatim, checked against the PDF text) + read-only
      `contract.json` (Workday/OnPoint read tools, per-case caching, conflict handling). The
      output schema is blocked by **P7**; see P7–P8 and D7
- [x] `schemas/services/skill_evidence_request.schema.json`: extracted programmatically from the v6
      §5.4 text (not retyped); the §5.3 template validates against it
- [x] `agents/discovery/tools/get_skill_evidence.json`: the v6 §13 tool contract. It maps each
      argument to a §5.4 request field and fixes `requesting_component` and `options` in the
      orchestrator, so Discovery can't widen scope. It also covers status handling for
      §12 + 501. Tested in `tests/test_agent_contracts.py` (16 tests total, all passing)
- [ ] Agent-specific (non-canonical) output schemas → `schemas/agents/`
- [ ] No orchestrator, no runnable agents (no LLM runtime chosen), no Docker yet

---

## Confirmed dependencies (don't add more without checking the docs first)

```
fastapi
uvicorn[standard]
pydantic
jsonschema
openapi-spec-validator
```

Everything else (Entra ID auth library, HTTP client, test framework, linters) is intentionally
deferred — ask before adding new dependencies. The docs don't specify exact libraries for those yet,
and this project is being built incrementally, one confirmed layer at a time.

---

## ⚠️ Known problems & open decisions — DO NOT FORGET

Review this section at the start of every task. When a task touches any item below, resolve it or
carry it forward. Never drop an item silently; strike it through with the date and resolution
instead, e.g. `~~P2 …~~ — resolved 2026-12-01: <how>`.

### A. Problems in the source PDFs (verbatim text kept; resolution recorded here)

| ID | Problem | Where | Current handling | Revisit when |
|---|---|---|---|---|
| P1 | Misplaced "ADDITIONAL EXECUTION / GOVERNANCE RULES" 7–12 block ("Operate as a design agent only…") sits in the Intake section. It belongs to the Learning Architecture Agent; v3's Intake section doesn't have it. | v6 p. 6 | Left out of `agents/intake/prompt.md` (Implementation note 1) | Building `agents/learning_architecture/`: copy the block there |
| P2 | Intake's Critical Instruction 5 and Markdown template use "Logistics-Scheduling", "Duplicate" and "Merge-Close". None of these is in the schema's `request_type` / `routing_decision` enums. | v6 pp. 6–9 | Schema enums win; a suspected duplicate → `duplicate_case_flag=true` + `routing_decision="Human Review"` (Implementation note 3) | Building the orchestrator's Intake routing |
| P3 | Discovery has two classification taxonomies: 5 classes (Critical Instruction 4, template, Root-Cause Classifier) and 13 (CLASSIFICATION line). The schema lists the 13 only in a `description`, with no `enum`. | v6 pp. 11–14 | The 13 are carried in `allowed_root_cause_types`; orchestrator check `root_cause_type_allowed` enforces them (Implementation note 1) | Building the orchestrator's output validation |
| P4 | Discovery has two question chains: A–J (system prompt) and Q1–Q5 (template). The scorecard's "all five core questions" refers to Q1–Q5. | v6 pp. 11–12, 17 | Both kept (Implementation note 2) | Writing Discovery evals |
| P5 | The Diagnosis Object schema `title` is a leaked heading: `"## 5. Learner/Org Context (from Learner Data Agent) JSON Schema"`. | v6 p. 14 | Kept verbatim; annotation only. Fix only if the user decides to | User decision |
| P6 | Intake, Discovery and Learner Data output formats are given as Markdown records, but the machine contract is JSON. | v6 pp. 6, 12, 30 | JSON is the runtime output; Markdown is a human-readable view. Discovery "Section 8 non-empty" = `open_questions` has real entries | Building the orchestrator |
| **P7** | **Blocking.** The Learner Context Object schema's `completion_patterns` has a single property literally named `"[program/cohort]"` that is `required`, with `additionalProperties: false`. A template placeholder leaked into the schema, so any real object keyed by program/cohort fails validation. This is the same kind of defect v6 reports (and fixes) for the old v3 `proficiency_distribution`, but v6 doesn't mention this one. v3 has it too. | v6 p. 32 | Kept verbatim in `schemas/canonical/learner_context_object.schema.json`; flagged in `agents/learner_data/prompt.md` note 1 and `contract.json` → `orchestrator_checks.schema_valid`. Likely fix: `"additionalProperties": {"type": "string"}` with no `required`, needs the user's approval | **Before the orchestrator validates Learner Data output** |
| P8 | The Learner Context Object schema doesn't match the canonical field list (p. 3): no `required_attributes`, no `recent_org_changes` (Critical Instruction 3 / Markdown "Recent Org Changes"), and no field-level source/freshness (Rule 3). `source_freshness` dates are free strings. | v6 pp. 3, 29–32 | Kept verbatim. Org changes / provenance can only go in `work_context` or `limitations` (prompt.md notes 2–3) | With the P7 fix (one schema decision) |
| P9 | `app/main.py` §8 Pydantic models are looser than the §5.4 schema: no `requesting_component` enum, no `minLength`, empty-string defaults, and `aggregate_only=false` gives a 403 instead of a 400 schema rejection. | v6 §5.4 vs §8 | `app/main.py` kept verbatim; `schemas/services/skill_evidence_request.schema.json` is the stricter contract | Implementing the Skills Data Service request validation |

### B. Decisions needed from the user (values the docs don't define)

| ID | Decision | Where it's declared | Placeholder until decided |
|---|---|---|---|
| D1 | Intake urgency/impact rubric weights and thresholds | `agents/intake/contract.json` → `configuration_required` | None; must be supplied before Intake runs |
| D2 | Duplicate-confidence threshold and "recently closed" window | `agents/intake/contract.json` → `configuration_required` | None |
| D3 | Routing for Compliance, Reporting/Analytics and Other request types | `agents/intake/contract.json` → `routing.unmapped_types` | Human Review |
| D4 | Discovery's minimum evidence threshold and high-risk diagnosis criteria | `agents/discovery/contract.json` → `configuration_required` | None |
| D5 | LLM runtime / agent framework | — | Agents can't run until it's chosen |
| D6 | Test framework, plus FastAPI `TestClient`'s dependency (`httpx`) for API tests | — | stdlib `unittest` only; ask before adding |
| D7 | Learner Data: which fields each caller may receive, the staleness window, and the minimum population size for patterns | `agents/learner_data/contract.json` → `caller_field_scopes`, `caching.staleness_window`, `configuration_required` | `null`; must be agreed before the agent runs |
| D8 | Skills Data Service options: `minimum_population_coverage`, `freshness_days`, `max_results` | `agents/discovery/tools/get_skill_evidence.json` → `fixed_by_orchestrator` | v6 §5.3 template values 0.65 / 30 / 10 (examples, not confirmed) |
| D9 | How to fix P7/P8 (canonical schema change vs. keeping it verbatim) | `schemas/canonical/learner_context_object.schema.json` | Verbatim; Learner Data output can't validate with real data |

### C. Environment and implementation issues

- The `.venv` was renamed from `venv` after creation, so its scripts' shebangs point to the old
  path and bare `uvicorn` fails. Run via the interpreter instead, or recreate the venv:
  `.venv/bin/python -m uvicorn app.main:app --reload`. (`.venv` is gitignored, so a fresh clone
  has none; `python3 -m unittest discover tests -v` works with system Python.)
- `authorize_request()` must be replaced with real Entra ID app-only token / scope / case
  authorization before the service handles anything real.

---

## Next steps (agreed plan)

Build agents as files, enforce rules in code, one working chain first:

```
agents/<agent>/prompt.md      # the agent's instructions, copied from the v6 doc
agents/<agent>/contract.json  # inputs/outputs ($ref to schemas/), allowed tools,
                              # gates it must stop at, must-never rules
orchestrator/                 # code: validates every output against schemas/, enforces HITL gates
```

1. ~~`schemas/canonical/` — the 7 objects~~ (done)
2. ~~`agents/intake/` and `agents/discovery/` — `prompt.md` + `contract.json`~~ (done)
3. ~~`agents/learner_data/` + the Skills Data Service tool contract for Discovery (v6 §13)~~ (done;
   P7 blocks Learner Data schema validation until D9 is decided)
4. Minimal orchestrator: Intake → Discovery, schema validation, stop at Diagnosis acceptance gate
5. Remaining agents in lifecycle order

Open decision: the docs don't name the LLM runtime/agent framework — needed before agents run.
Run tests with: `.venv/bin/python -m unittest discover tests -v` (or `python3 -m unittest discover tests -v`)

---

## Non-negotiable rules from the architecture (enforce these in code, not just docs)

- Never fabricate missing facts, data, approvals, or system states — return `insufficient_evidence`
  instead.
- Structured objects (the 7 canonical objects) are the system of record between agents — not
  conversation memory or free text.
- Human-in-the-loop gates are required before: Diagnosis acceptance, Blueprint Approval,
  Release/Go-Live Approval, Scored-bank entry, Content Iteration publish. No agent may satisfy its
  own approval gate.
- Least-privilege access to Workday, OnPoint, TechWolf, Magenta U — every service call is scoped to
  the specific case and purpose, never blanket access.
- Skills Data Service returns population-level/aggregate evidence only by default — never
  individual-level data unless separately authorized.
- Production-write services (Scheduler/Batch, Notification/Delivery) must never report fabricated
  success — see `ProductionWriteUnavailableError` and `allow_simulated` labeling requirements in the
  v6 doc. (Not relevant to this repo yet — those services come later.)
