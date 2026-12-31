<div align="center">

# MemState

### Long-term topic-graph memory for AI agents (research prototype)

Backed by embedded [Kuzu](https://kuzudb.com/), with a FastAPI ingest/query layer,<br/>
LLM chat (Ollama and Groq), and a D3 graph explorer UI.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688)](https://fastapi.tiangolo.com/)
[![Kuzu](https://img.shields.io/badge/Storage-Kuzu-4B5563)](https://kuzudb.com/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED)](https://www.docker.com/)
[![Docs](https://img.shields.io/badge/Docs-online-2E7D32)](https://cods-gcs.github.io/MemState/)

[**Paper**](https://arxiv.org/abs/2605.26252) &nbsp;&nbsp;|&nbsp;&nbsp; [**Documentation**](https://cods-gcs.github.io/MemState/) &nbsp;&nbsp;|&nbsp;&nbsp; [**Quick Start**](#quick-start) &nbsp;&nbsp;|&nbsp;&nbsp; [**Demo Video**](https://www.youtube.com/watch?v=XPLHPOdUy-g)

</div>

<br/>

<div align="center">
  <img src="docs/images/graph-explorer-ui.png" alt="MemState Graph Explorer" width="840"/>
  <br/>
  <sub><i>The MemState Graph Explorer — visual topic graph, field editing, and a built-in assistant.</i></sub>
</div>

<br/>

## Contents

- [Overview](#overview)
- [Features](#features)
- [Quick Start](#quick-start)
- [Requirements](#requirements)
- [Docker](#docker)
- [Documentation](#documentation)
- [Project Layout](#project-layout)
- [About](#about)
- [Citation](#citation)

## Overview

**Paper:** [Is Agent Memory a Database? Rethinking Data Foundations for Long-Term AI Agent Memory](https://arxiv.org/abs/2605.26252), arXiv 2026.

**Main idea:** The correctness of agent memory depends on how its state evolves, not on individual records. The paper defines this as Governed Evolving Memory (GEM), with four operators (ingestion, revision, forgetting and retrieval) and six correctness conditions. MemState is the prototype that shows GEM is feasible on a property graph.

MemState gives AI agents a persistent, structured memory. Observations are stored as a versioned topic graph and retrieved through a small API, so agents can accumulate knowledge over time instead of relying on a fixed context window.

## Features

| Capability | Description |
| --- | --- |
| **Topic graph storage** | Versioned fields, salience, embeddings, and typed `RELATED` links |
| **Agent API** | `POST /v1/ingest` and `POST /v1/query` for observation-shaped memory operations |
| **LLM assistant** | Intent-routed chat with memory tools (Ollama or Groq), plus a two-phase Study pipeline for long documents |
| **Graph Explorer UI** | Visual topic graph, field editing, and a built-in assistant panel |
| **MCP server** | `memstate-llm-mcp` for Model Context Protocol clients |

## Quick Start

```bash
pip install -e .
cp .env.example .env
python -m memstate.api.cli   # or: memstate-api
```

| Resource | URL |
| --- | --- |
| Graph Explorer | `http://127.0.0.1:8765/ui/` |
| Interactive API docs | `http://127.0.0.1:8765/docs` |

## Requirements

- Python 3.11 or later
- Optional: [Ollama](https://ollama.com) for local LLM chat, or a [Groq](https://console.groq.com) API key for cloud chat and speech-to-text

## Docker

```bash
docker compose up
```

See the [Docker guide](docs/guides/docker.md) for persistence and configuration.

## Documentation

### Repository guides

| Guide | Description |
| --- | --- |
| [Quickstart](docs/guides/quickstart.md) | Install, run, UI controls |
| [Data model](docs/guides/data-model.md) | Topics, fields, relationships |
| [Configuration](docs/guides/configuration.md) | Environment variables |
| [API reference](docs/guides/api-reference.md) | Endpoints, request and response shapes |
| [LLM providers and chat](docs/guides/llm-providers.md) | Ollama, Groq, Study pipeline, MCP |
| [Authentication](docs/guides/authentication.md) | API keys and admin access |
| [Docker](docs/guides/docker.md) | Container deployment |



## Project Layout

```
src/memstate/     Core library, API, LLM tools, graph store
docs/             Product documentation (HTML) and repository guides (Markdown)
tests/            Pytest suite
```

## About

MemState is a reference implementation of **Governed Evolving Memory (GEM)**, the framework introduced in our paper. It is a research prototype: a runnable proof-of-concept that demonstrates how the core ideas of GEM work in practice. The system is an early, focused artifact for researchers and developers who want to explore the approach directly, and its design will continue to evolve as the framework is extended beyond this initial reference build.


## Citation
```bibtex
@article{orogat2026agentmemorydatabaserethinking,
      title={Is Agent Memory a Database? Rethinking Data Foundations for Long-Term AI Agent Memory}, 
      author={Abdelghny Orogat and Essam Mansour},
      year={2026},
      eprint={2605.26252},
      archivePrefix={arXiv},
      primaryClass={cs.AI},
      url={https://arxiv.org/abs/2605.26252}, 
}
```

## License

Copyright 2026 Concordia Data Systems (CoDS) Lab, Concordia University, and the authors. Licensed under the [Apache License 2.0](LICENSE).

<div align="center">
<sub>Developed at the <a href="https://cods.encs.concordia.ca/">CoDS Lab</a>, Concordia University.</sub>
</div>
