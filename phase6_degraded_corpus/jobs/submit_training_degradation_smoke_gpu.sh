#!/usr/bin/env bash
#SBATCH --job-name=tcv1-degrade-smoke
#SBATCH --partition=gpu
#SBATCH --gres=gpu:l40s:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --output=phase6_degraded_corpus/logs/training_degradation_smoke_%j.out
#SBATCH --error=phase6_degraded_corpus/logs/training_degradation_smoke_%j.err
set -euo pipefail
worktree=/scratch/pjbd103/feats-codex-01
data_root=/scratch/pjbd103/feats-simplification-evaluator/phase6_degraded_corpus/runs/training_corpus_v1
run=$data_root/degradations_smoke/en/work
positives=$data_root/positives/en/positives.jsonl
cd "$worktree"
mkdir -p phase6_degraded_corpus/logs "$run"/{plans,generations,scored,groups,adapters}
export HF_HOME=/scratch/pjbd103/feats-simplification-evaluator/cache/huggingface
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_CACHE_ROOT="$HF_HOME/vllm" XDG_CACHE_HOME="$HF_HOME/xdg"
export TORCHINDUCTOR_CACHE_DIR="$HF_HOME/torchinductor" TRITON_CACHE_DIR="$HF_HOME/triton" CUDA_CACHE_PATH="$HF_HOME/cuda"
py=/scratch/pjbd103/feats-simplification-evaluator/.venv-phase6-vllm/bin/python
adapter=phase6_degraded_corpus.src.generation.build_degradation_smoke
generation=phase6_degraded_corpus/configs/experiments/s1_en_v2_generation.json
$py -m "$adapter" prepare --positives "$positives" --run "$run"
$py -m "$adapter" score-rules --run "$run" --device cuda
$py -m "$adapter" enrich-plans --run "$run"

# MEANING contradiction fallback (v2.1 multilingual/v4 path).
$py -m phase6_degraded_corpus.src.generation.generate_mmi_v2 --plan "$run/plans/contra.jsonl" --config "$generation" --config-id CONTRA_C1 --output "$run/generations/contra.jsonl"
$py -m "$adapter" score-contra --run "$run" --device cuda

# MOD graded v4: LLM fronting A, deterministic reorder B/AB, standard checks.
$py -m phase6_degraded_corpus.src.generation.generate_mmi_v2 --plan "$run/plans/mod.jsonl" --config "$generation" --config-id MOD_C2 --output "$run/generations/mod_fronting.jsonl"
$py -m phase6_degraded_corpus.src.evaluation.score_mmi_candidates --generations "$run/generations/mod_fronting.jsonl" --plan "$run/plans/mod.jsonl" --pools-config "$run/checker_config.json" --output "$run/scored/mod_fronting.jsonl" --device cuda
$py -m phase6_degraded_corpus.src.generation.combine_mod_graded prepare --scored "$run/scored/mod_fronting.jsonl" --plan "$run/plans/mod.jsonl" --plan-out "$run/plans/mod_reorder.jsonl" --generations-out "$run/generations/mod_reorder.jsonl"
$py -m phase6_degraded_corpus.src.evaluation.score_mmi_candidates --generations "$run/generations/mod_reorder.jsonl" --plan "$run/plans/mod_reorder.jsonl" --pools-config "$run/checker_config.json" --output "$run/scored/mod_reorder.jsonl" --device cuda
$py -m phase6_degraded_corpus.src.generation.combine_mod_graded finalize --fronting "$run/scored/mod_fronting.jsonl" --reorders "$run/scored/mod_reorder.jsonl" --output "$run/groups/mod.jsonl"

# ILLOC v4 degradation plus the required direct-paraphrase control.
$py -m phase6_degraded_corpus.src.generation.generate_mmi_v2 --plan "$run/plans/illoc.jsonl" --config "$generation" --config-id ILLOC_C1 --output "$run/generations/illoc.jsonl"
$py -m phase6_degraded_corpus.src.evaluation.score_mmi_candidates --generations "$run/generations/illoc.jsonl" --plan "$run/plans/illoc.jsonl" --pools-config "$run/checker_config.json" --output "$run/scored/illoc.jsonl" --device cuda
$py -m phase6_degraded_corpus.src.generation.plan_illoc_controls --allocation "$run/plans/illoc.jsonl" --output "$run/plans/illoc_control.jsonl"
$py -m phase6_degraded_corpus.src.generation.generate_mmi_v2 --plan "$run/plans/illoc_control.jsonl" --config "$generation" --config-id ILLOC_C1 --output "$run/generations/illoc_control.jsonl"
$py -m phase6_degraded_corpus.src.evaluation.score_mmi_candidates --generations "$run/generations/illoc_control.jsonl" --plan "$run/plans/illoc_control.jsonl" --pools-config "$run/checker_config.json" --output "$run/scored/illoc_control.jsonl" --device cuda
$py -m "$adapter" materialize --run "$run"
