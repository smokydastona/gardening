"""Secret-safe credential presence and provider access preflight."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROVIDERS = (
    {
        "provider": "Gemini",
        "secret_name": "GEMINI_API_KEY",
        "purpose": "Optional paid image-candidate generation; not required for botanical research.",
        "workflows": [
            ".github/workflows/generate-gemini-illustrations.yml",
            ".github/workflows/copilot-setup-steps.yml",
        ],
        "url": "https://generativelanguage.googleapis.com/v1beta/models",
        "models": {"gemini-2.5-flash-image"},
    },
    {
        "provider": "OpenAI",
        "secret_name": "OPENAI_API_KEY",
        "purpose": "Optional paid image-candidate generation; not required for botanical research.",
        "workflows": [".github/workflows/generate-gemini-illustrations.yml"],
        "url": "https://api.openai.com/v1/models",
        "models": {"gpt-image-2.6-sunburst"},
    },
)

PUBLIC_APIS = (
    ("GBIF", "Public taxonomy matching; no API key configured or required."),
    ("ITIS", "Public taxonomy search; no API key configured or required."),
    ("iNaturalist", "Public taxon/observation discovery; no API key configured or required."),
    ("Crossref", "Public literature metadata search; no API key configured or required."),
    ("OpenAlex", "Public literature metadata search; no API key configured or required."),
)


def _check(provider: dict) -> dict:
    secret = os.environ.get(provider["secret_name"], "")
    present = bool(secret)
    record = {
        "provider": provider["provider"],
        "secret_name": provider["secret_name"],
        "secret_present": present,
        "optional": True,
        "purpose": provider["purpose"],
        "workflows": provider["workflows"],
        "configuration_location": "Repository Settings > Environments > copilot > Environment secrets",
        "public_research_alternative": "Public unauthenticated research APIs; image credentials are not required.",
        "last_successful_authentication_test": "not_recorded",
        "rotation_guidance": "Rotate at the provider if exposure is suspected; update only the copilot environment secret.",
        "authentication": "not_tested",
        "model_availability": "not_tested",
        "error": "",
        "tested_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if not present:
        record["authentication"] = "missing"
        return record
    headers = {"Accept": "application/json", "User-Agent": "ErringtonGardeningCredentialPreflight/1.0"}
    if provider["provider"] == "OpenAI":
        headers["Authorization"] = f"Bearer {secret}"
    else:
        headers["x-goog-api-key"] = secret
    request = urllib.request.Request(provider["url"], headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read(2_000_001))
            models = {
                item.get("name", "").split("/")[-1]
                for item in data.get("data", data.get("models", []))
                if isinstance(item, dict)
            }
            record["authentication"] = "passed" if response.status == 200 else "failed"
            if record["authentication"] == "passed":
                record["last_successful_authentication_test"] = record["tested_at_utc"]
            record["model_availability"] = (
                "at_least_one_configured_model_available"
                if models.intersection(provider["models"]) else "configured_model_not_listed"
            )
    except urllib.error.HTTPError as error:
        record["authentication"] = "failed"
        record["error"] = f"HTTP {error.code}; response body suppressed"
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        record["authentication"] = "indeterminate"
        record["error"] = f"{type(error).__name__}; details suppressed"
    return record


def preflight() -> dict:
    providers = [_check(provider) for provider in PROVIDERS]
    providers.extend({
        "provider": name,
        "secret_name": "none",
        "secret_present": False,
        "optional": True,
        "purpose": purpose,
        "workflows": [".github/workflows/botanical-research-campaign.yml"],
        "configuration_location": "No credential configuration required.",
        "public_research_alternative": "Public unauthenticated API endpoint.",
        "authentication": "not_required_for_configured_public_endpoint",
        "model_availability": "not_applicable",
        "last_successful_authentication_test": "not_applicable",
        "rotation_guidance": "No API credential is configured for this provider.",
        "error": "",
        "tested_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    } for name, purpose in PUBLIC_APIS)
    return {
        "schema_version": 1,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "credential_source": "process environment or GitHub Actions environment secrets",
        "secret_values_disclosed": False,
        "providers": providers,
    }


def write_report(repo: Path, result: dict) -> None:
    path = repo / "reports" / "BOTANICAL_CREDENTIAL_READINESS.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# Botanical credential readiness", "",
        "Image-generation credentials are optional and are not needed for public botanical research.",
        "Secret values and authorization response bodies are never written to this report.", "",
        "| Provider | Secret | Presence | Authentication | Model check |",
        "|---|---|---|---|---|",
    ]
    for item in result["providers"]:
        presence = ("not required" if item["secret_name"] == "none"
                    else "present" if item["secret_present"] else "missing")
        lines.append(
            f"| {item['provider']} | `{item['secret_name']}` | "
            f"{presence} | {item['authentication']} | "
            f"{item['model_availability']} |"
        )
        lines.append("")
        lines.append(f"`{item['secret_name']}`: {item['purpose']} Consumed by "
                     f"{', '.join(f'`{workflow}`' for workflow in item['workflows'])}.")
    lines.extend(["", "Configure missing secrets in the repository's `Copilot` environment "
                  "(GitHub environment names are case-insensitive) from Settings → Environments. "
                  "Never paste API keys into chat, issues, workflow inputs, or repository files.",
                  "Rotate keys at the provider if exposure is suspected."])
    (repo / "reports" / "BOTANICAL_CREDENTIAL_READINESS.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
