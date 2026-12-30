#!/usr/bin/env bash
#SBATCH --job-name=dim-eval
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=04:00:00
#SBATCH --output=phase7_feats_training/logs/%x-%A_%a.out
#SBATCH --error=phase7_feats_training/logs/%x-%A_%a.err
#SBATCH --array=0-23%6
set -euo pipefail
worktree="${SLURM_SUBMIT_DIR:-$PWD}"; runtime=/scratch/pjbd103/feats-simplification-evaluator
export PYTHONPATH="$worktree/.pipeline_deps${PYTHONPATH:+:$PYTHONPATH}" HF_HOME="$runtime/cache/huggingface" TOKENIZERS_PARALLELISM=false
cd "$worktree"
specs=()
for m in e5 ezjev gemma octen; do for s in 17 29 43; do specs+=("$m|train/10k/$m/seed_$s|syn_10k_${m}_$s"); done; done
specs+=('e5|train/5k/e5/seed_17|syn_5k_e5_17' 'ezjev|train/5k/ezjev/seed_17|syn_5k_ezjev_17'
        'gemma|train/5k/gemma/seed_29|syn_5k_gemma_29' 'octen|train/5k/octen/seed_17|syn_5k_octen_17'
        'e5|human_stage/train/e5_10k_seed17_lr1e-6|hum_10k_e5_17' 'e5|human_stage/train/e5_5k_seed17_lr1e-6|hum_5k_e5_17'
        'ezjev|human_stage/train/ezjev_10k_seed17_lr2e-5|hum_10k_ezjev_17' 'ezjev|human_stage/train/ezjev_5k_seed17_lr2e-5|hum_5k_ezjev_17'
        'gemma|human_stage/train/gemma_10k_seed17_lr2e-5|hum_10k_gemma_17' 'gemma|human_stage/train/gemma_5k_seed29_lr2e-5|hum_5k_gemma_29'
        'octen|human_stage/train/octen_10k_seed17_lr2e-5|hum_10k_octen_17' 'octen|human_stage/train/octen_5k_seed17_lr2e-5|hum_5k_octen_17')
IFS='|' read -r model path name <<< "${specs[${SLURM_ARRAY_TASK_ID:?}]}"
batch=4; [[ $model == gemma ]] && batch=2; [[ $model == e5 ]] && batch=16
P="$runtime/phase7_feats_training/runs/pipeline_v1"
"$runtime/.venv-phase6-vllm/bin/python" phase7_feats_training/src/score_dimension_evaluation.py --input "$P/evaluation_dimensions/input.jsonl" \
  --checkpoint "$P/$path/checkpoint" --model-config "phase7_feats_training/configs/models/$model.json" --cache-dir "$runtime/cache/huggingface" \
  --output "$P/evaluation_dimensions/scores/$name.jsonl" --batch-size $batch
