#!/usr/bin/env bash
#SBATCH --job-name=build-pool
#SBATCH --partition=nodes
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=05:00:00
#SBATCH --output=phase6a_positive_generation/runs/originals_pool_v1/logs/pool_%x_%j.out
# Usage: sbatch --job-name=pool-en phase6a_positive_generation/jobs/build_pool_cpu.sh en [web|-] [extra build_pool args]
# POOL_DIR (default pool) selects the output folder inside runs/originals_pool_v1/.
set -euo pipefail
cd /scratch/pjbd103/feats-simplification-evaluator
l=${1:?lang}; R=phase6a_positive_generation/runs/originals_pool_v1
web=(); [[ "${2:-}" == web ]] && web=(--web-docs $R/web_docs/$l.jsonl); shift $(( $# >= 2 ? 2 : 1 ))
.venv-phase6-vllm/bin/python -m phase6a_positive_generation.src.pool.build_pool --language $l "${web[@]}" \
  --output $R/${POOL_DIR:-pool}/$l.jsonl --n-process 8 "$@"
