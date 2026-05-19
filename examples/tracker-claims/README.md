# Colorado River Tracker Claims

Example harness demonstrating OpenClaims integration with the [Colorado River Accountability Tracker](https://github.com/farmanp/colorado-river-tracker).

## Purpose

Extract and track claims from:
1. **Reservoir data** (scraped from USBR)
2. **State commitments** (Lower Basin cut pledges)
3. **Timeline events** (missed deadlines, proposals)

## Claims to Track

### High Priority (Tier 1 verified)

| Claim ID | Claim Text | Source | Status |
|----------|-----------|--------|--------|
| `clm_powell-elevation` | Lake Powell at 3,527.99 ft (47.9% full) | USBR Glen Canyon Dam | ✅ Verified |
| `clm_mead-elevation` | Lake Mead at 1,056.32 ft (48.3% full) | USBR Lake Mead hourly | ✅ Verified |
| `clm_az-cut-760k` | Arizona pledged 760K ac-ft cuts | KJZZ May 11, 2026 | ✅ Verified |
| `clm_ca-cut-440k` | California pledged 440K ac-ft cuts | KJZZ May 11, 2026 | ✅ Verified |
| `clm_nv-cut-50k` | Nevada pledged 50K ac-ft cuts | KJZZ May 11, 2026 | ✅ Verified |

### Medium Priority (Timeline events)

| Claim ID | Claim Text | Source | Status |
|----------|-----------|--------|--------|
| `clm_deadline-nov-2025` | States missed Nov 11, 2025 deadline | Reuters Nov 12, 2025 | ✅ Verified |
| `clm_lower-basin-proposal` | Lower Basin submitted 3.2M ac-ft proposal May 1, 2026 | KJZZ May 11, 2026 | ✅ Verified |

## Usage

### 1. Emit Reservoir Claims

```bash
cd /Users/farman/Documents/openclaims-agent-skills

# Lake Powell
python python/emit.py \
  --claim-text "Lake Powell elevation measured at 3,527.99 feet on May 17, 2026" \
  --claim-type statistical_claim \
  --source-uri "https://www.usbr.gov/uc/water/crsp/cs/gcd.html" \
  --source-type primary_source \
  --extracted-value "3527.99" \
  --asserted-date "2026-05-17" \
  --subjects "Lake Powell" "reservoir levels" "USBR" \
  --confidence high \
  --output examples/tracker-claims/reservoir-levels.json

# Lake Mead
python python/emit.py \
  --claim-text "Lake Mead elevation measured at 1,056.32 feet on May 17, 2026" \
  --claim-type statistical_claim \
  --source-uri "https://www.usbr.gov/lc/region/g4000/hourly/mead-elv.html" \
  --source-type primary_source \
  --extracted-value "1056.32" \
  --asserted-date "2026-05-17" \
  --subjects "Lake Mead" "reservoir levels" "USBR" \
  --confidence high \
  --output examples/tracker-claims/reservoir-levels.json
```

### 2. Emit State Commitment Claims

```bash
# Arizona
python python/emit.py \
  --claim-text "Arizona pledged to cut 760,000 acre-feet of water use over 2026-2028" \
  --claim-type factual_claim \
  --source-uri "https://kjzz.org/content/1861234/arizona-california-and-nevada-submit-water-conservation-plan-lower-colorado-river" \
  --source-type news_article \
  --asserted-date "2026-05-01" \
  --subjects "Arizona" "water cuts" "Lower Basin proposal" \
  --confidence high \
  --output examples/tracker-claims/state-commitments.json

# California
python python/emit.py \
  --claim-text "California pledged to cut 440,000 acre-feet of water use over 2026-2028" \
  --claim-type factual_claim \
  --source-uri "https://kjzz.org/content/1861234/arizona-california-and-nevada-submit-water-conservation-plan-lower-colorado-river" \
  --source-type news_article \
  --asserted-date "2026-05-01" \
  --subjects "California" "water cuts" "Lower Basin proposal" \
  --confidence high \
  --output examples/tracker-claims/state-commitments.json

# Nevada
python python/emit.py \
  --claim-text "Nevada pledged to cut 50,000 acre-feet of water use over 2026-2028" \
  --claim-type factual_claim \
  --source-uri "https://kjzz.org/content/1861234/arizona-california-and-nevada-submit-water-conservation-plan-lower-colorado-river" \
  --source-type news_article \
  --asserted-date "2026-05-01" \
  --subjects "Nevada" "water cuts" "Lower Basin proposal" \
  --confidence high \
  --output examples/tracker-claims/state-commitments.json
```

### 3. Emit Timeline Event Claims

```bash
python python/emit.py \
  --claim-text "Seven Colorado River states failed to reach agreement by Nov 11, 2025 federal deadline" \
  --claim-type event_claim \
  --source-uri "https://www.reuters.com/..." \
  --source-type news_article \
  --asserted-date "2025-11-11" \
  --subjects "negotiations" "federal deadline" "all seven states" \
  --confidence high \
  --output examples/tracker-claims/timeline-events.json
```

## Output Files

- `reservoir-levels.json` - Live USBR data claims
- `state-commitments.json` - Lower Basin cut pledges
- `timeline-events.json` - Historical negotiation events

## Verification Workflow

1. **Emit initial claims** (above)
2. **Verify against additional sources** (use `/verify-claim` skill when available)
3. **During outreach** - If state agencies dispute claims, emit `claim.disputed` events
4. **After corrections** - Emit `claim.retracted` if claim was wrong

## Integration with Tracker

The tracker HTML at `colorado-river-tracker.html` already has inline source comments like:

```html
<!-- CLAIM: AZ 760K cut | TIER: 1 | SOURCE: KJZZ May 11, 2026 -->
```

These can be converted to OpenClaims events, giving the tracker a formal provenance layer that:
- Tracks claim lifecycle (emitted → verified → disputed → retracted)
- Enables dispute resolution during outreach
- Provides interoperable claim data for other journalists
- Adds credibility signals in the UI (optional future enhancement)

## Next Steps

1. Run the emit commands above to generate initial claim files
2. Test the `/emit-claim` skill by pointing it at tracker data
3. Build `/verify-claim` skill to add verification events
4. During outreach phase, use `/dispute-claim` if agencies challenge facts
