# Share implementation libraries while deploying separate module roles

Status: accepted for the short delivery window.

Context: Two students have only a few days, while the assignment requires independent module containers and Kubernetes deployment.

Options: unrelated codebases for each module; one monolithic deployed application; a monorepo with shared libraries and role-specific container images.

Decision: Share schemas, repository helpers and service implementations. Each role exposes only its own service endpoints. A local all-in-one process supports development; distributed mode makes actual HTTP calls between role services. PostgreSQL holds durable state; Redis is a cache.

Cost: The shared database is an architectural compromise. Module ownership is logical rather than independent database ownership. Future schema changes require coordinated migrations.

Validation: API behavior is tested locally; distributed deployment and smoke tests must also pass because local mode alone does not establish service integration.

AI use: Drafted and initially implemented by Codex; student review pending.
