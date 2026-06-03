# Health Diagnostic Waveform Preview

## Purpose
Make the health diagnostic self-contained, quieter, and inspectable by recording the actual diagnostic output waves and rendering a waveform preview.

## Hypothesis
A fixed ambient/source/gap/anti sequence with recorded output waveforms will let us verify both playback paths without manual supervision, while still leaving artifacts that show what was played.

## Setup
- Mac output routed to `MacBook Pro Speakers`
- Mac system volume set to `100`
- Android phone connected through the standard demo path
- `scripts/run_phone_source_authority.py --health-diagnostic`
- Source output device: `3`
- Anti output device: `2`
- Health tone: `140 Hz`

## Procedure
1. Run deterministic phone/Mac prep.
2. Play ambient, source, gap, and anti segments in a fixed sequence.
3. Record the phone-mic segment metrics.
4. Save the generated source and anti waveforms to disk.
5. Render an SVG preview of the actual output waves and timeline.

## Success Criteria
- The health diagnostic runs without manual supervision.
- It writes waveform artifacts and an SVG preview.
- The report shows both source and anti paths are visible at the phone mic.

## Artifacts
- [report](../../runs/phone_source_authority/20260603-153819_phone_health_diagnostic/report.json)
- [source waveform](../../runs/phone_source_authority/20260603-153819_phone_health_diagnostic/health_diagnostic_source_waveform.wav)
- [anti waveform](../../runs/phone_source_authority/20260603-153819_phone_health_diagnostic/health_diagnostic_anti_waveform.wav)
- [waveform SVG](../../runs/phone_source_authority/20260603-153819_phone_health_diagnostic/health_diagnostic_summary.svg)
- [samples](../../runs/phone_source_authority/20260603-153819_phone_health_diagnostic/phone_mic_samples.jsonl)

## Results
- The health sequence completed end to end.
- `source_visible=true`
- `anti_visible=true`
- `all_have_authority=true`
- The waveform artifacts were written successfully.
- The SVG now shows the entire health check as a dBFS magnitude timeline, with source and anti traces on the same axis.

## Conclusion
The health diagnostic can now record and visualize the actual output waves across the whole check while staying bounded and automated.

## Next Step
Use the wrapper health diagnostic as the default preflight for the next predictive experiment, and inspect the waveform SVG plus report if a run looks suspicious.
