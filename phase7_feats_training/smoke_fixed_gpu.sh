#!/usr/bin/env bash
#SBATCH --job-name=pv1-smoke-fix
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=12:00:00
#SBATCH --output=phase7_feats_training/logs/%x-%A_%a.out
#SBATCH --error=phase7_feats_training/logs/%x-%A_%a.err
#SBATCH --array=0-4
set -euo pipefail

worktree="${SLURM_SUBMIT_DIR:-$PWD}"
runtime=/scratch/pjbd103/feats-simplification-evaluator
cd "$worktree"
models=(e5 ezjev gemma llama octen)
model=${models[${SLURM_ARRAY_TASK_ID:?}]}
export PYTHONPATH="$worktree/.pipeline_deps${PYTHONPATH:+:$PYTHONPATH}"
export HF_HOME="$runtime/cache/huggingface"
export HF_HUB_CACHE="$runtime/cache/huggingface/hub"
export TOKENIZERS_PARALLELISM=false
python_bin="$runtime/.venv-phase6-vllm/bin/python"

"$python_bin" phase7_feats_training/src/train_pipeline_model.py \
  --model-config "phase7_feats_training/configs/models/$model.json" \
  --data-dir "$runtime/phase7_feats_training/runs/pipeline_v1/data" \
  --output-dir "$runtime/phase7_feats_training/runs/pipeline_v1/smoke_fixed/$model/seed_17" \
  --cache-dir "$runtime/cache/huggingface" \
  --seed 17 --smoke-rows 2000 --max-length 256 --eval-steps 50
