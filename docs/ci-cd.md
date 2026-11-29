# CI/CD for Agent Mesh Solutions

> How to automate testing and deployment of Agent Mesh configs.

## Pipeline overview

```mermaid
flowchart LR
    PR[Pull Request] --> V[sam config plan<br/>validate]
    V --> UT[pytest<br/>tool unit tests]
    UT --> EV[sam eval run<br/>regression gate]
    EV --> M[Merge]
    M --> D[sam config apply<br/>--target prod]
    D --> IQ[infra/queues.sh<br/>broker infra]

    style EV fill:#f39c12,color:#fff
    style D fill:#27ae60,color:#fff
```

## Pipeline stages

### 1. Validate config (PR)

```bash
sam config plan -m mesh/manifest.yaml --target $SAM_TARGET
```

Dry run — catches YAML errors, missing references, invalid schemas. No LLM needed. Fast.

### 2. Unit test toolsets (PR)

```bash
python -m pytest tests/
```

Test tool logic (approval thresholds, data lookups) without Agent Mesh runtime. No LLM needed.

### 3. Eval regression gate (PR or merge)

```bash
sam eval run stockout-regression --url $SAM_TARGET --threshold 80 --timeout 120
```

Runs dataset against live agents via a running Agent Mesh instance. Requires LLM API key.
Exits non-zero below threshold — blocks the pipeline on regression.

**Cost consideration:** evals call a live LLM. Run on merge-to-main to limit cost, or use
a cheaper model for CI evals. Mock the LLM layer (WireMock, LiteLLM proxy) for cost-free
deterministic checks.

**HITL consideration:** HITL-gated tools block eval runs. Use a separate eval agent/workflow
without HITL, or `--hil-auto-approve` for `sam task send` tests. See
[DX feedback: HITL incompatible with evals](solace-dx-feedback.md#remaining-gap-hitl-incompatible-with-evals-and-scheduled-tasks) for details
and workarounds.

### 4. Deploy agents (merge)

```bash
sam config apply -m mesh/manifest.yaml --target $SAM_TARGET
```

Reconciles the target Agent Mesh instance to match the manifest. Creates, updates, and
deploys agents, workflows, entrypoints. Pass `--prune` to remove resources not in manifest.
Pass `--no-deploy` to update config without deploying.

### 5. Deploy broker infra (merge)

```bash
set -a && source .env && set +a && bash infra/queues.sh
```

Idempotent queue creation via SEMP API. Can also use Broker MCP tools.

## Environment promotion

Agent Mesh supports targeting different environments:

| Target | How | Auth |
|--------|-----|------|
| Local desktop | `--target desktop` (reserved) | None (localhost) |
| Remote instance | `--target https://sam.staging.example.com` | `SAM_PLATFORM_TOKEN` env var |

Same YAML config works everywhere. `${VAR}` placeholders resolve from the environment
at apply time — use different `.env` files or CI secrets per environment.

```bash
# Staging
SAM_PLATFORM_TOKEN=$STAGING_TOKEN sam config apply --target $STAGING_URL

# Production
SAM_PLATFORM_TOKEN=$PROD_TOKEN sam config apply --target $PROD_URL
```

## Rollback

Agent Mesh follows a Terraform-style model — there's no `sam config rollback`. Rollback
by applying a previous version of the config:

```bash
git revert <bad-commit>
sam config apply --target $SAM_TARGET
```

For production, the documented pattern is:
- **Blue-green / canary** at the load balancer level
- **Pin binary/image versions** so redeploy = same binary
- **Pre-upgrade backup** of session store + entrypoint database
- **Git as config history** — every deploy is a commit

## Verification

```bash
# Health check
curl -s https://sam.example.com/api/v1/platform/health

# Connectivity preflight
sam doctor -v

# Broker infra
bash scripts/verify-infra.sh
```

`sam doctor` checks: event broker, LLM endpoint, databases, object storage, TLS, OIDC.
On K8s, runs automatically as a Helm pre-install hook.

## Example GitHub Actions workflow

```yaml
name: Agent Mesh CI/CD

on:
  pull_request:
  push:
    branches: [main]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install solace-agent-mesh
      - run: sam config plan -m mesh/manifest.yaml

  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -r requirements-test.txt
      - run: python -m pytest tests/

  eval:
    if: github.ref == 'refs/heads/main'
    needs: [validate, test]
    runs-on: ubuntu-latest
    env:
      SAM_PLATFORM_TOKEN: ${{ secrets.SAM_PLATFORM_TOKEN }}
      GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
    steps:
      - uses: actions/checkout@v4
      - run: pip install solace-agent-mesh
      - run: sam eval run stockout-regression --url ${{ vars.SAM_STAGING_URL }} --threshold 80

  deploy:
    if: github.ref == 'refs/heads/main'
    needs: [eval]
    runs-on: ubuntu-latest
    env:
      SAM_PLATFORM_TOKEN: ${{ secrets.SAM_PLATFORM_TOKEN }}
    steps:
      - uses: actions/checkout@v4
      - run: pip install solace-agent-mesh
      - run: sam config apply -m mesh/manifest.yaml --target ${{ vars.SAM_PROD_URL }}
```

**Note:** This is a reference workflow. Verify `sam config plan` and `sam eval run` work
in headless CI containers before adopting. The eval step targets a staging instance —
agents must be deployed there first.
