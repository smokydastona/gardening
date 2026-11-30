"""Image-provider capability registry and adapters.

Model identifiers and limits below were read from provider documentation and the OpenAI
SDK model enumeration retrieved through the research relay (request
20261129T004144Z-41d8f4f1, stored under research_evidence/relay/). Documentation changes;
``validate_model`` therefore also checks the provider's live model list when credentials
exist. Nothing here downgrades a requested model or silently resizes output.
"""

from __future__ import annotations

import base64
import hashlib
import io
import ipaddress
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from contextlib import ExitStack
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

from gardening.illustrations import model_manifest

DOCS_SNAPSHOT = "research_evidence/relay/20261129T004144Z-41d8f4f1"
DOCS_RETRIEVED = "2026-11-29"
TARGET_PORTRAIT = (1536, 2304)


class ProviderError(RuntimeError):
    """Provider failure; ``retryable`` marks transient conditions."""

    def __init__(self, message: str, retryable: bool = False) -> None:
        super().__init__(redact(message))
        self.retryable = retryable


def redact(message: str) -> str:
    message = re.sub(r"(sk-|AIza)[A-Za-z0-9_\-]{8,}", "[REDACTED]", message)
    for name in ("OPENAI_API_KEY", "GEMINI_API_KEY", "COMFYUI_TOKEN"):
        value = os.environ.get(name)
        if value:
            message = message.replace(value, "[REDACTED]")
    return message


@dataclass(frozen=True)
class Capabilities:
    reference_images: int
    editing: bool
    inpainting: bool
    seed: bool
    output_formats: tuple[str, ...]
    portrait_sizes: tuple[str, ...]  # sizes or tiers this model documents for 2:3 / portrait output
    max_native_long_edge: int | None
    quality_levels: tuple[str, ...] = ()
    notes: str = ""


@dataclass(frozen=True)
class ModelSpec:
    provider: str
    model: str
    capabilities: Capabilities
    doc_status: str  # "documented" or "deprecated"
    source: str


def _openai(model: str, note: str, status: str = "documented") -> ModelSpec:
    return ModelSpec(
        "openai",
        model,
        Capabilities(
            reference_images=16,
            editing=True,
            inpainting=True,
            seed=False,
            output_formats=("png", "jpeg", "webp"),
            portrait_sizes=("1024x1536", "1536x2304", "2048x3072", "2160x3840"),
            max_native_long_edge=3840,
            quality_levels=("low", "medium", "high", "auto"),
            notes=note,
        ),
        status,
        "https://platform.openai.com/docs/guides/image-generation",
    )


def _gemini(model: str, refs: int, tiers: tuple[str, ...], note: str) -> ModelSpec:
    return ModelSpec(
        "gemini",
        model,
        Capabilities(
            reference_images=refs,
            editing=True,
            inpainting=False,
            seed=False,
            output_formats=("png",),
            portrait_sizes=tiers,
            max_native_long_edge=None,
            notes=note,
        ),
        "documented",
        "https://ai.google.dev/gemini-api/docs/image-generation",
    )


REGISTRY: dict[tuple[str, str], ModelSpec] = {
    (s.provider, s.model): s
    for s in (
        _openai(
            "gpt-image-2.5-sunburst",
            "Documented for edit precision; sizes above 2560x1440 are described as experimental.",
        ),
        _openai("gpt-image-2.5-flare", "Documented as the fast general-purpose variant."),
        _openai(
            "gpt-image-2.6-sunburst",
            "Listed in the SDK ImageModel enumeration; capabilities assumed to match 2.5.",
        ),
        _openai("gpt-image-2", "Fixed high input fidelity; input_fidelity must be omitted."),
        _openai("gpt-image-1", "Shut down 2026-10-23 per SDK notes.", status="deprecated"),
        _gemini(
            "gemini-3-pro-image",
            14,
            ("1K", "2K", "4K"),
            "Premium reasoning model; up to 14 reference images.",
        ),
        _gemini(
            "gemini-3.1-flash-image",
            14,
            ("1K", "2K", "4K"),
            "Documented for 4K and multi-reference consistency.",
        ),
        _gemini(
            "gemini-2.5-flash-image",
            3,
            ("1K",),
            "Older model; the documentation lists no larger size tiers.",
        ),
    )
}

COMFYUI_SPEC = ModelSpec(
    "comfyui",
    "workflow",
    Capabilities(
        reference_images=16,
        editing=True,
        inpainting=True,
        seed=True,
        output_formats=("png",),
        portrait_sizes=(),
        max_native_long_edge=None,
        notes="Capabilities depend on the user-supplied API-format workflow JSON.",
    ),
    "documented",
    "https://github.com/comfyanonymous/ComfyUI",
)


@dataclass
class GenerationRequest:
    prompt: str
    references: Sequence[Path] = ()
    size: str = "1536x2304"
    quality: str = "high"
    seed: int | None = None
    output_format: str = "png"


@dataclass
class GenerationResult:
    image: bytes
    provider: str
    model: str
    parameters: dict[str, Any]
    usage: dict[str, Any] = field(default_factory=dict)
    elapsed_seconds: float = 0.0


def spec_for(provider: str, model: str) -> ModelSpec:
    if provider == "comfyui":
        return COMFYUI_SPEC
    try:
        return REGISTRY[(provider, model)]
    except KeyError:
        known = ", ".join(sorted(m for p, m in REGISTRY if p == provider)) or "none"
        raise ProviderError(
            f"Unknown {provider} model {model!r}. Registered models: {known}. "
            "Add it to the capability registry after checking provider documentation."
        ) from None


def check_request(spec: ModelSpec, request: GenerationRequest) -> None:
    """Reject unsupported requests instead of degrading them."""
    caps = spec.capabilities
    if spec.doc_status == "deprecated":
        raise ProviderError(f"{spec.model} is deprecated: {spec.capabilities.notes}")
    if len(request.references) > caps.reference_images:
        raise ProviderError(
            f"{spec.model} accepts at most {caps.reference_images} reference images; "
            f"{len(request.references)} supplied"
        )
    if request.output_format not in caps.output_formats:
        raise ProviderError(f"{spec.model} cannot output {request.output_format}")
    if caps.quality_levels and request.quality not in caps.quality_levels:
        raise ProviderError(f"{spec.model} quality must be one of {caps.quality_levels}")
    if spec.provider == "openai":
        _check_openai_size(request.size)
    elif spec.provider == "gemini" and request.size not in caps.portrait_sizes:
        raise ProviderError(
            f"{spec.model} documents portrait tiers {caps.portrait_sizes}; got {request.size!r}"
        )
    elif spec.provider == "comfyui":
        _check_comfyui_size(request.size)


def _check_openai_size(size: str) -> None:
    match = re.fullmatch(r"(\d+)x(\d+)", size)
    if not match:
        raise ProviderError(f"size must be WIDTHxHEIGHT, got {size!r}")
    width, height = int(match[1]), int(match[2])
    pixels = width * height
    if (
        max(width, height) > 3840
        or width % 16
        or height % 16
        or max(width, height) / min(width, height) > 3
        or not 655_360 <= pixels <= 8_294_400
    ):
        raise ProviderError(f"size {size} violates documented OpenAI image size constraints")


def _check_comfyui_size(size: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)x(\d+)", size)
    if not match:
        raise ProviderError(f"ComfyUI size must be WIDTHxHEIGHT, got {size!r}")
    width, height = int(match[1]), int(match[2])
    if (
        width < 64
        or height < 96
        or width > 6144
        or height > 6144
        or width % 8
        or height % 8
        or width * 3 != height * 2
        or width * height > 20_000_000
    ):
        raise ProviderError(
            f"ComfyUI size {size} must be a portrait 2:3 image in supported safe bounds"
        )
    return width, height


def validate_model(
    provider: str, model: str, lister: Callable[[], Sequence[str]] | None = None
) -> list[str]:
    """Check the registry and, when ``lister`` works, the provider's live model list.

    Returns warnings; raises when the model is unknown, deprecated or absent from a live list.
    """
    spec = spec_for(provider, model)
    if spec.doc_status == "deprecated":
        raise ProviderError(f"{model} is deprecated: {spec.capabilities.notes}")
    warnings: list[str] = []
    if lister is None:
        return ["live model list not checked (no credentials or lister supplied)"]
    try:
        available = set(lister())
    except Exception as error:  # noqa: BLE001 - any lister failure is reported, not fatal
        return [f"live model list unavailable: {redact(str(error))}"]
    if not any(model == a or a.endswith("/" + model) for a in available):
        raise ProviderError(f"{model} is not in the live {provider} model list for this account")
    return warnings


def with_retries(
    call: Callable[[], GenerationResult],
    attempts: int = 4,
    sleep: Callable[[float], None] = time.sleep,
) -> GenerationResult:
    for attempt in range(1, attempts + 1):
        try:
            return call()
        except ProviderError as error:
            if not error.retryable or attempt == attempts:
                raise
            sleep(min(60.0, 2.0**attempt))
    raise AssertionError("unreachable")


class Adapter:
    provider = ""

    def __init__(self, model: str) -> None:
        self.spec = spec_for(self.provider, model)
        self.model = model

    def generate(self, request: GenerationRequest) -> GenerationResult:
        check_request(self.spec, request)
        started = time.monotonic()
        result = with_retries(lambda: self._call(request))
        result.elapsed_seconds = round(time.monotonic() - started, 2)
        return result

    def _call(self, request: GenerationRequest) -> GenerationResult:
        raise NotImplementedError


def _retryable_status(status: int | None) -> bool:
    return status in (408, 409, 429, 500, 502, 503, 504)


class OpenAIAdapter(Adapter):
    provider = "openai"

    def __init__(self, model: str, client: Any = None) -> None:
        super().__init__(model)
        self._client = client

    def client(self) -> Any:
        if self._client is None:
            if not os.environ.get("OPENAI_API_KEY"):
                raise ProviderError("OPENAI_API_KEY is not set")
            try:
                from openai import OpenAI
            except ImportError as error:
                raise ProviderError(
                    "Install the OpenAI SDK: python -m pip install openai"
                ) from error
            self._client = OpenAI(timeout=600)
        return self._client

    def _call(self, request: GenerationRequest) -> GenerationResult:
        params = {
            "model": self.model,
            "prompt": request.prompt,
            "size": request.size,
            "quality": request.quality,
            "output_format": request.output_format,
        }
        try:
            with ExitStack() as stack:
                if request.references:
                    handles = [stack.enter_context(p.open("rb")) for p in request.references]
                    response = self.client().images.edit(image=handles, **params)
                else:
                    response = self.client().images.generate(**params)
        except ProviderError:
            raise
        except Exception as error:  # noqa: BLE001 - normalised below
            status = getattr(error, "status_code", None)
            raise ProviderError(
                f"OpenAI image request failed ({type(error).__name__}, HTTP {status}): {error}",
                retryable=_retryable_status(status)
                or isinstance(error, (TimeoutError, ConnectionError)),
            ) from error
        data = getattr(response, "data", None)
        if not data or not getattr(data[0], "b64_json", None):
            raise ProviderError("OpenAI returned no image data")
        usage = getattr(response, "usage", None)
        usage_dict = usage.model_dump() if hasattr(usage, "model_dump") else dict(usage or {})
        return GenerationResult(
            base64.b64decode(data[0].b64_json),
            "openai",
            self.model,
            {
                **params,
                "reference_count": len(request.references),
                "api": "images.edit" if request.references else "images.generate",
            },
            usage_dict,
        )


class GeminiAdapter(Adapter):
    provider = "gemini"

    def __init__(self, model: str, client: Any = None) -> None:
        super().__init__(model)
        self._client = client

    def client(self) -> Any:
        if self._client is None:
            if not os.environ.get("GEMINI_API_KEY"):
                raise ProviderError("GEMINI_API_KEY is not set")
            try:
                from google import genai
            except ImportError as error:
                raise ProviderError(
                    "Install the Gemini SDK: python -m pip install google-genai"
                ) from error
            self._client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        return self._client

    def _call(self, request: GenerationRequest) -> GenerationResult:
        from PIL import Image

        try:
            from google.genai import types

            config = types.GenerateContentConfig(
                response_modalities=["IMAGE"],
                image_config=types.ImageConfig(aspect_ratio="2:3", image_size=request.size),
            )
        except ImportError as error:
            raise ProviderError(
                "Install the Gemini SDK: python -m pip install google-genai"
            ) from error
        try:
            with ExitStack() as stack:
                images = [stack.enter_context(Image.open(p)) for p in request.references]
                response = self.client().models.generate_content(
                    model=self.model, contents=[request.prompt, *images], config=config
                )
        except Exception as error:  # noqa: BLE001
            status = getattr(error, "code", None)
            raise ProviderError(
                f"Gemini image request failed ({type(error).__name__}, HTTP {status}): {error}",
                retryable=_retryable_status(status)
                or isinstance(error, (TimeoutError, ConnectionError)),
            ) from error
        for part in getattr(response, "parts", None) or []:
            blob = getattr(part, "inline_data", None)
            if blob and blob.data and (blob.mime_type or "").startswith("image/"):
                with Image.open(io.BytesIO(blob.data)) as image:
                    buffer = io.BytesIO()
                    image.save(buffer, format="PNG")
                usage = getattr(response, "usage_metadata", None)
                usage_dict = usage.model_dump() if hasattr(usage, "model_dump") else {}
                return GenerationResult(
                    buffer.getvalue(),
                    "gemini",
                    self.model,
                    {
                        "aspect_ratio": "2:3",
                        "image_size": request.size,
                        "reference_count": len(request.references),
                    },
                    usage_dict,
                )
        raise ProviderError(
            "Gemini returned no image; the request may have been blocked or refused"
        )


class ComfyUIAdapter(Adapter):
    """Submit an API-format workflow to a ComfyUI server and download the first output image.

    The workflow JSON must contain the literal placeholders ``__PROMPT__`` and ``__SEED__``
    in values; ``__REFERENCE_1__`` through ``__REFERENCE_N__`` are required when images
    are supplied.
    """

    provider = "comfyui"

    def __init__(
        self,
        workflow: Path,
        server: str = "http://127.0.0.1:8188",
        timeout: float = 900,
        manifest: Path | None = None,
        models_dir: Path | None = None,
    ) -> None:
        super().__init__("workflow")
        self.workflow = workflow
        self.manifest = manifest
        self.models_dir = models_dir
        self.server = server.rstrip("/")
        parsed = urllib.parse.urlparse(self.server)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise ProviderError(
                "ComfyUI server must be an HTTP(S) URL without credentials or query data"
            )
        try:
            loopback = (
                parsed.hostname == "localhost" or ipaddress.ip_address(parsed.hostname).is_loopback
            )
        except ValueError:
            loopback = parsed.hostname.endswith(".localhost")
        if parsed.scheme != "https" and not loopback:
            raise ProviderError("non-loopback ComfyUI servers must use HTTPS")
        self.timeout = timeout

    def _request(
        self,
        path: str,
        payload: dict | None = None,
        *,
        data: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> bytes:
        if payload is not None:
            data = json.dumps(payload).encode()
        req = urllib.request.Request(
            self.server + path,
            data=data,
            headers=headers or {"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            raise ProviderError(
                f"ComfyUI HTTP {error.code}", retryable=_retryable_status(error.code)
            ) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise ProviderError(f"ComfyUI unreachable: {error}", retryable=True) from error

    def _upload_reference(self, path: Path, subfolder: str) -> str:
        if not path.is_file():
            raise ProviderError(f"ComfyUI reference image not found: {path}")
        boundary = f"----gardening-{uuid.uuid4().hex}"
        suffix = path.suffix.lower()
        if not re.fullmatch(r"\.[a-z0-9]{1,8}", suffix):
            suffix = ".png"
        filename = f"reference-{uuid.uuid4().hex}{suffix}"
        content = path.read_bytes()
        fields = (
            (b"image", filename.encode("ascii"), content, b"application/octet-stream"),
            (b"subfolder", None, subfolder.encode("ascii"), None),
            (b"type", None, b"input", None),
            (b"overwrite", None, b"false", None),
        )
        chunks = []
        for name, field_filename, value, content_type in fields:
            chunks.extend((f"--{boundary}\r\n".encode(),))
            disposition = f'Content-Disposition: form-data; name="{name.decode()}"'
            if field_filename:
                disposition += f'; filename="{field_filename.decode()}"'
            chunks.append((disposition + "\r\n").encode())
            if content_type:
                chunks.append(b"Content-Type: " + content_type + b"\r\n")
            chunks.extend((b"\r\n", value, b"\r\n"))
        chunks.append(f"--{boundary}--\r\n".encode())
        response = self._request(
            "/upload/image",
            data=b"".join(chunks),
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        try:
            uploaded = json.loads(response)
            name = uploaded["name"]
            folder = uploaded.get("subfolder", "")
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            raise ProviderError("ComfyUI returned invalid reference-upload metadata") from error
        if not isinstance(name, str) or not name or not isinstance(folder, str):
            raise ProviderError("ComfyUI returned invalid reference-upload metadata")
        return f"{folder}/{name}" if folder else name

    def _call(self, request: GenerationRequest) -> GenerationResult:
        try:
            workflow_bytes = self.workflow.read_bytes()
            workflow_hash = hashlib.sha256(workflow_bytes).hexdigest()
            workflow = json.loads(workflow_bytes)
        except (OSError, json.JSONDecodeError) as error:
            raise ProviderError(f"Cannot read ComfyUI workflow: {error}") from error
        if not isinstance(workflow, dict):
            raise ProviderError("ComfyUI workflow must be a JSON object")
        extra: dict = {}
        if self.manifest is not None:
            try:
                manifest = model_manifest.load_manifest(self.manifest)
            except ValueError as error:
                raise ProviderError(str(error), retryable=False) from error
            problems = model_manifest.check_workflow(workflow, self.workflow, manifest)
            if self.models_dir is not None and not problems:
                problems = model_manifest.verify_model_files(workflow, manifest, self.models_dir)
            if problems:
                raise ProviderError(
                    "model manifest check failed: " + "; ".join(problems), retryable=False
                )
            extra = model_manifest.provenance(workflow, self.workflow, manifest)

        def strings(value):
            if isinstance(value, dict):
                for item in value.values():
                    yield from strings(item)
            elif isinstance(value, list):
                for item in value:
                    yield from strings(item)
            elif isinstance(value, str):
                yield value

        workflow_strings = tuple(strings(workflow))
        if not any("__PROMPT__" in value for value in workflow_strings):
            raise ProviderError("workflow must contain the __PROMPT__ placeholder")
        for placeholder in ("__SEED__", "__WIDTH__", "__HEIGHT__"):
            if not any(value == placeholder for value in workflow_strings):
                raise ProviderError(f"workflow must contain the {placeholder} placeholder")
        width, height = _check_comfyui_size(request.size)
        reference_ids = {
            int(match)
            for value in workflow_strings
            for match in re.findall(r"__REFERENCE_(\d+)__", value)
        }
        expected_ids = set(range(1, len(request.references) + 1))
        if reference_ids != expected_ids:
            if request.references:
                raise ProviderError(
                    "workflow must use every supplied reference through consecutive "
                    "__REFERENCE_1__...__REFERENCE_N__ placeholders"
                )
            if reference_ids:
                raise ProviderError(
                    "workflow has reference placeholders but no reference images were supplied"
                )
        if len(request.references) > self.spec.capabilities.reference_images:
            raise ProviderError("too many ComfyUI reference images")
        seed = request.seed if request.seed is not None else int(uuid.uuid4().int % 2**31)
        reference_names = [
            self._upload_reference(path, f"gardening/{uuid.uuid4().hex}")
            for path in request.references
        ]

        def substitute(value):
            if isinstance(value, dict):
                return {key: substitute(item) for key, item in value.items()}
            if isinstance(value, list):
                return [substitute(item) for item in value]
            if value == "__SEED__":
                return seed
            if value == "__WIDTH__":
                return width
            if value == "__HEIGHT__":
                return height
            if isinstance(value, str):
                value = value.replace("__PROMPT__", request.prompt)
                for index, name in enumerate(reference_names, start=1):
                    value = value.replace(f"__REFERENCE_{index}__", name)
            return value

        workflow = substitute(workflow)
        prompt_id = json.loads(self._request("/prompt", {"prompt": workflow}))["prompt_id"]
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            history = json.loads(self._request(f"/history/{prompt_id}"))
            if prompt_id in history:
                for node in history[prompt_id].get("outputs", {}).values():
                    for image in node.get("images", []):
                        query = urllib.parse.urlencode(
                            {k: image[k] for k in ("filename", "subfolder", "type") if k in image}
                        )
                        return GenerationResult(
                            self._request(f"/view?{query}"),
                            "comfyui",
                            "workflow",
                            {
                                "workflow": self.workflow.name,
                                "workflow_sha256": workflow_hash,
                                "seed": seed,
                                "prompt_id": prompt_id,
                                **extra,
                            },
                        )
                raise ProviderError("ComfyUI finished without an output image")
            time.sleep(2)
        raise ProviderError("ComfyUI timed out", retryable=False)


def adapter_for(provider: str, model: str, **options: Any) -> Adapter:
    if provider == "openai":
        return OpenAIAdapter(model, options.get("client"))
    if provider == "gemini":
        return GeminiAdapter(model, options.get("client"))
    if provider == "comfyui":
        return ComfyUIAdapter(
            Path(options["workflow"]),
            options.get("server", "http://127.0.0.1:8188"),
            manifest=options.get("manifest"),
            models_dir=options.get("models_dir"),
        )
    raise ProviderError(f"Unknown provider {provider!r}; expected openai, gemini or comfyui")


def recommended(provider: str) -> str:
    """Documented-capability default; not a measured quality ranking (see the pilot report)."""
    return {
        "openai": "gpt-image-2.5-sunburst",
        "gemini": "gemini-3-pro-image",
        "comfyui": "workflow",
    }[provider]


def default_size(provider: str, model: str) -> str:
    if provider in ("openai", "comfyui"):
        return "1536x2304"
    return "2K" if "2K" in spec_for(provider, model).capabilities.portrait_sizes else "1K"
