#!/usr/bin/env bash
#SBATCH --job-name=human-weights
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=08:00:00
#SBATCH --output=phase7_feats_training/logs/%x-%A_%a.out
#SBATCH --error=phase7_feats_training/logs/%x-%A_%a.err
#SBATCH --array=0-7%4
set -euo pipefail

worktree="${SLURM_SUBMIT_DIR:-$PWD}"
runtime=/scratch/pjbd103/feats-simplification-evaluator
export PYTHONPATH="$worktree/.pipeline_deps${PYTHONPATH:+:$PYTHONPATH}"
export HF_HOME="$runtime/cache/huggingface"
export TOKENIZERS_PARALLELISM=false
python_bin="$runtime/.venv-phase6-vllm/bin/python"
cd "$worktree"
specs=('e5|10k|17' 'e5|5k|17' 'ezjev|10k|17' 'ezjev|5k|17' 'gemma|10k|17' 'gemma|5k|29' 'octen|10k|17' 'octen|5k|17')
IFS='|' read -r model size seed <<< "${specs[${SLURM_ARRAY_TASK_ID:?}]}"
checkpoint="$runtime/phase7_feats_training/runs/pipeline_v1/train/$size/$model/seed_$seed/checkpoint"
baseline="$runtime/phase7_feats_training/runs/pipeline_v1/evaluation_full/$size/$model/seed_$seed/simpeval_scored.jsonl"
batch=4; [[ "$model" == gemma ]] && batch=1; [[ "$model" == e5 ]] && batch=16
"$python_bin" phase7_feats_training/src/evaluate_human_stage.py \
  --checkpoint "$checkpoint" --model-config "phase7_feats_training/configs/models/$model.json" \
  --asset-csv "$runtime/phase6_degraded_corpus/runs/mmi_en_v2/pools/evaluation_sources/lens_heineman/data/simpeval_past.csv" \
  --simpeval-csv "$runtime/phase6_degraded_corpus/runs/mmi_en_v2/pools/evaluation_sources/lens_heineman/data/simpeval_2022.csv" \
  --cache-dir "$runtime/cache/huggingface" \
  --output-dir "$runtime/phase7_feats_training/runs/pipeline_v1/human_stage/weights/${model}_${size}_seed${seed}" \
  --baseline-scored "$baseline" --batch-size "$batch"

