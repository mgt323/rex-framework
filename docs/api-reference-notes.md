# REX API reference notes

Source: `api-reference-42-62.pdf` (REX device Python API, pages 42–62).

## CPRI vs eCPRI

| Standard | Connection | API module |
|----------|------------|------------|
| CPRI | Direct ASCII/TCP per optical port (e.g. 3000–3009) | None — text commands only |
| eCPRI | TCP to control port(s) via vendor module | REX API from installation |

## Channel numbering

Channels are numbered from **0** in order:

1. QSFP0 (all channels)
2. QSFP1 (all channels)
3. SFP0
4. SFP1

Channel names: `(Q)SFPn/CHn` — QSFP/SFP index from 0, channel (CH) from 1.

## MVP wrapped functions

- `get_device_status()`
- `get_channel_statistics(channels, resetStatuses=False)`
- `get_optical_port_status(port_num)`
- `read_register(channel, space, reg)`

Add more wrappers in `src/rex/ecpri/api.py` as test cases need them.

## eCPRI connection strategies (automation)

| Strategy | REX | Behavior |
|----------|-----|----------|
| `static` | REX2 eCPRI | Fixed channel→port in JSON (e.g. ch0 → 1120) |
| `dynamic_pool` | REX1 eCPRI multiuser | Reserve from pool 1120–1125, release on teardown |
| `single_user_1111` | REX1 eCPRI | Single port 1111, all channels; no multiuser section |

## Port collision

Use `exclusive_ports: true` in config. Framework locks `~/.rex-framework/locks/{host}_{port}.lock` before connect.

## Vendor module

Set `rex_api_module_path` in JSON or `REX_API_MODULE_PATH` env to the directory containing the REX installation API module. Without it, `rex.ecpri.rex_api_stub` is used for offline tests.
