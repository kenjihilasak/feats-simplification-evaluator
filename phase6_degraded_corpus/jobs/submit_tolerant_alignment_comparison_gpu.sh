#!/usr/bin/env bash
#SBATCH --job-name=tcv1-align-200
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=phase6_degraded_corpus/logs/tolerant_alignment_200_%j.out
#SBATCH --error=phase6_degraded_corpus/logs/tolerant_alignment_200_%j.err
set -euo pipefail
worktree=/scratch/pjbd103/feats-codex-01
root=/scratch/pjbd103/feats-simplification-evaluator/phase6_degraded_corpus/runs/training_corpus_v1/degradations/en/comparison_200
export HF_HOME=/scratch/pjbd103/feats-simplification-evaluator/cache/huggingface
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
py=/scratch/pjbd103/feats-simplification-evaluator/.venv-phase6-vllm/bin/python
module=phase6_degraded_corpus.src.generation.build_tolerant_rule_degradations
cd "$worktree"
mkdir -p phase6_degraded_corpus/logs "$root"/legacy_output "$root"/tolerant_output
for mode in legacy tolerant; do
  "$py" -m "$module" score --run "$root/$mode" --device cuda
  "$py" -m "$module" materialize --run "$root/$mode" --output "$root/${mode}_output"
done
