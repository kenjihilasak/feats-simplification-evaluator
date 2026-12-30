#!/usr/bin/env bash
#SBATCH --job-name=human-stage
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=12:00:00
#SBATCH --output=phase7_feats_training/logs/%x-%A_%a.out
#SBATCH --error=phase7_feats_training/logs/%x-%A_%a.err
#SBATCH --array=0-14%6
set -euo pipefail

worktree="${SLURM_SUBMIT_DIR:-$PWD}"
runtime=/scratch/pjbd103/feats-simplification-evaluator
export PYTHONPATH="$worktree/.pipeline_deps${PYTHONPATH:+:$PYTHONPATH}"
export HF_HOME="$runtime/cache/huggingface"
export TOKENIZERS_PARALLELISM=false
python_bin="$runtime/.venv-phase6-vllm/bin/python"
cd "$worktree"

specs=(
  'e5|10k_seed17|1e-6' 'e5|10k_seed17|1e-7' 'e5|5k_seed17|1e-6' 'e5|5k_seed17|1e-7'
  'ezjev|10k_seed17|2e-5' 'ezjev|5k_seed17|2e-5'
  'gemma|10k_seed17|2e-5' 'gemma|5k_seed29|2e-5'
  'octen|10k_seed17|2e-5' 'octen|5k_seed17|2e-5'
  'e5|base|1e-6' 'e5|base|1e-7' 'ezjev|base|2e-5' 'gemma|base|2e-5' 'octen|base|2e-5'
)
IFS='|' read -r model source_key lr <<< "${specs[${SLURM_ARRAY_TASK_ID:?}]}"
if [[ "$source_key" == base ]]; then
  source=base
elif [[ "$source_key" =~ ^([0-9]+k)_seed([0-9]+)$ ]]; then
  source="$runtime/phase7_feats_training/runs/pipeline_v1/train/${BASH_REMATCH[1]}/$model/seed_${BASH_REMATCH[2]}/checkpoint"
else
  echo "invalid source: $source_key" >&2; exit 2
fi
batch=2
[[ "$model" == e5 ]] && batch=8

"$python_bin" phase7_feats_training/src/train_human_stage.py \
  --source "$source" --model-config "phase7_feats_training/configs/models/$model.json" \
  --data-dir "$runtime/phase7_feats_training/runs/pipeline_v1/human_stage/data" \
  --output-dir "$runtime/phase7_feats_training/runs/pipeline_v1/human_stage/train/${model}_${source_key}_lr${lr}" \
  --cache-dir "$runtime/cache/huggingface" --learning-rate "$lr" \
  --candidate-batch-size "$batch" --max-epochs 20 --patience 3
