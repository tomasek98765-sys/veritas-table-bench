"""Opt-in loopback transport for already installed Ollama and LM Studio models.

No URLs from input, proxy discovery, redirects, API keys, model downloads,
tools, streaming or retries. The local service itself must be trusted.
"""
from __future__ import annotations

from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException
import re

from veritas.protocol import digest, encoded, object_from

PORTS = {"ollama": 11434, "lm-studio": 1234}
LIMIT = 2 * 1024 * 1024
MAX_REPLY = 64 * 1024


def response_schema():
    """Only the answer format. Never include a selector, ID, row or expected answer."""
    def optional_text():
        return {"anyOf": [{"type": "string"}, {"type": "null"}]}

    properties = {
        "id": {"type": "string"},
        "status": {"type": "string", "enum": ["answer", "conflict", "unknown", "abstain"]},
        "value": optional_text(), "unit": optional_text(),
        "citations": {"type": "array", "items": {"type": "string"}},
    }
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


SCHEMA_PIN = digest(encoded(response_schema()))


class LocalError(ValueError):
    """Fixed diagnostics only. Model responses and server messages are private."""


def _local(spec: dict) -> bool:
    markers = ("remote_host", "remote_model", "is_remote", "remote", "cloud", "is_cloud",
               "remoteHost", "remoteModel", "deviceIdentifier", "device_identifier", "remote_device",
               "isRemote", "isCloud", "remoteDevice", "remoteDeviceIdentifier")
    return type(spec) is dict and not any(spec.get(key) for key in markers)


def _one(items, key, value):
    if type(items) is not list:
        raise LocalError("The local server did not provide a model list.")
    exact = [x for x in items if type(x) is dict and x.get(key) == value]
    if len(exact) != 1 or not _local(exact[0]):
        raise LocalError("Choose one installed local model by its exact ID. Remote models are unsupported.")
    return exact[0]


@dataclass(frozen=True)
class Endpoint:
    engine: str
    model: str
    port: int
    timeout: int = 180
    tokens: int = 512
    structured: bool = False

    def __post_init__(self):
        if (type(self.structured) is not bool or self.engine not in PORTS
                or type(self.port) is not int or not 1 <= self.port <= 65535
                or type(self.timeout) is not int or not 1 <= self.timeout <= 3600
                or type(self.tokens) is not int or not 1 <= self.tokens <= 4096):
            raise LocalError("Check the engine, port (1-65535), timeout (1-3600 s) and token budget (1-4096).")
        if (type(self.model) is not str or not self.model or not self.model.isprintable()
                or self.model.strip() != self.model or len(self.model) > 256 or "://" in self.model
                or re.search(r"(^|[:/@._-])cloud($|[:/@._-])", self.model, re.IGNORECASE)):
            raise LocalError("Specify a local model ID, without a URL or cloud tag.")

    def _json(self, path, body=None):
        # http.client connects directly. Never follow a server-supplied location.
        conn = HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        try:
            conn.request("GET" if body is None else "POST", path,
                         body=None if body is None else encoded(body),
                         headers={"Content-Type": "application/json", "Accept": "application/json",
                                  "Connection": "close"})
            resp = conn.getresponse()
            if resp.status != 200 or resp.getheader("Content-Encoding", "identity") != "identity":
                raise LocalError("Unexpected local response. Check the server and model settings.")
            data = resp.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise LocalError("The local response exceeds 2 MiB.")
            return object_from(data.decode(), "local response")
        finally:
            conn.close()

    def identify(self):
        """Check model availability before any prompt leaves the process."""
        model = self.model
        try:
            if self.engine == "ollama":
                tags = self._json("/api/tags").get("models")
                if ":" not in model.split("/")[-1]:
                    model += ":latest"
                item = _one(tags, "name", model)
                info = self._json("/api/show", {"model": model})
                if not all(_local(obj) for obj in (info, info.get("details") or {}, item.get("details") or {})):
                    raise LocalError("Select a local model without a remote backend.")
                pin = item.get("digest")
                if type(pin) is not str or not re.fullmatch(r"(sha256:)?[0-9a-f]{64}", pin):
                    raise LocalError("The server did not provide an Ollama model digest.")
                revision = pin.removeprefix("sha256:")
                version = self._json("/api/version").get("version")
                if type(version) is not str or not re.fullmatch(r"[a-zA-Z0-9.+_-]{1,80}", version):
                    raise LocalError("Missing or invalid Ollama version.")
            else:
                item = _one(self._json("/v1/models").get("data"), "id", model)
                installed = self._json("/api/v1/models").get("models")
                if type(installed) is not list:
                    raise LocalError("Use the LM Studio 0.4+ local server with its native model list.")
                matches = [m for m in installed if type(m) is dict and (
                    m.get("key") == model or any(
                        type(instance) is dict and instance.get("id") == model
                        for instance in m.get("loaded_instances", [])))]
                if (len(matches) != 1 or not _local(matches[0]) or matches[0].get("type") != "llm"
                        or type(matches[0].get("size_bytes")) is not int or matches[0]["size_bytes"] <= 0):
                    raise LocalError("Choose a single installed local LLM. Turn off LM Link for this test.")
                instances = matches[0].get("loaded_instances", [])
                if type(instances) is not list or any(not _local(obj) for obj in instances):
                    raise LocalError("Use a local instance and turn off LM Link.")
                item["details"] = {key: matches[0].get(key) for key in
                                   ("key", "publisher", "format", "size_bytes", "architecture",
                                    "quantization", "selected_variant")}
                # The OpenAI-compatible listing usually provides no weight digest.
                # Pin the advertised identity and never claim it verifies the file.
                revision = None
                version = None
            identity = {k: item[k] for k in ("id", "name", "model", "digest", "owned_by", "object", "details")
                        if k in item}
            settings = dict(engine=self.engine, model=model, port=self.port, timeout=self.timeout,
                            max_tokens=self.tokens, temperature=0, seed=1701, model_sha256=revision,
                            server_version=version, identity_sha256=digest(encoded(identity)))
            if self.structured:
                settings["response_schema_sha256"] = SCHEMA_PIN
            return settings
        except LocalError:
            raise
        except (HTTPException, ValueError, OSError, TypeError, RecursionError, AttributeError) as exc:
            raise LocalError("Cannot verify the local model. Start the server on 127.0.0.1 and check its port.") from exc

    def call(self, prompt):
        msg = dict(model=self.model, stream=False, messages=[dict(role="user", content=prompt)])
        try:
            if self.engine == "ollama":
                msg["options"] = dict(temperature=0, seed=1701, num_predict=self.tokens)
                if self.structured:
                    msg["format"] = response_schema()
                response = self._json("/api/chat", msg)
                if response.get("done") is not True:
                    raise LocalError("Incomplete Ollama response.")
                reply = response["message"]
                finish = response.get("done_reason")
            else:
                msg.update(temperature=0, seed=1701, max_tokens=self.tokens)
                if self.structured:
                    spec = dict(name="veritas_answer", strict=True, schema=response_schema())
                    msg["response_format"] = dict(type="json_schema", json_schema=spec)
                response = self._json("/v1/chat/completions", msg)
                choices = response["choices"]
                if type(choices) is not list or len(choices) != 1:
                    raise LocalError("A single completion is required.")
                reply = choices[0]["message"]
                finish = choices[0].get("finish_reason")
            expected = {self.model}
            if self.engine == "ollama" and ":" not in self.model.split("/")[-1]:
                expected.add(self.model + ":latest")
            if (response.get("model") not in expected or response.get("error")
                    or reply.get("role") != "assistant" or reply.get("tool_calls")):
                raise LocalError("Unexpected assistant message.")
            if reply.get("refusal") or finish == "content_filter":
                return dict(outcome="refusal", output=None)
            content = reply["content"]
            if type(content) is not str or len(content.encode()) > MAX_REPLY:
                raise LocalError("Invalid assistant content.")
            # Keep even whitespace, malformed JSON and token-limited content unchanged.
            return dict(outcome="response", output=content)
        except TimeoutError:
            return dict(outcome="timeout", output=None)
        except (HTTPException, ValueError, OSError, TypeError, KeyError, AttributeError, RecursionError):
            return dict(outcome="transport_error", output=None)
