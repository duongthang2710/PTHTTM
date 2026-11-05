import hashlib
import json
import os
import re
import time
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


def status():
    return {
        "language_downloaded": (MODELS / "language/config.json").exists(),
        "embedding_downloaded": (MODELS / "embedding/config.json").exists(),
        "trained": (OUT / "ml/registry.json").exists(),
        "graph_built": (OUT / "knowledge/graph.json").exists(),
        "note": "Use backend=offline only for deterministic regression tests; live uses transformers or Ollama",
    }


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

    def complete(self, system, user, max_tokens=180, on_text=None):
        if self.backend == "offline":
            raise RuntimeError("Offline mode does not generate LLM responses")
        key = hashlib.sha256(
            json.dumps(
                [
                    self.backend,
                    os.getenv("HF_LLM_MODEL", DEFAULT_LLM),
                    system,
                    user,
                    max_tokens,
                ],
                ensure_ascii=False,
            ).encode()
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
                payload = json.dumps(
                    dict(
                        model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
                        stream=False,
                        messages=[
                            dict(role="system", content=system),
                            dict(role="user", content=user),
                        ],
                        options=dict(
                            temperature=0, num_predict=max_tokens, num_ctx=4096
                        ),
                    )
                ).encode()
                req = urllib.request.Request(
                    os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434") + "/api/chat",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=120) as response:
                    result = json.load(response)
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
        text = self.complete(
            system + " Return only a JSON object, no markdown.",
            json.dumps(payload, ensure_ascii=False, default=str),
            max_tokens,
        )
        match = re.search(r"\{.*\}", text, re.S)
        value = json.loads(match.group() if match else text)
        if not isinstance(value, dict):
            raise ValueError("Expected JSON object")
        return schema.model_validate(value).model_dump() if schema else value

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
