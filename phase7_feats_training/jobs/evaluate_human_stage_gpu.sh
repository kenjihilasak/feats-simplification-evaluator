#!/usr/bin/env bash
#SBATCH --job-name=human-stage-eval
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=04:00:00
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
  'e5|10k_seed17|1e-6|e5_10k_seed17' 'e5|10k_seed17|1e-7|e5_10k_seed17'
  'e5|5k_seed17|1e-6|e5_5k_seed17' 'e5|5k_seed17|1e-7|e5_5k_seed17'
  'ezjev|10k_seed17|2e-5|ezjev_10k_seed17' 'ezjev|5k_seed17|2e-5|ezjev_5k_seed17'
  'gemma|10k_seed17|2e-5|gemma_10k_seed17' 'gemma|5k_seed29|2e-5|gemma_5k_seed29'
  'octen|10k_seed17|2e-5|octen_10k_seed17' 'octen|5k_seed17|2e-5|octen_5k_seed17'
  'e5|base|1e-6|e5_10k_seed17' 'e5|base|1e-7|e5_10k_seed17'
  'ezjev|base|2e-5|ezjev_10k_seed17' 'gemma|base|2e-5|gemma_10k_seed17'
  'octen|base|2e-5|octen_10k_seed17'
)
IFS='|' read -r model source_key lr weights_key <<< "${specs[${SLURM_ARRAY_TASK_ID:?}]}"
run_key="${model}_${source_key}_lr${lr}"
batch=4; [[ "$model" == gemma ]] && batch=1; [[ "$model" == e5 ]] && batch=16
baseline="$runtime/phase7_feats_training/runs/pipeline_v1/evaluation_full/10k/$model/seed_17/simpeval_scored.jsonl"
if [[ "$source_key" =~ ^([0-9]+k)_seed([0-9]+)$ ]]; then
  baseline="$runtime/phase7_feats_training/runs/pipeline_v1/evaluation_full/${BASH_REMATCH[1]}/$model/seed_${BASH_REMATCH[2]}/simpeval_scored.jsonl"
fi
"$python_bin" phase7_feats_training/src/evaluate_human_stage.py \
  --checkpoint "$runtime/phase7_feats_training/runs/pipeline_v1/human_stage/train/$run_key/checkpoint" \
  --model-config "phase7_feats_training/configs/models/$model.json" \
  --asset-csv "$runtime/phase6_degraded_corpus/runs/mmi_en_v2/pools/evaluation_sources/lens_heineman/data/simpeval_past.csv" \
  --simpeval-csv "$runtime/phase6_degraded_corpus/runs/mmi_en_v2/pools/evaluation_sources/lens_heineman/data/simpeval_2022.csv" \
  --cache-dir "$runtime/cache/huggingface" \
  --output-dir "$runtime/phase7_feats_training/runs/pipeline_v1/human_stage/evaluation/$run_key" \
  --weights-results "$runtime/phase7_feats_training/runs/pipeline_v1/human_stage/weights/$weights_key/results.json" \
  --baseline-scored "$baseline" --batch-size "$batch"

