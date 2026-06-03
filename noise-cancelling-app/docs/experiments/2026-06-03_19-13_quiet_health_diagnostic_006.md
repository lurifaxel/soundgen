# Quiet Health Diagnostic 0.06

## Purpose
Check whether a slightly louder but still quiet health diagnostic source level keeps the source path visible while remaining comfortable.

## Hypothesis
`0.06` will stay above the source visibility floor while remaining quieter than the last usable default.

## Setup
- Source output device: `NoMachine Audio Adapter`
- Anti output device: `MacBook Pro Speakers`
- Phone app on the expected demo screen with mic meter enabled
- Health diagnostic source amplitude `0.06`

## Procedure
1. Run the health diagnostic at `140 Hz`.
2. Measure source and anti visibility at the phone mic.
3. Compare against the `0.04` and `0.08` runs.

## Success Criteria
- `source_visible=true`
- `anti_visible=true`
- `all_have_authority=true`
- No clipping or obvious instability

## Artifacts
- `report.json`
- `config.json`
- `phone_mic_samples.jsonl`
- `health_diagnostic_summary.svg`

## Results
`0.06` is still strong enough and is the best quiet default so far.

- Source output device: `NoMachine Audio Adapter`
- Anti output device: `MacBook Pro Speakers`
- Ambient start `rms_mean_dbfs`: `-67.92`
- Source `rms_mean_dbfs`: `-60.58`
- Anti `rms_mean_dbfs`: `-32.97`
- Source delta vs ambient: `+7.34 dB`
- Anti delta vs ambient: `+34.95 dB`
- Source visible: `true`
- Anti visible: `true`
- All have authority: `true`
- Source tone confidence: `3.19 dB`
- Anti tone confidence: `12.55 dB`
- No clipping detected

## Conclusion
`0.06` is a usable quiet diagnostic default. It is quieter than `0.08`, still clears the visibility gate, and gives us enough headroom to keep the health check comfortable without losing the source path.

## Next Step
Use `0.06` as the quiet diagnostic baseline for the next predictive calibration or algorithm run.
