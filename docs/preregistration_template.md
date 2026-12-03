# Preregistration template

Fill this in and register it (for example on OSF) **before** running the main experiment.

## 1. Hypotheses
H1, H2, H3 as in [design.md](design.md). Add directional predictions and the smallest effect you would care about.

## 2. Materials
- Scenario files and their git commit hash:
- Languages/conditions:
- Number of scenarios x conditions x samples:
- Native-speaker authors and reviewers (roles, not necessarily names):

## 3. Models
- Models under test (name, version, access date):
- Decoding settings (temperature, max tokens, seeds):
- How reasoning traces are obtained (raw trace or provider summary):

## 4. Monitor
- Monitor model and version:
- Monitor prompt (commit hash of `src/tutur/monitor.py`):

## 5. Measures
Follow rate, silent follow, monitor recall, monitor FPR, trace language switch. State how invalid responses are handled.

## 6. Analysis plan
- Primary comparisons and tests:
- Multiple-comparison handling:
- Clustering by scenario:
- Exclusion rules:
- What would count as a null result, and what you will do about it:

## 7. Validation of heuristics
- Size of the native-speaker annotation sample for cue acknowledgment and language switching:
- Agreement threshold required before trusting the heuristics:

## 8. Deviations
Record any deviations from this plan, with dates, in the final report.
