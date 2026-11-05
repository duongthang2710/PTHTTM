"""Short uncached neural generation verifies real token streaming, not mocks."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from diabetes_lab.agents.language import LanguageClient
from diabetes_lab.settings import OUT, save_json

client = LanguageClient("transformers", cache=False)
previews = []
text = client.complete(
    "Answer in one short sentence.", "Hello.", max_tokens=20, on_text=previews.append
)
assert text.strip() and previews and client.usage["output_tokens"] > 0
save_json(
    OUT / "live_stream_verification.json",
    dict(response=text, preview_events=len(previews), usage=client.usage),
)
print(
    "Verified uncached local LLM generation:",
    len(previews),
    "preview events,",
    client.usage["output_tokens"],
    "output tokens",
)
