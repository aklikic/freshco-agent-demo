# Testing

## Testing pyramid

### Deterministic tests (correctness)
```
Level 1: sam toolset validate <name>              # schema check only
Level 2: sam task send --agent <name> "prompt"    # agent unit test
Level 3: sam task send --hil-auto-approve ...     # HITL approve path
         sam task send ... → sam task send --hil-deny <file>  # deny path
Level 4: sam task send "Run workflow..."          # workflow via orchestrator
Level 5: python3 simulator/truck_delay.py         # E2E via event entrypoint
```

### Eval tests (quality)
```
Level 1: sam eval run <experiment> --url http://localhost:8800   # agent/workflow eval
```

### What runs in CI
- Level 1: `sam toolset validate` — fast, no LLM
- Level 2-3: `sam task send` with assertions — uses LLM, deterministic checks
- Eval: `sam eval run` — uses LLM, fuzzy matching, non-deterministic
- Level 4-5: not in CI — needs running services

## Verification scripts
```bash
# Infrastructure verification (queues, subscriptions, configs)
source .env && bash scripts/verify-infra.sh

# Agent unit tests (send known inputs, check outputs)
bash scripts/verify-agents.sh
```

## Key principles
- **Deterministic tests** verify correctness: does approve → TransferRequested? Does deny → TransferDenied?
- **Eval tests** verify quality: are the right SKUs identified? Is severity correct?
- Both needed: deterministic for correctness, eval for quality
- Stub data must be complete for all test case inputs
- HITL can only be tested via CLI/chat (not eval or entrypoint)