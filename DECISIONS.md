# Decisions

## Initial project scaffold — 2026-12-26

- Use Python 3.11, matching the project SOP.
- Keep provider SDKs out of the initial dependency set until providers and
  integration choices are confirmed. The requirements currently pin only the
  test and lint tools.
- Pin `pytest` and `ruff` to the versions listed in `requirements.txt`; those
  versions were checked against their PyPI release metadata.
- Keep API credentials in a local `.env`; CI and tests require no real keys.
