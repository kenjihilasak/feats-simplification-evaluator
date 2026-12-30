#!/usr/bin/env bash
#SBATCH --job-name=web-sample
#SBATCH --partition=nodes
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --output=phase6a_positive_generation/runs/originals_pool_v1/logs/web_sample_%x_%j.out
# Usage: sbatch --job-name=web-es phase6a_positive_generation/jobs/sample_web_docs_cpu.sh es
set -euo pipefail
cd /scratch/pjbd103/feats-simplification-evaluator
l=${1:?lang}
python3 -m phase6a_positive_generation.src.pool.sample_web_docs --input "$(ls /scratch/pjbd103/source-corpora/$l-*.ol.xz | head -1)" \
  --output phase6a_positive_generation/runs/originals_pool_v1/web_docs/$l.jsonl --n 100000
