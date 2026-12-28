# Pause-Aware Voice Interview Coach

A Python project investigating whether pause-aware turn detection can reduce
false cut-offs for Indian English and Hinglish interview answers without
excessive response delay. The project scope, architecture, evaluation plan, and
privacy requirements are in [docs/SOP.md](docs/SOP.md).

## Project layout

- `app/`: voice application packages
- `eval/`: evaluation and replay tools
- `tests/`: automated tests
- `data/`: local-only dataset files; contents are ignored by Git
- `docs/`: project documentation

## Setup (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Fill in `.env` only when credentials are needed; automated tests do not use
real API keys.

## Check

```powershell
ruff check .
pytest
```
