import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from functools import lru_cache
from ..settings import MODELS, OUT, folders, save_json, read_json

DEFAULT_LLM = "Qwen/Qwen2.5-0.5B-Instruct"
DEFAULT_EMBED = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def download_models():
    from huggingface_hub import snapshot_download, model_info

    folders()
    manifest = []
    for name, folder, patterns in [
        (
            os.getenv("HF_LLM_MODEL", DEFAULT_LLM),
            "language",
            ["*.json", "*.safetensors", "*.txt", "*.model", "LICENSE*"],
        ),
        (
            os.getenv("EMBED_MODEL", DEFAULT_EMBED),
            "embedding",
            ["*.json", "*.safetensors", "*.txt", "*.model", "1_Pooling/*", "LICENSE*"],
        ),
    ]:
        info = model_info(name)
        path = snapshot_download(
            name, revision=info.sha, local_dir=MODELS / folder, allow_patterns=patterns
        )
        manifest.append(
            dict(
                repository=name,
                revision=info.sha,
                folder=str(path),
                files=[
                    dict(path=str(p.relative_to(path)), bytes=p.stat().st_size)
                    for p in __import__("pathlib").Path(path).rglob("*")
                    if p.is_file() and ".cache" not in str(p)
                ],
            )
        )
        save_json(MODELS / "download_manifest.json", manifest)
    return manifest


def ollama_config():
    host = (os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434").strip().rstrip("/")
    if "://" not in host:
        host = "http://" + host
    if host.endswith("/api"):
        host = host[:-4]
    model = (os.getenv("OLLAMA_MODEL") or "qwen2.5:3b").strip()
    return host, model


def check_ollama():
    """Check server and configured model before starting the agent workflow."""
    host, model = ollama_config()
    try:
        with urllib.request.urlopen(host + "/api/tags", timeout=5) as response:
            result = json.load(response)
    except (OSError, ValueError) as exc:
        raise RuntimeError(
            f"Không kết nối được Ollama tại {host}. Hãy cài/mở Ollama "
            "(hoặc chạy 'ollama serve'), rồi kiểm tra OLLAMA_HOST trong .env."
        ) from exc
    names = {m.get("name") or m.get("model") for m in result.get("models", [])}
    if model not in names and model + ":latest" not in names:
        available = ", ".join(sorted(n for n in names if n)) or "chưa có model nào"
        raise RuntimeError(
            f"Ollama đang chạy nhưng chưa có model '{model}'. "
            f"Chạy 'ollama pull {model}' hoặc sửa OLLAMA_MODEL trong .env "
            f"theo 'ollama list'. Model hiện có: {available}."
        )
    return dict(ready=True, host=host, model=model)


def status(backend=None):
    result = {
        "language_downloaded": (MODELS / "language/config.json").exists(),
        "embedding_downloaded": (MODELS / "embedding/config.json").exists(),
        "trained": (OUT / "ml/registry.json").exists(),
        "graph_built": (OUT / "knowledge/graph.json").exists(),
        "note": "Use backend=offline only for deterministic regression tests; live uses transformers or Ollama",
    }
    if backend == "ollama":
        try:
            result["ollama"] = check_ollama()
        except RuntimeError as exc:
            host, model = ollama_config()
            result["ollama"] = dict(ready=False, host=host, model=model, error=str(exc))
    return result


@lru_cache(maxsize=1)
def local_model():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM

    torch.set_num_threads(int(os.getenv("CPU_THREADS", "4")))
    location = str(MODELS / "language")
    tokenizer = AutoTokenizer.from_pretrained(location, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        location, local_files_only=True, dtype=torch.float32
    )
    model.eval()
    return tokenizer, model


class LanguageClient:
    def __init__(self, backend=None, cache=True):
        self.backend = backend or os.getenv("LLM_BACKEND", "transformers")
        if self.backend not in {"transformers", "ollama", "offline"}:
            raise ValueError("Backend không hợp lệ")
        self.cache = cache
        self.usage = dict(
            calls=0,
            input_tokens=0,
            output_tokens=0,
            seconds=0.0,
            cache_hits=0,
            errors=0,
        )
        self.events = []

    def complete(
        self, system, user, max_tokens=180, on_text=None, *, response_format=None
    ):
        if self.backend == "offline":
            raise RuntimeError("Offline mode does not generate LLM responses")
        cache_input = [
            self.backend,
            ollama_config()
            if self.backend == "ollama"
            else os.getenv("HF_LLM_MODEL", DEFAULT_LLM),
            system,
            user,
            max_tokens,
        ]
        if response_format is not None:
            cache_input.append(response_format)
        key = hashlib.sha256(
            json.dumps(cache_input, ensure_ascii=False).encode()
        ).hexdigest()
        path = OUT / f"llm_cache/{key}.json"
        if self.cache and path.exists():
            self.usage["cache_hits"] += 1
            cached = read_json(path)["text"]
            if on_text:
                on_text(cached)
            return cached
        start = time.perf_counter()
        self.usage["calls"] += 1
        try:
            if self.backend == "transformers":
                import torch

                tokenizer, model = local_model()
                messages = [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ]
                text = tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
                encoded = tokenizer(
                    text, return_tensors="pt", truncation=True, max_length=2800
                )
                generation = dict(
                    **encoded,
                    max_new_tokens=max_tokens,
                    do_sample=False,
                    pad_token_id=tokenizer.eos_token_id,
                )
                if on_text:
                    from threading import Thread
                    from transformers import TextIteratorStreamer

                    streamer = TextIteratorStreamer(
                        tokenizer,
                        skip_prompt=True,
                        skip_special_tokens=True,
                        timeout=120,
                    )
                    box = {}

                    def produce():
                        try:
                            with torch.inference_mode():
                                box["ids"] = model.generate(
                                    **generation, streamer=streamer
                                )
                        except Exception as exc:
                            box["error"] = exc
                            streamer.end()

                    worker = Thread(target=produce, daemon=True)
                    worker.start()
                    preview = ""
                    for chunk in streamer:
                        preview += chunk
                        on_text(preview)
                    worker.join()
                    if "error" in box:
                        raise box["error"]
                    ids = box["ids"]
                else:
                    with torch.inference_mode():
                        ids = model.generate(**generation)
                length = encoded["input_ids"].shape[1]
                output = tokenizer.decode(ids[0, length:], skip_special_tokens=True)
                counts = (length, ids.shape[1] - length)
            else:
                host, model_name = ollama_config()
                body = dict(
                    model=model_name,
                    stream=False,
                    messages=[
                        dict(role="system", content=system),
                        dict(role="user", content=user),
                    ],
                    options=dict(temperature=0, num_predict=max_tokens, num_ctx=4096),
                )
                if response_format is not None:
                    body["format"] = response_format
                payload = json.dumps(body).encode()
                req = urllib.request.Request(
                    host + "/api/chat",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                )
                try:
                    with urllib.request.urlopen(
                        req, timeout=float(os.getenv("OLLAMA_TIMEOUT", "300"))
                    ) as response:
                        result = json.load(response)
                except urllib.error.HTTPError as exc:
                    detail = exc.read().decode("utf-8", errors="replace")[:1000]
                    raise RuntimeError(
                        f"Ollama HTTP {exc.code} (model {model_name}): {detail}"
                    ) from exc
                except OSError as exc:
                    raise RuntimeError(
                        f"Ollama không phản hồi tại {host} (model {model_name}). "
                        "Kiểm tra dịch vụ, model và OLLAMA_TIMEOUT trong .env."
                    ) from exc
                output = result["message"]["content"]
                counts = (
                    result.get("prompt_eval_count", 0),
                    result.get("eval_count", 0),
                )
                if on_text:
                    on_text(output)
            self.usage["input_tokens"] += int(counts[0])
            self.usage["output_tokens"] += int(counts[1])
            if self.cache:
                save_json(
                    path,
                    dict(
                        text=output,
                        backend=self.backend,
                        input_tokens=int(counts[0]),
                        output_tokens=int(counts[1]),
                    ),
                )
            return output
        except Exception:
            self.usage["errors"] += 1
            raise
        finally:
            self.usage["seconds"] += time.perf_counter() - start

    def structured(self, system, payload, schema=None, max_tokens=160):
        prompt = system + " Return only a JSON object, no markdown."
        response_format = schema.model_json_schema() if schema else "json"
        if schema:
            prompt += " Follow this JSON schema exactly: " + json.dumps(response_format)
        for attempt in range(2):
            text = self.complete(
                prompt,
                json.dumps(payload, ensure_ascii=False, default=str),
                max_tokens,
                response_format=response_format if self.backend == "ollama" else None,
            )
            try:
                match = re.search(r"\{.*\}", text, re.S)
                value = json.loads(match.group() if match else text)
                if not isinstance(value, dict):
                    raise ValueError("Expected JSON object")
                return schema.model_validate(value).model_dump() if schema else value
            except ValueError as exc:
                if attempt:
                    raise
                if isinstance(exc, json.JSONDecodeError) and not text.rstrip().endswith(
                    "}"
                ):
                    # A truncated verdict needs enough room to close the JSON on retry.
                    # Do not accept a partial decision or retry without validation.
                    max_tokens = max(max_tokens, min(2 * max_tokens, 320))
                    prompt += (
                        " Keep reason to one short sentence. Finish the JSON object."
                    )
                prompt += (
                    " Your previous response failed validation. Return a corrected JSON object. "
                    "Use exactly one allowed enum value; never combine alternatives. "
                    + str(exc)[:400]
                )

    def tools(self, system, payload, registry, max_steps=3):
        """JSON tool protocol works with both local Transformers and Ollama.

        Every function is registered explicitly; unknown names/arguments return a tool error.
        No generated Python or Cypher is ever executed.
        """
        context = {
            "request": payload,
            "tools": {k: v["description"] for k, v in registry.items()},
            "observations": [],
        }
        for _ in range(max_steps):
            try:
                choice = self.structured(
                    system
                    + ' Choose one tool using {"tool":"name","arguments":{...}}, or {"done":true}.',
                    context,
                )
            except (ValueError, TypeError) as exc:
                self.usage["schema_errors"] = self.usage.get("schema_errors", 0) + 1
                event = dict(
                    tool="protocol_error",
                    arguments={},
                    result={
                        "error": type(exc).__name__,
                        "instruction": "Return a valid JSON tool object.",
                    },
                )
                self.events.append(event)
                context["observations"].append(event)
                continue
            if choice.get("done"):
                break
            name = choice.get("tool")
            arguments = choice.get("arguments", {})
            if not isinstance(arguments, dict):
                arguments = {}
            try:
                result = (
                    registry[name]["call"](**arguments)
                    if name in registry
                    else {"error": "unknown tool"}
                )
            except Exception as exc:
                result = {"error": str(exc)}
            event = dict(tool=name, arguments=arguments, result=result)
            self.events.append(event)
            context["observations"].append(event)
        return context["observations"]
