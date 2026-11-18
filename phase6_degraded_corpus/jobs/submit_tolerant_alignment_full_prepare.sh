#!/usr/bin/env bash
#SBATCH --job-name=tcv1-align-prep
#SBATCH --partition=nodes
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=phase6_degraded_corpus/logs/tolerant_alignment_full_prepare_%j.out
#SBATCH --error=phase6_degraded_corpus/logs/tolerant_alignment_full_prepare_%j.err
set -euo pipefail
worktree=/scratch/pjbd103/feats-codex-01
data=/scratch/pjbd103/feats-simplification-evaluator/phase6_degraded_corpus/runs/training_corpus_v1
run=$data/degradations/en/full_work
export HF_HOME=/scratch/pjbd103/feats-simplification-evaluator/cache/huggingface
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
py=/scratch/pjbd103/feats-simplification-evaluator/.venv-phase6-vllm/bin/python
cd "$worktree"
mkdir -p phase6_degraded_corpus/logs "$run"
"$py" -m phase6_degraded_corpus.src.generation.build_tolerant_rule_degradations prepare \
  --positives "$data/positives/en/positives.jsonl" --run "$run" --tolerant-alignment
