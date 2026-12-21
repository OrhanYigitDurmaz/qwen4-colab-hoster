#!/usr/bin/env python3
"""Adopt an externally-created Google Colab assignment into local `colab-cli` state.

Run with the Python interpreter that has `colab_cli` installed, for example:
  ~/.local/share/uv/tools/google-colab-cli/bin/python scripts/colab/adopt_session.py -s qwen4-a100
"""

from __future__ import annotations

import argparse
import os
from datetime import datetime, timedelta, timezone

from colab_cli.auth import AuthProvider, get_credentials
from colab_cli.client import Client, Prod
from colab_cli.state import SessionState, StateStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Adopt an active Colab assignment into colab-cli.")
    parser.add_argument("-s", "--session", default="qwen4-a100", help="Local session name (default: qwen4-a100).")
    parser.add_argument(
        "--oauth-config",
        default=os.path.expanduser("~/.colab-cli-oauth-config.json"),
        help="Path to colab-cli OAuth config JSON.",
    )
    parser.add_argument(
        "--endpoint",
        default="",
        help="Optional specific Colab endpoint ID when multiple assignments are active.",
    )
    args = parser.parse_args()

    creds = get_credentials(os.path.expanduser(args.oauth_config), provider=AuthProvider.OAUTH2)
    client = Client(Prod(), creds)
    assignments = client.list_assignments()

    if not assignments:
        raise SystemExit("No active Colab assignments found.")

    if args.endpoint:
        matches = [a for a in assignments if a.endpoint == args.endpoint]
        if len(matches) != 1:
            raise SystemExit(f"Expected 1 assignment matching endpoint '{args.endpoint}', found {len(matches)}.")
        a = matches[0]
    else:
        if len(assignments) != 1:
            endpoints = ", ".join(a.endpoint for a in assignments)
            raise SystemExit(
                f"Expected exactly 1 active assignment, found {len(assignments)} ({endpoints}). "
                "Pass --endpoint <id> to select one."
            )
        a = assignments[0]

    state = SessionState(
        name=args.session,
        token=a.runtime_proxy_info.token,
        url=a.runtime_proxy_info.url,
        endpoint=a.endpoint,
        token_expires_at=datetime.now(timezone.utc)
        + timedelta(seconds=a.runtime_proxy_info.token_expires_in_seconds),
        variant=a.variant.name,
        accelerator=a.accelerator.value,
        machine_shape=a.machine_shape.name,
    )
    StateStore().add(state)
    print(
        f"Adopted: {state.name} | endpoint: {state.endpoint} | "
        f"accelerator: {state.accelerator} | shape: {state.machine_shape} | variant: {state.variant}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
