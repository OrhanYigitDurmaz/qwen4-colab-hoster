# qwen4-colab-hoster

Self-contained Google Colab hoster for [`OBLITERATUS/Qwen4-35B-A3B-OBLITERATED`](https://huggingface.co/OBLITERATUS/Qwen4-35B-A3B-OBLITERATED) with:

- **OpenAI-compatible API** (`/v1/chat/completions`, `/v1/models`) + **Anthropic Messages API** (`/v1/messages`, `/v1/messages/count_tokens`) + built-in `llama-server` Web UI
- **GPU auto-profiling & selective weight staging** — downloads only the single artifact needed for your GPU (`Q8_0` 59.1 GB on A100-80GB/H100/G4, `Q4_K_M` 35.5 GB on A100-40GB/L4, or `BF16` for vLLM)
- **Cloudflare Named Tunnel** support for a permanent HTTPS domain (or automatic Quick Tunnel fallback)
- **3-layer Compute-Unit anti-burn guardrails** — auto-unassigns the Colab runtime on idle (`3600s` / 1 h default), max session TTL (`14400s` / 4 h), or unhealthy engine (`600s` / 10 min)
- **Headless CLI** (`colab-cli`) and **Colab Notebook** workflows — zero dependency on third-party hoster repositories

---

## Repository Layout

```text
├── configs/
│   └── opencode.example.jsonc          # OpenCode provider config template
├── notebooks/
│   └── Qwen4_35B_OBLITERATED_Colab_Hoster.ipynb
├── scripts/colab/
│   ├── adopt_session.py                # Adopt an externally-created Colab session into colab-cli
│   ├── bootstrap_colab_qwen4_35b.sh    # Remote setup & engine/bridge launcher
│   ├── qwen_colab_fleet.py             # Headless Colab orchestrator (start/status/smoke-chat/stop/usage)
│   └── start_qwen_session.sh           # Convenience launcher reading .env
├── services/qwen-colab-worker/
│   ├── qwen_bridge.py                  # Watchdog, Cloudflare Tunnel manager, and CU guardrails
│   ├── qwen_weights.py                 # GPU tier detection, selective staging, and llama-server/vLLM args
│   └── requirements.txt
├── tests/                              # Unit tests (pytest)
├── .env.example
├── LICENSE                             # Apache 2.0
└── NOTICE
```

---

## Supported GPU Tiers

| Tier | Typical Hardware | Engine / Quant | Context | Parallel Slots | Client Autocompact |
| --- | --- | --- | --- | --- | --- |
| `a100_80gb` / `h100_80gb` / `g4_blackwell_96gb` | A100 80 GB, H100 80 GB, G4 96 GB | `llama_cpp` / `Q8_0` (59.1 GB) | `1,048,576` total (`524,288`/slot) | `2` | `400,000` |
| `a100_40gb` | A100 40 GB | `llama_cpp` / `Q4_K_M` (35.5 GB) | `524,288` total (`524,288`/slot) | `1` | `400,000` |
| `l4_24gb` | L4 24 GB | `llama_cpp` / `Q4_K_M` (35.5 GB) | `65,536` | `1` | `65,536` |

The 20B Per-Layer Embedding (PLE) table is offloaded to host RAM (`-ot per_layer_token_embd=CPU`).

---

## Quick Start (Headless CLI)

### 1. Local setup

```bash
cp .env.example .env
chmod 600 .env
# Edit .env with your QWEN_API_KEY, CLOUDFLARE_TUNNEL_TOKEN, and QWEN_PUBLIC_URL

python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

Make sure `google-colab-cli` (`colab`) is installed and authenticated.

### 2. Adopt an existing Colab session (if created in the browser)

If you already started a Colab GPU runtime in the browser and `colab sessions` shows `[?]`:

```bash
~/.local/share/uv/tools/google-colab-cli/bin/python scripts/colab/adopt_session.py -s qwen4-a100
colab status -s qwen4-a100
```

### 3. Launch the stack

```bash
# Auto-detect existing session hardware
PYTHON_BIN=.venv/bin/python ./scripts/colab/start_qwen_session.sh qwen4-a100

# Or explicitly choose runtime tier when provisioning a new session:
#   a100-80gb -> A100 High-RAM, Q8_0, 2x 512K context
#   a100-40gb -> A100 Standard, Q4_K_M, 1x 512K context
QWEN_RUNTIME=a100-40gb PYTHON_BIN=.venv/bin/python ./scripts/colab/start_qwen_session.sh qwen4-a100
```

By default this:
- reuses the active `qwen4-a100` session (does not recreate it),
- uploads the local worker bundle from this repository directly into the Colab VM,
- auto-detects the GPU tier and stages only the matching GGUF weights,
- starts `llama-server`, `qwen_bridge.py`, and `cloudflared` with `3600s` (1 h) idle auto-unassign and `14400s` (4 h) max TTL.

### 4. Check status, smoke test, and stop

```bash
# Status
set -a; source .env; set +a
COLAB_CLI_BIN=$(command -v colab) .venv/bin/python scripts/colab/qwen_colab_fleet.py status -s qwen4-a100

# Remote smoke chat
COLAB_CLI_BIN=$(command -v colab) .venv/bin/python scripts/colab/qwen_colab_fleet.py smoke-chat -s qwen4-a100

# Stop & release Colab VM (stops CU billing)
COLAB_CLI_BIN=$(command -v colab) .venv/bin/python scripts/colab/qwen_colab_fleet.py stop -s qwen4-a100
```

---

## Quick Start (Google Colab Notebook)

1. Upload [`notebooks/Qwen4_35B_OBLITERATED_Colab_Hoster.ipynb`](notebooks/Qwen4_35B_OBLITERATED_Colab_Hoster.ipynb) to Google Colab.
2. Select **Runtime → Change runtime type → A100 / H100 / G4 / L4** (enable **High-RAM** when using A100).
3. Add Colab Secrets (key icon in the left sidebar):
   - `QWEN_API_KEY` — your static API key
   - `CLOUDFLARE_TUNNEL_TOKEN` & `QWEN_PUBLIC_URL` — optional, for a permanent Named Tunnel domain
   - `GITHUB_TOKEN` — required if cloning this repository while it is **private** (fine-grained PAT with read-only Contents access to `OrhanYigitDurmaz/qwen4-colab-hoster`)
4. Run all cells top to bottom.

---

## Client Usage

### OpenAI Python SDK

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://ai.example.com/v1",
    api_key="<QWEN_API_KEY>",
)

resp = client.chat.completions.create(
    model="qwen4-35b",
    messages=[{"role": "user", "content": "Hello"}],
    max_tokens=512,
    temperature=0.7,
    top_p=0.95,
    extra_body={"min_p": 0.08, "top_k": 0},
)
print(resp.choices[0].message.content)
```

### Anthropic-compatible clients (e.g. Claude Code)

```bash
export ANTHROPIC_BASE_URL="https://ai.example.com"
export ANTHROPIC_AUTH_TOKEN="<QWEN_API_KEY>"
export ANTHROPIC_DEFAULT_SONNET_MODEL="qwen4-35b"
```

### OpenCode

See [`configs/opencode.example.jsonc`](configs/opencode.example.jsonc).

---

## Running Tests

```bash
.venv/bin/python -m pytest -q
```

---

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
