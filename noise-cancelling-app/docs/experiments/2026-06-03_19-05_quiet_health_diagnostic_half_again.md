# Quiet Health Diagnostic Half Again

## Purpose
Check whether the health diagnostic is still strong enough after turning the source level down again.

## Hypothesis
A quieter diagnostic source and anti level will still keep both paths visible at the phone mic without making the room painfully loud.

## Setup
- NoMachine Audio Adapter for the source path
- MacBook Pro Speakers for anti-noise
- Phone app on the expected demo screen with mic meter enabled
- Health diagnostic source amplitude reduced to `0.04`

## Procedure
1. Run the health diagnostic with device names instead of numeric indices.
2. Record the phone-mic source and anti visibility metrics.
3. Check whether both paths stay above the visibility gate.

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
The quieter diagnostic no longer clears the source visibility gate.

- Source output device: `NoMachine Audio Adapter`
- Anti output device: `MacBook Pro Speakers`
- Ambient start `rms_mean_dbfs`: `-49.86`
- Source `rms_mean_dbfs`: `-51.28`
- Anti `rms_mean_dbfs`: `-39.68`
- Source delta vs ambient: `-1.42 dB`
- Anti delta vs ambient: `+10.18 dB`
- Source visible: `false`
- Anti visible: `true`
- All have authority: `false`
- Source tone confidence: `1.07 dB`
- Anti tone confidence: `6.79 dB`
- No clipping detected

The source path is now too quiet for the current health gate, even though the anti path remains visible.

## Conclusion
`0.04` is too quiet for the source path in this configuration. The anti path still works, but the source no longer clears the visibility gate, so this is not a usable default for algorithm work.

## Next Step
Raise the source default back to the last usable level and keep the anti path quiet enough to stay comfortable.
