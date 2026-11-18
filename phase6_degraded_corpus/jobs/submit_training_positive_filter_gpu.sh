#!/usr/bin/env bash
#SBATCH --job-name=tcv1-positive-filter
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=phase6_degraded_corpus/logs/training_positive_filter_%j.out
#SBATCH --error=phase6_degraded_corpus/logs/training_positive_filter_%j.err
set -euo pipefail
worktree=/scratch/pjbd103/feats-codex-01
data_root=/scratch/pjbd103/feats-simplification-evaluator/phase6_degraded_corpus/runs/training_corpus_v1
cd "$worktree"
mkdir -p phase6_degraded_corpus/logs "$data_root/positives/en"
export HF_HOME=/scratch/pjbd103/feats-simplification-evaluator/cache/huggingface
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
py=/scratch/pjbd103/feats-simplification-evaluator/.venv-phase6-vllm/bin/python
$py -m phase6_degraded_corpus.src.generation.build_training_positives prepare --config phase6_degraded_corpus/configs/training_corpus_v1.json --run-root "$data_root"
$py -m phase6_degraded_corpus.src.generation.build_training_positives score --config phase6_degraded_corpus/configs/training_corpus_v1.json --run-root "$data_root"
$py -m phase6_degraded_corpus.src.generation.build_training_positives select --config phase6_degraded_corpus/configs/training_corpus_v1.json --run-root "$data_root"
