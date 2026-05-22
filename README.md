# REX Test Framework

Modular **pytest** framework for testing **REX** (Fronthaul BB simulator) with **CPRI** (ASCII socket) and **eCPRI** (REX API module).

## Quick start

```bash
cd F:\Documents\CursorProjects\rex-framework
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

The workspace uses the local interpreter at `.venv/Scripts/python.exe` (Python 3.10+). VS Code/Cursor picks it up via `.vscode/settings.json`.

Offline tests use the built-in API stub. With a real REX:

```bash
pytest --rex-config configs/rex1_cpri.json --rex-host 192.168.1.10
```

CPRI hardware check (ACTUALSTATUS + `State` line A/B/C/D/EF/G):

```bash
pytest -m "cpri and requires_rex" --rex-config configs/rex1_cpri.json --rex-host 192.168.1.10
```

Skip hardware tests locally: `pytest --rex-skip-offline` (or leave default host `127.0.0.1` without `--rex-host`).

## CPRI vs eCPRI

| Standard | How to connect | Example |
|----------|----------------|---------|
| **CPRI** | ASCII/TCP per link port from JSON | `rex_session.execute("SFP0", "ACTUALSTATUS")` |
| **eCPRI** | REX API module + connection strategy | `rex_session.api.get_channel_statistics(channels=[0])` |

CPRI has **no** Python API — you talk to the device directly on ports 3000–3009 (REX1) or 8 links (REX2).

eCPRI uses the vendor module from the REX installation (`rex_api_module_path` or `REX_API_MODULE_PATH`).

## Config profiles

| File | Use case |
|------|----------|
| `configs/rex1_cpri.json` | REX1 CPRI, 10 links |
| `configs/rex2_cpri.json` | REX2 CPRI, 8 links |
| `configs/rex1_ecpri_multiuser.json` | REX1 eCPRI, dynamic pool 1120–1125 |
| `configs/rex1_ecpri_single.json` | REX1 eCPRI, port 1111 single user |
| `configs/rex2_ecpri.json` | REX2 eCPRI, static channel→port |

## Adding a test case

```python
import pytest

@pytest.mark.cpri
@pytest.mark.link("SFP0")
def test_my_cpri_check(rex_session):
    result = rex_session.execute("SFP0", "ACTUALSTATUS")
    assert result.raw_body

@pytest.mark.ecpri
def test_my_ecpri_check(rex_session, optical_link):
    ch = rex_session.resolve_channel(optical_link)
    stats = rex_session.api.get_channel_statistics(channels=[ch])
    assert stats
```

## CLI options

- `--rex-config PATH` — profile JSON
- `--rex-host IP` — override host
- `--rex-model rex1|rex2` — override model
- `--rex-skip-offline` — skip `requires_rex` tests

## Port locking

Set `"exclusive_ports": true` to avoid two runners grabbing the same port (session collision on shared lab REX).

## Documentation

See [docs/api-reference-notes.md](docs/api-reference-notes.md) for channel numbering and API notes from the REX PDF.
