from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Dict, Any

import vertexai
from vertexai.preview import reasoning_engines


ROOT_DIR = Path(__file__).resolve().parents[1]
RESOURCE_FILE = ROOT_DIR / "agents" / "reasoning_engine_resources.json"

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import get_settings


def _load_resources() -> Dict[str, str]:
    if not RESOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Resource file not found: {RESOURCE_FILE}. Run scripts/deploy_agents.py first."
        )
    resources = json.loads(RESOURCE_FILE.read_text(encoding="utf-8"))
    required = {"incident_analyst", "security_analyst", "supervisor"}
    missing = required.difference(resources.keys())
    if missing:
        raise ValueError(f"Missing resource keys in {RESOURCE_FILE}: {sorted(missing)}")
    return resources


def _default_incident() -> str:
    return str(
        {
            "timestamp": "2008-11-09 21:05:00",
            "anomaly": "Unauthorized access spike",
            "details": "401 errors clustered from one origin.",
        }
    )


def _load_payload(args: argparse.Namespace) -> str:
    if args.payload:
        return args.payload
    if args.payload_file:
        return Path(args.payload_file).read_text(encoding="utf-8")
    return _default_incident()


def _resolve_query_param(engine: reasoning_engines.ReasoningEngine) -> str:
    schemas = engine.operation_schemas()
    for schema in schemas:
        if schema.get("name") != "query":
            continue
        properties = schema.get("parameters", {}).get("properties", {})
        if properties:
            return next(iter(properties.keys()))
    # Fallback for older/unknown schemas.
    return "input_text"


def invoke_engine(engine_name: str, payload: str) -> Any:
    settings = get_settings()
    resources = _load_resources()
    if engine_name not in resources:
        raise KeyError(f"Unknown engine '{engine_name}'. Valid values: {sorted(resources.keys())}")

    vertexai.init(
        project=settings.project_id,
        location=settings.location,
        staging_bucket=settings.staging_bucket,
    )

    engine = reasoning_engines.ReasoningEngine(resources[engine_name])
    param_name = _resolve_query_param(engine)
    return engine.query(**{param_name: payload})


def main() -> None:
    parser = argparse.ArgumentParser(description="Invoke deployed BankOps Reasoning Engines.")
    parser.add_argument(
        "--engine",
        default="supervisor",
        choices=["supervisor", "incident_analyst", "security_analyst"],
        help="Which deployed engine to invoke.",
    )
    parser.add_argument(
        "--payload",
        help="Raw payload string to send to the engine query method.",
    )
    parser.add_argument(
        "--payload-file",
        help="Path to a file containing the payload text.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List deployed resource IDs from reasoning_engine_resources.json and exit.",
    )

    args = parser.parse_args()
    resources = _load_resources()

    if args.list:
        print(json.dumps(resources, indent=2))
        return

    payload = _load_payload(args)
    result = invoke_engine(args.engine, payload)

    if isinstance(result, (dict, list)):
        print(json.dumps(result, indent=2, default=str))
    else:
        print(result)


if __name__ == "__main__":
    main()

