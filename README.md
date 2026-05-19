# OpenClaims Agent Skills

Reusable agent skills and utilities for working with [OpenClaims](https://github.com/farmanp/openclaims) provenance events in journalism and research workflows.

## What is this?

A toolkit for coding agents (Claude Code, Cursor, Windsurf, etc.) to emit, verify, and track claims using the OpenClaims specification. Built to be composable, testable, and reusable across projects.

## Skills

Agent-invokable workflows for claim lifecycle management:

| Skill | Purpose | Status |
|-------|---------|--------|
| `/emit-claim` | Extract claim from content and emit OpenClaims event | 🚧 In progress |
| `/verify-claim` | Find sources and emit verification event | 📋 Planned |
| `/dispute-claim` | Handle contradictions and corrections | 📋 Planned |
| `/track-claim` | Show full lifecycle of a claim | 📋 Planned |

## Python Utilities

Core functions for OpenClaims event handling:

- `python/emit.py` - Create and write OpenClaims events
- `python/read.py` - Parse and query claim events
- `python/validate.py` - Verify event structure against spec

## Examples

Real-world harnesses demonstrating integration patterns:

### Colorado River Tracker
`examples/tracker-claims/` - Extract claims from investigative journalism dashboard

- Reservoir elevation data (live scraping)
- State water cut commitments
- Timeline events with sources

### News Article Processing
`examples/news-article/` - Extract verifiable claims from long-form journalism

## Quick Start

```bash
cd /Users/farman/Documents/openclaims-agent-skills

# Emit a simple claim
python python/emit.py \
  --claim "Lake Powell is at 3,528 feet elevation" \
  --source "https://www.usbr.gov/uc/water/crsp/cs/gcd.html" \
  --output claims.json

# Verify the claim structure
python python/validate.py claims.json
```

## Architecture

**Design principle:** Skills are composable, stateless operations that agents can chain together.

```
User message → Agent invokes skill → Skill uses Python utils → Emits OpenClaims events
```

**Event flow:**
```
claim.emitted (initial extraction)
  ↓
claim.verified (source confirmation)
  ↓
claim.disputed (contradiction found) OR claim.retracted (error correction)
```

## Integration with OpenClaims Spec

This toolkit implements OpenClaims v0.x event types:
- `claim.emitted` - New claim extracted from content
- `claim.verified` - Claim checked against sources
- `claim.disputed` - Conflicting information found
- `claim.retracted` - Claim withdrawn/corrected

See [OpenClaims spec](https://github.com/farmanp/openclaims) for full event schema.

## Use Cases

1. **Investigative journalism** - Track claims through outreach and verification
2. **Research projects** - Document provenance of assertions
3. **Fact-checking** - Systematic claim review workflows
4. **Multi-source aggregation** - Reconcile conflicting claims

## Status

🚧 **Early development** - Testing with Colorado River accountability tracker as pilot.

## License

MIT
