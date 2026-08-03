# Reliability Evaluation Results

**7/7 tests passed**

| Test Case | Result | Detail |
|---|---|---|
| Normal request | Pass | Top pick: Sunrise City (score 4.80) |
| Deterministic/consistent output | Pass | Consistent ranking across 2 runs: [4, 1] |
| Energy value out of range (4.2) | Pass | energy=4.2 clamped to 1.0, request completed |
| Missing required field (mood) | Pass (correctly rejected) | user_prefs missing required keys: {'mood'} |
| Empty song catalog | Pass (correctly rejected) | Song catalog is empty — cannot generate recommendations |
| Malformed song rows in catalog | Pass | Malformed rows dropped, 4 valid recommendations returned |
| Unknown strategy name | Pass | Unknown strategy fell back to 'balanced' without crashing |
