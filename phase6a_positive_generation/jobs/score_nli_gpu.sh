#!/usr/bin/env bash
#SBATCH --job-name=pilot-nli
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=phase6a_positive_generation/runs/generator_pilot_v1/logs/nli_%j.out
#SBATCH --error=phase6a_positive_generation/runs/generator_pilot_v1/logs/nli_%j.err
# Usage: sbatch phase6a_positive_generation/jobs/score_nli_gpu.sh INPUT.jsonl OUTPUT.jsonl
set -euo pipefail
cd /scratch/pjbd103/feats-simplification-evaluator
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
.venv-phase6-vllm/bin/python -m phase6a_positive_generation.src.pilot.score_nli --input "$1" --output "$2" --batch-size 64
