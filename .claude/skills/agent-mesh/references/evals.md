# Evaluations

## Three resources: dataset + evaluator + experiment

### Dataset
```yaml
kind: dataset
name: my-cases
spec:
  examples_file: my-cases.examples.csv    # CSV sidecar
```
CSV format: `sequence_number,prompt,expected_response`
For workflows: `prompt` contains JSON payload matching `input_schema`.

### Evaluator (LLM judge)
```yaml
kind: evaluator
name: my-judge
description: "Min 1 char"
spec:
  type: llm_judge
  model: gemini-pro
  promptTemplate: |
    ## Input: {{ Prompt }}
    ## Expected: {{ Expected Response }}
    ## Actual: {{ Response }}
    Grade: excellent / acceptable / poor / fail
  choiceScores:
    excellent: 1.0
    acceptable: 0.7
    poor: 0.3
    fail: 0.0
```

### Experiment
```yaml
kind: experiment
name: my-regression
spec:
  datasetId: my-cases               # dataset name
  targetWorkflow: my-workflow        # or targetAgent: my-agent
  evaluatorIds:
    - my-judge
  primaryEvaluatorId: my-judge
  runsPerExample: 1
  maxWorkers: 2
```

## Running
```bash
sam eval run my-regression --insecure --url http://localhost:8800
# Output: per-example pass/fail + overall pass rate
```

## Workflow eval (Early Access)
- `targetWorkflow` instead of `targetAgent`
- Evaluators can grade: output, route taken, per-node I/O
- Built-in evaluators: `Workflow Path`, `Output Facts`
- Trajectory logged: each node's type, status, input/output, tools called
- Model comparison: `models` field runs workflow on different LLMs

## HITL in eval
- HITL nodes fail immediately: "A node asked for human input"
- **Workaround:** separate eval agent (no toolset, returns hardcoded approved) + eval workflow
- Keep production workflow with HITL, eval workflow without

## Stub data completeness
- All SKUs/items in test cases MUST have matching stub data
- Missing stubs return 0 → agent sees "safe" when should see "at risk"
- Failure looks like prompt issue but is actually data incompleteness

## Gotchas
- `sam eval run` needs `--url http://localhost:8800` for desktop app
- Workflow examples: prompt column = JSON payload matching input_schema
- HITL config is sticky — leaks across agents sharing toolset (platform bug)
- Pass rate threshold is 100% by default — any failure = non-zero exit code