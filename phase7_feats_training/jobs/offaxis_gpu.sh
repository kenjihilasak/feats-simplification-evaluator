#!/usr/bin/env bash
#SBATCH --job-name=offaxis
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=08:00:00
#SBATCH --output=phase7_feats_training/logs/%x-%A_%a.out
#SBATCH --error=phase7_feats_training/logs/%x-%A_%a.err
#SBATCH --array=0-23%12
# Off-axis experiment, 10K: {e5,ezjev,gemma,octen} x seeds {17,29,43} x weight {0 (control), 1}.
set -euo pipefail
worktree="${SLURM_SUBMIT_DIR:-$PWD}"; runtime=/scratch/pjbd103/feats-simplification-evaluator
cd "$worktree"; export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONPATH="$worktree/.pipeline_deps${PYTHONPATH:+:$PYTHONPATH}" HF_HOME="$runtime/cache/huggingface" HF_HUB_CACHE="$runtime/cache/huggingface/hub" TOKENIZERS_PARALLELISM=false
models=(e5 ezjev gemma octen); seeds=(17 29 43); weights=(0 1)
i=${SLURM_ARRAY_TASK_ID:?}; w=${weights[$((i%2))]}; seed=${seeds[$(((i/2)%3))]}; model=${models[$((i/6))]}
P="$runtime/phase7_feats_training/runs/pipeline_v1"; out="$P/offaxis/w$w/$model/seed_$seed"; py="$runtime/.venv-phase6-vllm/bin/python"
ev=500; [ $model = e5 ] && ev=400
if [ ! -s "$out/run.json" ]; then "$py" phase7_feats_training/src/train_pipeline_offaxis.py --model-config phase7_feats_training/configs/models/$model.json \
  --data-dir "$P/data_10k" --output-dir "$out" --cache-dir "$runtime/cache/huggingface" --seed $seed --smoke-rows 0 \
  --dev-rows-per-axis 600 --max-length 256 --eval-steps $ev --off-axis-weight $w > "$out.log" 2>&1 || { tail -20 "$out.log" >&2; exit 1; }; fi
b=4; [ $model = gemma ] && b=2; [ $model = e5 ] && b=16
"$py" phase7_feats_training/src/score_offaxis.py --dev "$P/data_10k/dev.jsonl" --input "$P/evaluation_dimensions/input.jsonl" \
  --checkpoint "$out/checkpoint" --model-config phase7_feats_training/configs/models/$model.json --cache-dir "$runtime/cache/huggingface" --output-dir "$out" --batch-size $b
