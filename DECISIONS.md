# Decisions

## Initial project scaffold — 2026-12-26

- Use Python 3.11, matching the project SOP.
- Keep provider SDKs out of the initial dependency set until providers and
  integration choices are confirmed. The requirements currently pin only the
  test and lint tools.
- Pin `pytest` and `ruff` to the versions listed in `requirements.txt`; those
  versions were checked against their PyPI release metadata.
- Keep API credentials in a local `.env`; CI and tests require no real keys.

## LLM provider and free-tier data — 2026-12-28

- Use Google's Gemini API with the stable model ID `gemini-3.5-flash-lite`.
- Choose this model for free development use; Google's official model pricing
  lists free-tier input and output tokens for it.
- Google may use free-tier prompts and responses to improve its products.
  Until moving to the paid tier, send only invented test data, never real
  recordings, transcripts, or personal details.
- Keep the model ID in `config/settings.toml` so it can be changed without
  editing application code.
- The connection check uses metadata-only requests and does not generate
  content or audio.
