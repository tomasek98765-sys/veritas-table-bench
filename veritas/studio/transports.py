"""Explicit chat transports. No service lookup, key discovery, redirects or retries."""

from __future__ import annotations

from hashlib import sha256
import http.client
from importlib.metadata import version
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

from .contracts import Invalid, check, text
from .sessions import MAX_REPLY, completion, validate_settings

PORTS = {"ollama": 11434, "lm-studio": 1234}
ENDPOINTS = {"ollama": "/api/chat", "lm-studio": "/v1/chat/completions"}
MAX_WIRE = 1024*1024
HOST = re.compile(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?")
PATH = re.compile(r"/[a-zA-Z0-9._~/-]{1,2048}")


def _seconds(start):
    return min(2147483647, max(0, int((time.monotonic()-start)*1000)))


def _unique(items):
    result = dict(items)
    check(len(items) == len(result), "duplicate response field")
    return result


def _wire(raw, engine, elapsed):
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    check(type(value) is dict and value.get("error") is None, "malformed transport response")
    actual = value.get("model")
    if actual is not None:
        text(actual, "reported model")
    if engine == "ollama":
        check(value.get("done") is True, "incomplete streaming response")
        message = value.get("message")
        reason = value.get("done_reason", "stop")
        prompt_count, token_count = value.get("prompt_eval_count"), value.get("eval_count")
    else:
        choices = value.get("choices")
        check(type(choices) is list and len(choices) == 1 and type(choices[0]) is dict, "expected one reply")
        message = choices[0].get("message")
        reason = choices[0].get("finish_reason")
        usage = value.get("usage")
        usage = usage if type(usage) is dict else {}
        prompt_count, token_count = usage.get("prompt_tokens"), usage.get("completion_tokens")
    check(type(message) is dict and message.get("role") == "assistant", "expected an assistant response")
    content = message.get("content")
    if message.get("refusal") or reason == "content_filter":
        reason = "refusal"
        if content is None:
            content = message.get("refusal") or ""
    # Some servers return a visible answer and a separate native operation with
    # a normal stop marker. The text protocol cannot account for this operation.
    native = message.get("tool_calls")
    if (actual is None or reason in ("tool_calls", "function_call")
            or (native is not None and native != []) or message.get("function_call") is not None):
        reason = "protocol"
    if type(content) is not str:
        return completion(None, actual, finish="protocol", elapsed_ms=elapsed)
    if len(content.encode()) > MAX_REPLY:
        return completion(None, actual, finish="oversize", elapsed_ms=elapsed)
    if reason not in ("stop", "length", "refusal"):
        reason = "protocol"
    return completion(content, actual, finish=reason, prompt_tokens=prompt_count,
                      completion_tokens=token_count, elapsed_ms=elapsed)


def payload(messages, cfg, seed):
    data = {"messages": messages, "stream": False, "model": cfg["model"]}
    temperature = float(cfg["temperature"])
    if cfg["engine"] == "ollama":
        data["options"] = dict(temperature=temperature, seed=seed, num_predict=cfg["max_tokens"])
        if cfg["json_mode"]:
            data["format"] = "json"
    else:
        data.update(max_tokens=cfg["max_tokens"], seed=seed, temperature=temperature, n=1)
        if cfg["json_mode"]:
            data["response_format"] = {"type": "json_object"}
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


class HTTPChat:
    """A trusted local server can itself forward data. Select only servers you control."""

    def __init__(self, engine, *, port=None, timeout=120, endpoint=None, approve_host=None, token=None):
        check(type(timeout) is int and 1 <= timeout <= 600, "timeout must be 1–600 seconds")
        check(engine in ("ollama", "lm-studio", "custom"), "unsupported HTTP adapter")
        self.timeout, self.engine, self._token = timeout, engine, None
        if engine in PORTS:
            check(endpoint is None and approve_host is None and token is None, "local adapters use loopback only")
            self.port = PORTS[engine] if port is None else port
            self.host, self.path = "127.0.0.1", ENDPOINTS[engine]
        else:
            check(port is None and type(endpoint) is str and type(approve_host) is str and
                  endpoint.isascii() and len(endpoint) <= 2350 and not any(ord(c) <= 32 for c in endpoint),
                  "supply an approved HTTPS endpoint and matching hostname")
            target = urlsplit(endpoint)
            check(target.scheme == "https" and target.hostname and HOST.fullmatch(target.hostname) and
                  target.hostname == approve_host and target.username is None and target.password is None and
                  target.query == target.fragment == "" and PATH.fullmatch(target.path) and
                  ".." not in target.path.split("/") and not target.path.startswith("//"),
                  "use an approved HTTPS host and path without embedded credentials or query")
            self.host, self.port, self.path = target.hostname, 443 if target.port is None else target.port, target.path
            if token is not None:
                check(type(token) is str and re.fullmatch(r"[\x21-\x7e]{1,4096}", token), "invalid API credential")
                self._token = token
        check(type(self.port) is int and 1 <= self.port <= 65535, "invalid port")

    def __call__(self, messages, cfg, seed):
        validate_settings(cfg)
        check(cfg["engine"] == self.engine, "provider differs from recorded settings")
        request = payload(messages, cfg, seed)
        check(len(request) <= MAX_WIRE, "request too large")
        start = time.monotonic()
        client = http.client.HTTPSConnection if self.engine == "custom" else http.client.HTTPConnection
        conn = client(self.host, self.port, timeout=self.timeout)
        headers = {"Content-Type": "application/json", "Accept": "application/json", "Connection": "close"}
        if self._token:
            headers["Authorization"] = "Bearer " + self._token
        try:
            conn.request("POST", self.path, body=request, headers=headers)
            response = conn.getresponse()
            if response.status != 200:
                return completion(None, None, finish="server", elapsed_ms=_seconds(start))
            raw = response.read(MAX_WIRE+1)
            if len(raw) > MAX_WIRE:
                return completion(None, None, finish="oversize", elapsed_ms=_seconds(start))
            return _wire(raw, self.engine, _seconds(start))
        except TimeoutError:
            reason = "timeout"
        except (OSError, http.client.HTTPException):
            reason = "connection"
        except (ValueError, RecursionError, UnicodeError):
            reason = "protocol"
        finally:
            conn.close()
        return completion(None, None, finish=reason, elapsed_ms=_seconds(start))


def sha256_file(path):
    check(not path.is_symlink() and path.is_file(), "expected a local weights file")
    digest = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def chatml(llm, messages):
    """Treat role delimiters as special tokens only outside user-controlled text."""
    def tokens(data, special=False):
        return llm.tokenize(data, add_bos=False, special=special)
    start_bytes, end_bytes = b"<|im_start|>", b"<|im_end|>"
    start, end = tokens(start_bytes, True), tokens(end_bytes, True)
    check(len(start) == len(end) == 1 and start != end, "expected ChatML model")
    ids, expected = [], bytearray()
    for message in messages:
        role = message["role"]
        check(role in ("system", "assistant", "user"), "invalid chat role")
        payload_bytes = message["content"].encode("utf-8")
        content = tokens(payload_bytes)
        check(not {start[0], end[0]}.intersection(content), "unexpected role marker")
        ids += start + tokens(role.encode()+b"\n") + content + end + tokens(b"\n")
        expected.extend(start_bytes + role.encode()+b"\n" + payload_bytes + end_bytes + b"\n")
    ids += start + tokens(b"assistant\n")
    expected.extend(start_bytes + b"assistant\n")
    check(llm.detokenize(ids, special=True) == bytes(expected), "tokenizer changed the frame")
    return ids


class GGUFChat:
    """Optional CPU adapter for an already present, pinned ChatML GGUF."""

    def __init__(self, path, *, sha256_pin, threads=3, context=4096):
        path = Path(path)
        check(type(threads) is int and 1 <= threads <= 128 and type(context) is int and
              512 <= context <= 65536, "bad local CPU settings")
        check(sha256_file(path) == sha256_pin, "GGUF checksum mismatch")
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise Invalid("llama-cpp-python must be installed locally") from exc
        self.model = path.name
        self.context, self.threads = context, threads
        self.revision = "sha256=" + sha256_pin
        self.runtime = self.runtime_name(threads, context)
        self._llm = Llama(model_path=str(path), n_gpu_layers=0, n_ctx=context, n_batch=256, n_ubatch=256,
                          n_threads=threads, n_threads_batch=threads, seed=19, verbose=False)

    @staticmethod
    def runtime_name(threads=3, context=4096):
        return (f"llama-cpp-python/{version('llama-cpp-python')} cpu chatml-v1 "
                f"threads={threads} ctx={context} batch=256")

    def __enter__(self):
        return self

    def close(self):
        if self._llm is not None:
            self._llm.close()
            self._llm = None

    def __exit__(self, *_):
        self.close()

    def __call__(self, messages, cfg, seed):
        validate_settings(cfg)
        check(self._llm is not None and cfg["engine"] == "llama-cpp" and cfg["model"] == self.model and
              cfg["revision"] == self.revision and cfg["runtime"] == self.runtime,
              "model or runtime differs from configuration")
        start = time.monotonic()
        model = self._llm
        prompt = chatml(model, messages)
        if len(prompt)+cfg["max_tokens"] > self.context:
            return completion(None, self.model, finish="context", prompt_tokens=len(prompt),
                              elapsed_ms=_seconds(start))
        grammar = None
        if cfg["json_mode"]:
            from llama_cpp import LlamaGrammar
            grammar = LlamaGrammar.from_json_schema('{"type":"object"}', verbose=False)
        model.reset()
        out = model.create_completion(prompt=prompt, max_tokens=cfg["max_tokens"],
                                      temperature=float(cfg["temperature"]), top_p=1.0, top_k=0, min_p=0.0,
                                      repeat_penalty=1.0, seed=seed, stop=[], echo=False, stream=False,
                                      grammar=grammar)
        choice, = out["choices"]
        usage = out["usage"]
        return completion(choice["text"], self.model, finish=choice["finish_reason"],
                          prompt_tokens=usage["prompt_tokens"], completion_tokens=usage["completion_tokens"],
                          elapsed_ms=_seconds(start))
