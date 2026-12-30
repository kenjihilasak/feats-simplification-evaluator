# Phase 6a: positive generation

LLM simplifications of originals: the "positives" (pipeline stage 02) that Phase 6 later degrades.
Phase 6 (`phase6_degraded_corpus/`) only builds degradations.

- `src/pilot/`: generator pilot (Gemma 3/4, Qwen3.5, DeepSeek, Gemini, GPT) with minimal audience prompts (IQ 70, B1, child 9-12).
- `jobs/`: Slurm jobs for local models (vLLM, `.venv-pilot-vllm`).
- `runs/` (not in Git):
  - `generator_pilot_v1/`: current pilot. See `PLAN.md`.
  - `audience_multilingual_smoke/`: earlier Gemini/GPT audience smoke test with long prompts (moved from Phase 6 on 26 Nov 2026).

The production stage-02 code (`generate_llm_simplifications.py`) still lives in Phase 6 and has not been moved.
The frozen evaluation set is still read from `phase6_degraded_corpus/runs/evaluation_originals_v3/`.
