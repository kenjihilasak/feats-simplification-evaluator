#!/usr/bin/env bash
#SBATCH --job-name=pv1-train
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=30:00:00
#SBATCH --array=0-23
#SBATCH --output=phase7_feats_training/logs/%x-%A_%a.out
#SBATCH --error=phase7_feats_training/logs/%x-%A_%a.err
# pipeline_v1 milestone: {5k,10k} originals x {e5,ezjev,gemma,octen} x seeds {17,29,43}.
# Llama is added once the gated repository is accessible (MODELS=... override).
set -euo pipefail
worktree="${SLURM_SUBMIT_DIR:-$PWD}"
runtime=/scratch/pjbd103/feats-simplification-evaluator
cd "$worktree"
read -r -a models <<< "${MODELS:-e5 ezjev gemma octen}"
sizes=(5k 10k); seeds=(17 29 43)
i=${SLURM_ARRAY_TASK_ID:?}
n_models=${#models[@]}
seed=${seeds[$(( i % 3 ))]}
model=${models[$(( (i / 3) % n_models ))]}
size=${sizes[$(( i / (3 * n_models) ))]}
export PYTHONPATH="$worktree/.pipeline_deps${PYTHONPATH:+:$PYTHONPATH}"
export HF_HOME="$runtime/cache/huggingface" HF_HUB_CACHE="$runtime/cache/huggingface/hub" TOKENIZERS_PARALLELISM=false
out="$runtime/phase7_feats_training/runs/pipeline_v1/train/$size/$model/seed_$seed"
if [ -s "$out/run.json" ]; then echo "done already: $out"; exit 0; fi
eval_steps=500; [ "$model" = e5 ] && eval_steps=400
"$runtime/.venv-phase6-vllm/bin/python" phase7_feats_training/src/train_pipeline_model.py \
  --model-config "phase7_feats_training/configs/models/$model.json" \
  --data-dir "$runtime/phase7_feats_training/runs/pipeline_v1/data_$size" \
  --output-dir "$out" --cache-dir "$runtime/cache/huggingface" \
  --seed "$seed" --smoke-rows 0 --dev-rows-per-axis 600 --max-length 256 --eval-steps "$eval_steps"
