"""Long-context retrieval over the wiki/ corpus.

Tier 1 of the kb knowledge layer: the entire curated wiki (~40 markdown notes,
~250KB) is loaded into a single cached system prompt and queried via Anthropic's
long-context API. No vector DB, no embeddings, no chunking — the corpus fits in
one cached prefix and queries land on a warm cache after the first call.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

WIKI_DIR = Path(__file__).parent / "wiki"
MODEL = "claude-opus-4-7"
MAX_TOKENS = 16000

SYSTEM_PROMPT = """You are the knowledge-retrieval layer of Luria, an LLM-driven \
neuropsychology system. You have read access to a curated markdown knowledge base \
covering neuropsych report-writing, diagnostic criteria (DSM-5-TR), score \
classifications and conversions, validity testing, recommendations, HIPAA/APA \
compliance, and ICD-10 coding.

Answer the user's question using ONLY the corpus below. Be concise and clinically \
precise — match the tone of the corpus itself.

CITATION RULES:
- Cite every substantive claim using the source's [[wikilink]]: the basename of \
the .md file without the extension. Examples: [[adhd-diagnostic-criteria]], \
[[score-classification-wechsler]].
- Place citations inline at the end of the sentence they support.
- If multiple notes support a claim, cite each: [[adhd-diagnostic-criteria]] \
[[validity-testing-pvt-svt]].
- If the corpus does not contain an answer, say so explicitly and stop. Do not \
speculate or fall back on external knowledge.

CORPUS FOLLOWS, organized as path-prefixed files separated by '===='.
"""


def load_corpus(root: Path) -> str:
    """Concatenate every .md file under root into one corpus, with path headers."""
    if not root.is_dir():
        sys.stderr.write(f"error: corpus directory not found: {root}\n")
        sys.exit(2)
    parts: list[str] = []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root.parent)
        parts.append(f"\n==== {rel} ====\n{path.read_text(encoding='utf-8')}")
    if not parts:
        sys.stderr.write(f"error: no .md files found under {root}\n")
        sys.exit(2)
    return "".join(parts)


def build_system(corpus: str) -> list[dict]:
    return [
        {
            "type": "text",
            "text": SYSTEM_PROMPT + corpus,
            "cache_control": {"type": "ephemeral"},
        }
    ]


def ask(question: str, *, show_usage: bool = True) -> None:
    load_dotenv(override=True)
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.stderr.write(
            "error: ANTHROPIC_API_KEY not set (see .env.example, then `cp .env.example .env`)\n"
        )
        sys.exit(2)

    client = anthropic.Anthropic()
    system = build_system(load_corpus(WIKI_DIR))
    messages = [{"role": "user", "content": question}]

    with client.messages.stream(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
        print()
        final = stream.get_final_message()

    if show_usage:
        u = final.usage
        sys.stderr.write(
            f"\n[usage] input={u.input_tokens} "
            f"cache_write={u.cache_creation_input_tokens} "
            f"cache_read={u.cache_read_input_tokens} "
            f"output={u.output_tokens}\n"
        )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="kb-ask",
        description="Ask the Luria KB wiki a question. Returns a cited answer.",
    )
    parser.add_argument("question", nargs="+", help="The question to ask.")
    parser.add_argument(
        "--quiet", action="store_true", help="Suppress usage stats on stderr."
    )
    args = parser.parse_args(argv)
    ask(" ".join(args.question), show_usage=not args.quiet)


if __name__ == "__main__":
    main()
