# CLAUDE.md — OpenClaims Agent Skills

Project context for AI coding agents working on this repo.

---

## What this project is

A toolkit of reusable agent skills and Python utilities for working with [OpenClaims](https://github.com/farmanp/openclaims) provenance events. Built to enable coding agents to emit, verify, and track factual claims in journalism and research workflows.

**Related projects:**
- [OpenClaims spec](https://github.com/farmanp/openclaims) - The event schema we implement
- [Colorado River Tracker](https://github.com/farmanp/colorado-river-tracker) - First pilot project using these skills

---

## Core philosophy

**Composability over monoliths.** Each skill is a self-contained workflow that agents can invoke independently or chain together.

**Stateless operations.** Skills read input, emit OpenClaims events, write output. No database, no complex state.

**Test in isolation, integrate later.** The tracker doesn't import this repo yet. We're proving the patterns work first.

---

## Directory structure

```
skills/               # Agent-invokable skill definitions
  emit-claim.md       # Extract and emit claims
  verify-claim.md     # (planned) Verify against sources
  dispute-claim.md    # (planned) Handle contradictions
  track-claim.md      # (planned) Show claim lifecycle

python/               # Core utilities
  emit.py             # Create OpenClaims events
  read.py             # (planned) Parse claim events
  validate.py         # (planned) Validate event structure

examples/             # Real-world harnesses
  tracker-claims/     # Colorado River tracker integration
  news-article/       # (planned) Long-form journalism

docs/                 # Documentation and guides
```

---

## Skills format

Skills are markdown files in `skills/` that agents invoke via the `Skill` tool. Each skill:
- Starts with YAML frontmatter (`name`, `description`)
- Documents when to use it
- Provides step-by-step process
- Shows example invocations
- Links to Python utilities

**Example:**
```bash
/emit-claim "Lake Powell is at 3,528 feet" \
  --source https://www.usbr.gov/...
```

---

## Python utilities

Scripts in `python/` should be:
- CLI-friendly (argparse, help text, exit codes)
- Composable (can be chained in bash)
- Validating (check inputs before emitting events)
- Documented (docstrings, usage examples)

**Current:**
- `emit.py` - Create `claim.emitted` events

**Planned:**
- `verify.py` - Create `claim.verified` events
- `dispute.py` - Create `claim.disputed` events
- `read.py` - Query claim events from JSON
- `validate.py` - Check event structure against spec

---

## OpenClaims event types

We implement these event types from the OpenClaims spec:

| Event Type | Purpose | Status |
|------------|---------|--------|
| `claim.emitted` | Initial extraction of a claim | ✅ Implemented |
| `claim.verified` | Claim checked against sources | 📋 Planned |
| `claim.disputed` | Conflicting information found | 📋 Planned |
| `claim.retracted` | Claim withdrawn/corrected | 📋 Planned |

---

## Testing approach

**Test with real data from the tracker:**
1. Extract actual claims (reservoir levels, state commitments)
2. Emit events using `python/emit.py`
3. Verify event structure is valid OpenClaims
4. Validate claim IDs are unique and deterministic

**Examples directory = test cases.**
Each example should be runnable and produce valid output.

---

## Integration with Colorado River Tracker

The tracker has inline source comments:
```html
<!-- CLAIM: AZ 760K cut | TIER: 1 | SOURCE: KJZZ May 11, 2026 -->
```

We're NOT modifying the tracker yet. Instead:
1. Build the skills in isolation here
2. Test with tracker data in `examples/tracker-claims/`
3. Prove the workflow works end-to-end
4. Later: Tracker can optionally integrate

**Goal:** Make this repo useful independently, not tightly coupled to one project.

---

## Constraints

- **No external dependencies** beyond Python stdlib (except OpenClaims spec if we need schema validation)
- **No database** - everything is JSON files for now
- **No build step** - skills are markdown, scripts are runnable Python
- **No API keys** - all operations are local

---

## Style notes

**Python:**
- Type hints for public functions
- Argparse for CLI scripts
- Pathlib not os.path
- ISO 8601 timestamps (UTC)
- SHA256 hashing for IDs

**Skills:**
- Step-by-step workflows
- Concrete examples > abstract descriptions
- Show expected output structure
- Link to Python utils

---

## What NOT to do

- Don't emit events without source URIs
- Don't bundle multiple claims into one event
- Don't make skills do too much (single responsibility)
- Don't assume claims are always verifiable
- Don't fabricate source URLs

---

## Current status

🚧 **Initial setup complete.**

Next steps:
1. Test `emit.py` with tracker reservoir data
2. Generate example claim files
3. Build `/verify-claim` skill
4. Add validation utilities

---

## Contributing workflow

1. Create new skill in `skills/` directory
2. Implement supporting Python util in `python/`
3. Add example harness in `examples/`
4. Test with real data
5. Document in README

---

## References

- [OpenClaims spec](https://github.com/farmanp/openclaims)
- [Colorado River Tracker](https://github.com/farmanp/colorado-river-tracker)
- [Investigative Reporters and Editors (IRE) standards](https://www.ire.org/)
