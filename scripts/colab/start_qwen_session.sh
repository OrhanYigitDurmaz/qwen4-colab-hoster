#!/usr/bin/env bash
# Launch or attach Qwen4-35B-A3B-OBLITERATED on a Google Colab GPU runtime.
#
# Usage:
#   ./scripts/colab/start_qwen_session.sh [session_name] [extra qwen_colab_fleet.py args...]
#
# Reads configuration from .env (or QWEN_ENV_FILE).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SESSION="${1:-qwen4-a100}"
if [[ $# -ge 1 ]]; then
  shift
fi

ENV_FILE="${QWEN_ENV_FILE:-${REPO_ROOT}/.env}"
if [[ -f "${ENV_FILE}" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${ENV_FILE}"
  set +a
fi

ARGS=(
  start
  -s "${SESSION}"
  --runtime "${QWEN_RUNTIME:-auto}"
  --gpu "${QWEN_GPU:-A100}"
  --fallback-gpus "${QWEN_FALLBACK_GPUS:-none}"
  --gpu-max-rounds "${QWEN_GPU_MAX_ROUNDS:-1}"
  --engine "${QWEN_ENGINE:-auto}"
  --quant "${QWEN_QUANT:-auto}"
  --idle-unassign-seconds "${IDLE_UNASSIGN_SECONDS:-3600}"
  --max-session-ttl-seconds "${MAX_SESSION_TTL_SECONDS:-14400}"
  --unhealthy-unassign-seconds "${UNHEALTHY_UNASSIGN_SECONDS:-600}"
  --wait-ready
  --ready-timeout "${READY_TIMEOUT:-1800}"
)

if [[ -n "${CLOUDFLARE_TUNNEL_TOKEN:-}" ]]; then
  ARGS+=(--cloudflared-token "${CLOUDFLARE_TUNNEL_TOKEN}")
fi
if [[ -n "${QWEN_PUBLIC_URL:-}" ]]; then
  ARGS+=(--public-url "${QWEN_PUBLIC_URL}")
fi

export COLAB_CLI_BIN="${COLAB_CLI_BIN:-$(command -v colab)}"
exec "${PYTHON_BIN:-python3}" "${REPO_ROOT}/scripts/colab/qwen_colab_fleet.py" "${ARGS[@]}" "$@"
