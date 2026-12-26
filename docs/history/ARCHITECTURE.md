# Architecture
24 modules / 8 engines as proposed in audit. This package implements the trust core:
ScopeGuard, Proof Engine (canonical JSON + SHA-256 + HMAC + hash chain), Triage Engine,
Competition Engine (server deadlines), Reward Engine (ledger). Isolation + Hackbot AI
engines are interfaces/simulation until RC5-RC6. Production target: Next.js + Fastify/NestJS
+ PostgreSQL + encrypted object storage + Ed25519 + RFC3161 + OpenTelemetry.
Integrations (AirZk, Contextodian, AgentGit, Browasm, GitDrive, KeraLLM, ShipOS) are
proposed adapters only, compatibility not yet verified. A zkVM proof cannot by itself
establish that a real-world vulnerability exists.
