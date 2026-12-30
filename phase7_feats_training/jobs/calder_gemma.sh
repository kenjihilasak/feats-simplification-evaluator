#!/usr/bin/env bash
#SBATCH --job-name=gemma-calder-smoke
#SBATCH --partition=calder-gpu-hopper
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=01:00:00

set -euo pipefail
umask 077

case "${1:-}" in
    stage)
        # Run on Aire. SSH will prompt for Calder authentication.
        repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
        worktree="$(dirname -- "$repo")/feats-codex-02"
        data="$repo/phase7_feats_training/runs/production_v1/rows_6lang_b1"
        model="$repo/cache/huggingface/models--google--gemma-3-12b-it"
        staging=$(mktemp -d)
        trap 'rm -rf -- "$staging"' EXIT

        # Keep the source commit for run.json, plus the actual trainer from the Aire worktree.
        git -C "$staging" init -q
        git -C "$staging" fetch -q --depth=1 "$worktree" "$(git -C "$worktree" rev-parse HEAD)"
        git -C "$staging" reset -q --soft FETCH_HEAD
        phase=phase7_feats_training
        mkdir -p "$staging/$phase/"{src,configs/models,jobs} "$staging/data" "$staging/hf"
        cp "$worktree/$phase/src/"{train_pipeline_model,contracts}.py "$staging/$phase/src/"
        cp "$worktree/$phase/configs/models/gemma.json" "$staging/$phase/configs/models/"
        cp "${BASH_SOURCE[0]}" "$staging/$phase/jobs/"
        ln -s "$data" "$staging/data/rows_6lang_b1"
        ln -s "$model" "$staging/hf/$(basename -- "$model")"

        rsync -a --copy-dirlinks --partial --info=progress2 \
            --rsync-path="mkdir -p /scratch-calder/users/$USER/feats-gemma-benchmark && rsync" \
            "$staging/" "${CALDER_SSH_TARGET:-$USER@calder.leeds.ac.uk}:/scratch-calder/users/$USER/feats-gemma-benchmark/"
        ;;
    setup)
        # Run on Calder from the staged directory, once.
        test -d /scratch-calder/users/"$USER"
        export MODULEPATH=/uol/apps/calder/modules
        module load calder/hopper miniforge3
        conda create -y --prefix "$PWD/.conda-gemma" python=3.11 pip
        python_bin="$PWD/.conda-gemma/bin/python"
        "$python_bin" -m pip install --index-url https://download.pytorch.org/whl/cu126 'torch==2.7.1+cu126'
        "$python_bin" -m pip install \
            'transformers==5.23.0' 'peft==0.21.3' 'accelerate==1.10.1' \
            'bitsandbytes==0.47.0' 'numpy==2.2.6' 'scipy==1.17.1' \
            'huggingface-hub==1.31.0' 'safetensors==0.8.0' 'sentencepiece==0.2.2'
        ;;
    smoke|full)
        : "${SLURM_JOB_ID:?Submit this mode with sbatch from the staged directory on Calder}"
        root="${SLURM_SUBMIT_DIR:?}"
        cd "$root"
        export MODULEPATH=/uol/apps/calder/modules
        module load calder/hopper miniforge3
        export HF_HOME="$root/hf-home" HF_HUB_CACHE="$root/hf" HF_HUB_OFFLINE=1
        export TOKENIZERS_PARALLELISM=false
        python_bin="$root/.conda-gemma/bin/python"
        nvidia-smi
        "$python_bin" -c 'import torch; print(torch.__version__, torch.cuda.get_device_name()); assert torch.cuda.get_device_capability() == (9, 0)'
        mode="$1"
        data="$root/data/rows_6lang_b1"
        training_args=(--smoke-rows 4000 --dev-rows-per-axis 100 --eval-steps 100000)
        if [[ "$mode" == full ]]; then
            data="${data}_cap30k"
            training_args=(--smoke-rows 0 --dev-rows-per-axis 600 --eval-steps 40000 --keep-checkpoints)
        fi

        "$python_bin" -u phase7_feats_training/src/train_pipeline_model.py \
            --model-config phase7_feats_training/configs/models/gemma.json \
            --data-dir "$data" \
            --output-dir "$root/results/gemma-$mode-$SLURM_JOB_ID" --cache-dir "$root/hf" \
            --seed 17 --max-length 256 "${training_args[@]}"
        ;;
    *)
        echo "Usage: bash $0 stage|setup; sbatch $0 smoke|full (use --time=2-00:00:00 for full)" >&2
        exit 2
        ;;
esac
