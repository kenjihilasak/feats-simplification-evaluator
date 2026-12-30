#!/usr/bin/env bash
#SBATCH --job-name=human-stage-smoke
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=01:00:00
#SBATCH --output=phase7_feats_training/logs/%x-%j.out
#SBATCH --error=phase7_feats_training/logs/%x-%j.err
set -euo pipefail

worktree="${SLURM_SUBMIT_DIR:-$PWD}"
runtime=/scratch/pjbd103/feats-simplification-evaluator
export PYTHONPATH="$worktree/.pipeline_deps${PYTHONPATH:+:$PYTHONPATH}"
export HF_HOME="$runtime/cache/huggingface"
export TOKENIZERS_PARALLELISM=false
python_bin="$runtime/.venv-phase6-vllm/bin/python"
cd "$worktree"

"$python_bin" phase7_feats_training/src/train_human_stage.py \
  --source "$runtime/phase7_feats_training/runs/pipeline_v1/train/10k/e5/seed_17/checkpoint" \
  --model-config phase7_feats_training/configs/models/e5.json \
  --data-dir "$runtime/phase7_feats_training/runs/pipeline_v1/human_stage/data" \
  --output-dir "$runtime/phase7_feats_training/runs/pipeline_v1/human_stage/smoke/e5_10k_lr1e-6" \
  --cache-dir "$runtime/cache/huggingface" --learning-rate 1e-6 --max-epochs 1 --smoke-originals 4

