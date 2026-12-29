# Contributing to ModelOps

## Branching Workflow

1. Sync `main`: `git checkout main && git pull origin main`
2. Create a dedicated feature branch matching the roadmap slug: `git checkout -b <type>/<name>`
3. Implement changes with tests and documentation updates where appropriate.
4. Run backend/frontend tests and linters before opening a PR.
5. Push the branch and open a pull request against `main` via `gh pr create`.
6. Squash-merge after verification passes.

## Security Guidelines

- Never commit `.env` files, API keys, or secrets.
- Validate all uploaded datasets and restrict file sizes.
- Never execute or deserialize untrusted external pickle/code files.
- Enforce organization-level tenant isolation on all backend endpoints.
