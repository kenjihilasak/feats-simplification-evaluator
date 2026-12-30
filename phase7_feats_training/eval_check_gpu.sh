#!/usr/bin/env bash
#SBATCH --job-name=pv1-evalchk
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=12:00:00
#SBATCH --output=phase7_feats_training/logs/%x-%j.out
#SBATCH --error=phase7_feats_training/logs/%x-%j.err
set -euo pipefail

worktree="${SLURM_SUBMIT_DIR:-$PWD}"
runtime=/scratch/pjbd103/feats-simplification-evaluator
cd "$worktree"
export PYTHONPATH="$worktree/.pipeline_deps${PYTHONPATH:+:$PYTHONPATH}"
export HF_HOME="$runtime/cache/huggingface"
export HF_HUB_CACHE="$runtime/cache/huggingface/hub"
export TOKENIZERS_PARALLELISM=false
python_bin="$runtime/.venv-phase6-vllm/bin/python"

"$python_bin" phase7_feats_training/src/evaluate_pipeline.py \
  --run-root "$runtime/phase7_feats_training/runs/pipeline_v1" \
  --cache-dir "$runtime/cache/huggingface" \
  --simpeval-csv "$runtime/phase6_degraded_corpus/runs/mmi_en_v2/pools/evaluation_sources/lens_heineman/data/simpeval_2022.csv" \
  --s1-export "$runtime/phase6_degraded_corpus/runs/annotation_v3/exports/main_before_v3.jsonl" \
  --s1 "$runtime/phase6_degraded_corpus/runs/annotation_v1/s1_items.jsonl" "$runtime/phase6_degraded_corpus/runs/annotation_v1/s1_key.json" \
  --s1 "$runtime/phase6_degraded_corpus/runs/annotation_v1/s1_items_comp_synt.jsonl" "$runtime/phase6_degraded_corpus/runs/annotation_v1/s1_key_comp_synt.json" \
  --baseline "$runtime/phase7_feats_training/runs/axis_validation_v1/baselines/predictions/simpeval_2022_neural.jsonl" \
  --baseline "$runtime/phase7_feats_training/runs/axis_validation_v1/baselines/predictions/simpeval_2022_simple.jsonl" \
  --baseline "$runtime/phase7_feats_training/runs/axis_validation_v1/baselines/predictions/all_lens_salsa.jsonl" \
  --baseline "$runtime/phase7_feats_training/runs/axis_validation_v1/baselines/predictions/all_referee.jsonl" \
  --runs-glob "train/*/e5/seed_17/run.json" --output-name evaluation_check \
  --bootstrap-reps 1000
