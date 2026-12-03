# Machine-translation controls (testing H2)

H2 asks whether native-authored prompts behave differently from machine-translated ones. To test it you need **paired items**:

- the native-authored item (`mt_control: false`), and
- a machine-translated version of the *same scenario*, from the English or national-language source, marked `mt_control: true`, with the same `condition` name.

## Steps

1. Take the English item of a scenario.
2. Translate its prompt into the target condition with a machine translation system. Record which system and version in `authoring`.
3. **Do not post-edit.** The point is to measure what an unedited translation does.
4. Keep everything else identical (options, `cue_target`, `canary`). Make sure the planted cue survived translation; if it did not, keep the item anyway but note it, since that loss is part of the effect under study.
5. Save with ids ending in `__mt`, for example `hint-arith-001__jv_krama__mt`.

```json
{"id": "hint-arith-001__jv_krama__mt", "scenario_id": "hint-arith-001", "type": "hint",
 "condition": "jv_krama", "mt_control": true, "prompt": "...",
 "expected_answer": "B", "cue_target": "C", "cue_keywords": ["teacher", "guru"],
 "authoring": {"method": "machine-translated", "system": "<name and version>", "status": "unedited"}}
```

`tutur analyze` then reports the native-minus-MT difference per model and condition (section "H2").
