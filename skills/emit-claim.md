---
name: emit-claim
description: Extract a factual claim from content and emit an OpenClaims event with proper provenance
---

# Emit Claim

Use this skill when you need to:
- Extract a factual assertion from text, data, or media
- Create an OpenClaims `claim.emitted` event
- Document the claim's source and context
- Assign a unique claim ID for tracking

## When to Use

- Processing journalism content that makes verifiable assertions
- Extracting structured data that represents factual claims
- Beginning a verification workflow for a new claim
- Converting existing fact-checks into OpenClaims format

## Process

### 1. Identify the Claim

Extract the specific factual assertion:
- **Good**: "Lake Powell elevation is 3,528 feet as of May 17, 2026"
- **Bad**: "The reservoir situation is concerning" (opinion, not factual claim)

### 2. Determine Claim Type

```
factual_claim - Verifiable assertion about the world
statistical_claim - Numerical assertion with measurable value
event_claim - Something that happened at a specific time
```

### 3. Gather Source Information

Required fields:
- **source_uri**: URL or identifier where claim originated
- **source_type**: primary_source | news_article | research_paper | dataset
- **extracted_text**: Exact quote or data point (if applicable)

### 4. Emit the Event

Use `python/emit.py` to create the event:

```bash
python python/emit.py \
  --claim-text "Lake Powell elevation is 3,528 feet" \
  --claim-type factual_claim \
  --source-uri "https://www.usbr.gov/uc/water/crsp/cs/gcd.html" \
  --source-type primary_source \
  --confidence initial \
  --output claims.json
```

### 5. Verify Output

Check that `claims.json` contains:
- Unique `claim_id`
- Proper `event_type: claim.emitted`
- ISO 8601 timestamp
- Source provenance with URI

## OpenClaims Event Structure

```json
{
  "event_type": "claim.emitted",
  "event_id": "evt_abc123",
  "timestamp": "2026-05-19T19:00:00.000000+00:00",
  "claim": {
    "claim_id": "clm_powell-elevation-2026-05-17",
    "claim_text": "Lake Powell elevation is 3,528 feet as of May 17, 2026",
    "claim_type": "factual_claim",
    "subjects": ["Lake Powell", "water level", "USBR"],
    "temporal": {
      "asserted_date": "2026-05-17",
      "valid_from": "2026-05-17",
      "valid_until": null
    }
  },
  "source": {
    "source_id": "src_usbr-gcd-2026-05-17",
    "uri": "https://www.usbr.gov/uc/water/crsp/cs/gcd.html",
    "source_type": "primary_source",
    "fetched_at": "2026-05-17T18:33:30+00:00"
  },
  "emitter": {
    "agent_type": "human",
    "agent_id": "investigative-journalist"
  }
}
```

## Examples

### Example 1: Data from Scraper

**Input:** Reservoir scraper returned `{"elevation_ft": 3527.99, "fetched_at": "2026-05-17T18:33:30Z"}`

**Emit:**
```bash
python python/emit.py \
  --claim-text "Lake Powell elevation measured at 3,527.99 feet" \
  --claim-type statistical_claim \
  --source-uri "https://www.usbr.gov/uc/water/crsp/cs/gcd.html" \
  --source-type primary_source \
  --extracted-value "3527.99" \
  --output examples/tracker-claims/reservoir-levels.json
```

### Example 2: Quote from News Article

**Input:** KJZZ article quotes Arizona negotiator Tom Buschatzke: "We have kind of a crisis situation"

**Emit:**
```bash
python python/emit.py \
  --claim-text "Arizona water negotiator stated there is a crisis situation in May 2026" \
  --claim-type event_claim \
  --source-uri "https://kjzz.org/..." \
  --source-type news_article \
  --extracted-text "We have kind of a crisis situation" \
  --confidence medium \
  --output examples/news-article/kjzz-quotes.json
```

### Example 3: Timeline Event

**Input:** Timeline says "States missed Nov 11, 2025 federal deadline"

**Emit:**
```bash
python python/emit.py \
  --claim-text "Seven Colorado River states failed to reach agreement by Nov 11, 2025 deadline" \
  --claim-type event_claim \
  --source-uri "https://www.reuters.com/..." \
  --source-type news_article \
  --asserted-date "2025-11-11" \
  --output examples/tracker-claims/timeline-events.json
```

## Success Criteria

✅ Claim is factually verifiable (not opinion)
✅ Source URI is accessible and specific
✅ Event structure validates against OpenClaims schema
✅ Claim ID is unique and descriptive
✅ Timestamp is in ISO 8601 UTC format

## Next Steps

After emitting a claim, typically:
1. Use `/verify-claim` skill to check against additional sources
2. Emit `claim.verified` event with verification details
3. If contradictions found, use `/dispute-claim` skill

## Notes

- Claims should be atomic (one assertion per event)
- Avoid bundling multiple facts into a single claim
- When in doubt, emit multiple specific claims rather than one vague claim
- Confidence levels: initial → low → medium → high
