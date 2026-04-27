# Luria KB

The **knowledge layer** of [Luria](https://github.com/brainworkup) — an LLM-driven neuropsychology system. `kb` is where Luria's agents look up clinical reference material, diagnostic criteria, scoring guidance, and report-writing standards before they reason or write. It is *not* the reasoning layer (that is Luria proper) and it is *not* the writing-style layer (that is [`voice/soul`](../voice/soul)).

## Architecture: a two-tier KB

```mermaid
flowchart LR
    subgraph Luria["Luria agents (host)"]
        A1[Diagnosis agent]
        A2[Recommendations agent]
        A3[Report-writing agent]
    end

    subgraph KB["kb (this repo)"]
        W["wiki/<br/>curated markdown KB<br/>~40 notes, [[wikilinks]]"]
        S["store/<br/>specialized sub-corpora"]
    end

    subgraph S2["store/ sub-corpora"]
        ST["typst/<br/>Typst docs"]
        SQ["quarto/<br/>Quarto docs"]
        SR["shared_references/<br/>clinical content<br/>(legacy, restructuring)"]
    end

    A1 -->|"ask --corpus wiki"| W
    A2 -->|"ask --corpus wiki"| W
    A3 -->|"ask --corpus typst"| ST
    A3 -->|"ask --corpus quarto"| SQ
    W -.->|cited spans| A1
    W -.->|cited spans| A2

    S --- S2
```

**Tier 1 — `wiki/` (the curated wiki).**
A small, hand-authored Obsidian-style markdown KB covering the things every neuropsych report touches: diagnostic criteria (DSM-5-TR), score classifications (Wechsler, Heaton), validity testing, recommendations writing, HIPAA/APA compliance, ICD-10 coding, base rates, RCI, and so on. ~40 notes total, organized as 9 *topic pillars* + 31 *concept notes*, all cross-linked with `[[wikilinks]]`. See [`wiki/_index.md`](wiki/_index.md) for the table of contents.

This tier is queried on **every** report — it supplies the ~10–15 % of every draft that needs to be evidence-grounded (diagnoses, recommendations, validity language). Retrieval is **long-context with prompt caching**, not embeddings: the whole corpus (~250 KB) fits in a single cached system prompt, queries land on a warm cache, and citations come back as exact quoted spans from the source notes.

**Tier 2 — `store/` (specialized sub-corpora).**
Purpose-specific stores used *sporadically* by the agent that needs them.

| Path | Purpose | Status |
| --- | --- | --- |
| [`store/typst/`](store/typst) | Vendored [Typst](https://typst.app/docs/) docs — referenced when generating Typst report templates. | vendored repo |
| [`store/quarto/`](store/quarto) | Vendored [Quarto](https://quarto.org/docs/reference/) docs — referenced when generating R/Quarto report pipelines. | vendored repo |
| [`store/shared_references/`](store/shared_references) | Clinical reference content: `assessments/`, `clinical_resources/`, `recommendations/`, `research_articles/`, `reports/`, plus a working R-based RAG pipeline (Ragnar/Shiny chat apps). Contains the embedded sub-corpus `autism-rag/` and (temporarily) `pai/`. | **legacy mishmash, scheduled for restructuring post-launch** |

Each `store/*` subdir is a vendored sibling repository (its own `.git`), not tracked by `kb`. Future versions may convert these to git submodules.

> **Note:** PAI exemplar reports — example PAI interpretations used as few-shot voice exemplars — live in [`/Users/joey/luria/voice/soul`](../voice/soul), not here. That belongs to the Soul system (clinician persona/voice extraction), not the knowledge layer.

## Why two tiers, two retrieval methods?

Right-sized retrieval. The wiki is small, hand-curated, and queried constantly — long-context + caching is faster, cheaper, and gives wholistic answers across notes without chunking artifacts. The `store/` sub-corpora are large, heterogeneous, and queried only when a specific agent needs them — embeddings + vector search is the right tool there. We pay the embeddings tax only where the data demands it.

## Privacy & deployment posture: local-first, cloud only for non-PHI

Luria is **local-first** to protect patient data and comply with HIPAA. The split is enforced at the architecture level, not by policy:

| Class of data | Where it runs | Why |
| --- | --- | --- |
| **Patient data** — case histories, intake notes, score data, draft reports, PAI/MMPI profiles, anything identifiable | **Local only** — Ollama / MLX with downloaded open-source models | PHI never leaves the device. Required for HIPAA, and required for our users (clinicians) to trust the system with real cases. |
| **Reference material** — the curated wiki, Typst/Quarto docs, published research articles, diagnostic criteria, scoring tables | Cloud APIs (Claude) **allowed** | Public knowledge. No patient information involved. Using Opus 4.7 here gives us the strongest retrieval quality where it's safe to do so. |

`kb` (this repo) holds **only reference material**, so the wiki tier and the public-doc sub-stores (`typst/`, `quarto/`) can use Claude. Anything PHI-bearing — patient reports, clinician exemplar reports, case-specific content — lives in [`voice/soul`](../voice/soul) or downstream Luria components, runs against local models, and never crosses the network boundary.

This is why the architecture is shaped the way it is: it puts the cloud/local boundary at the *data* layer, not the *feature* layer, so we can ship the best retrieval quality we can on public content without ever compromising on patient privacy.

## Quick start

```fish
cd /Users/joey/luria/kb
uv sync
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env
```

Ask a question against the wiki:

```fish
uv run kb-ask "What are the DSM-5-TR criteria for adult ADHD?"
```

The CLI returns a cited answer with source `[[wikilinks]]` pointing back into [`wiki/notes/`](wiki/notes).

## Layout

```text
kb/
├── wiki/                     ← Tier 1: curated markdown KB
│   ├── _index.md
│   ├── topics/               ← 9 pillar pages
│   └── notes/                ← 31 concept notes
├── store/                    ← Tier 2: specialized sub-corpora (vendored)
│   ├── typst/
│   ├── quarto/
│   └── shared_references/    (contains autism-rag/, pai/, reports/, ...)
├── kb_ask.py                 ← Tier-1 CLI (long-context retrieval)
├── pyproject.toml
└── README.md
```

## Roadmap

- [x] **Tier 1: wiki long-context retrieval.** `kb ask` CLI with cited answers.
- [ ] **Tier 2 router.** `kb ask --corpus typst|quarto|...` dispatch + per-corpus embeddings.
- [ ] **Soul handoff.** Move PAI exemplars to `voice/soul`; keep `kb` strictly for reference content.
- [ ] **`shared_references/` restructuring.** Triage the legacy mishmash into typed sub-corpora (`assessments/`, `research/`, `recommendations/`).
- [ ] **Service mode.** Wrap `kb ask` as a small FastAPI endpoint Luria's agents can call.
- [ ] **Citation rendering.** Convert returned spans into clickable `[[wikilink]]` references for use in generated reports.

## Status

Tier 1 (wiki retrieval) is the focus of the current sprint and is the demonstrable functionality of this branch. Tier 2 routing and the `shared_references/` restructure are deferred.
