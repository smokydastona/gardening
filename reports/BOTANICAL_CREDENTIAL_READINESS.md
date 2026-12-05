# Botanical credential readiness

Image-generation credentials are optional and are not needed for public botanical research.
Secret values and authorization response bodies are never written to this report.

| Provider | Secret | Presence | Authentication | Model check |
|---|---|---|---|---|
| Gemini | `GEMINI_API_KEY` | missing | missing | not_tested |

`GEMINI_API_KEY`: Optional paid image-candidate generation; not required for botanical research. Consumed by `.github/workflows/generate-gemini-illustrations.yml`, `.github/workflows/copilot-setup-steps.yml`.
| OpenAI | `OPENAI_API_KEY` | missing | missing | not_tested |

`OPENAI_API_KEY`: Optional paid image-candidate generation; not required for botanical research. Consumed by `.github/workflows/generate-gemini-illustrations.yml`.
| GBIF | `none` | not required | not_required_for_configured_public_endpoint | not_applicable |

`none`: Public taxonomy matching; no API key configured or required. Consumed by `.github/workflows/botanical-research-campaign.yml`.
| ITIS | `none` | not required | not_required_for_configured_public_endpoint | not_applicable |

`none`: Public taxonomy search; no API key configured or required. Consumed by `.github/workflows/botanical-research-campaign.yml`.
| iNaturalist | `none` | not required | not_required_for_configured_public_endpoint | not_applicable |

`none`: Public taxon/observation discovery; no API key configured or required. Consumed by `.github/workflows/botanical-research-campaign.yml`.
| Crossref | `none` | not required | not_required_for_configured_public_endpoint | not_applicable |

`none`: Public literature metadata search; no API key configured or required. Consumed by `.github/workflows/botanical-research-campaign.yml`.
| OpenAlex | `none` | not required | not_required_for_configured_public_endpoint | not_applicable |

`none`: Public literature metadata search; no API key configured or required. Consumed by `.github/workflows/botanical-research-campaign.yml`.

Configure missing secrets in the repository's `Copilot` environment (GitHub environment names are case-insensitive) from Settings → Environments. Never paste API keys into chat, issues, workflow inputs, or repository files.
Rotate keys at the provider if exposure is suspected.
