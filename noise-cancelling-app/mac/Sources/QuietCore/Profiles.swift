// `noise_cancelling/always_on`'s guess per model, a copy of `solve/mac_profiles.json`: Hz, dB, degrees.
// Kept as code, so that the signed app holds no loose resource bundle. `parity.py` fails if the two differ.

let macProfilesJSON = """
{
  "general": [[100, 3, 48], [150, 5, 42], [200, 15, 75], [240, 15, 30]],
  "MacBookPro18,3": [[100, 3, 48], [150, 5, 42], [200, 15, 75], [240, 15, 30]]
}
"""
