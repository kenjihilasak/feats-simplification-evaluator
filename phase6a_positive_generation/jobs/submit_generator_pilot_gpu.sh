#!/usr/bin/env bash
#SBATCH --job-name=gen-pilot
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=03:00:00
#SBATCH --output=phase6a_positive_generation/runs/generator_pilot_v1/logs/local_%x_%j.out
#SBATCH --error=phase6a_positive_generation/runs/generator_pilot_v1/logs/local_%x_%j.err
# One local model per job. Usage (from project root):
#   sbatch --job-name=gemma3-12b --gres=gpu:l40s:1 phase6a_positive_generation/jobs/submit_generator_pilot_gpu.sh google/gemma-3-12b-it gemma3_12b 1
set -euo pipefail
project_root=/scratch/pjbd103/feats-simplification-evaluator
cd "$project_root"
model=${1:?model}; name=${2:?name}; tp=${3:-1}; shift $(( $# < 3 ? $# : 3 ))  # remaining args go to generate_local
R=${RUN_DIR:-phase6a_positive_generation/runs/generator_pilot_v1}
export HF_HOME="$project_root/cache/huggingface" HF_HUB_CACHE="$project_root/cache/huggingface/hub" HF_HUB_OFFLINE=1 \
       TOKENIZERS_PARALLELISM=false VLLM_WORKER_MULTIPROC_METHOD=spawn
export LD_LIBRARY_PATH=/scratch/pjbd103/miniconda3/envs/attention-lrp/lib:${LD_LIBRARY_PATH:-}  # venv base python is from conda; needs its libstdc++
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_ATTENTION_BACKEND=FLASH_ATTN  # no nvcc on GPU nodes: avoid FlashInfer JIT
nvidia-smi --query-gpu=name,memory.total --format=csv
${VENV:-.venv-pilot-vllm-cu129}/bin/python -m phase6a_positive_generation.src.pilot.generate_local --model "$model" --name "$name" \
  --tensor-parallel "$tp" --originals $R/originals.jsonl --output $R/${OUTDIR:-generations}/$name.jsonl "$@"
