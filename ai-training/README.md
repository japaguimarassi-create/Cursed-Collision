# Local model fine-tuning and Android inference

## Model and method

The project now uses Qwen3-0.6B-Instruct as a small baseline suitable for testing resource-constrained local inference. The training path uses supervised fine-tuning with LoRA adapters. It updates adapter tensors while keeping the base model frozen; it is real parameter training, but it is not training a language model from scratch.

The training examples are a small, hand-written starter corpus for Portuguese, math, programming, debugging, privacy, structured output, translation, and reasoning. It is not a universal knowledge corpus. Add licensed and reviewed examples before expanding the training run.

## Run fine-tuning

Python 3.10+ and a machine with enough memory are required. A GPU is strongly recommended. Install the packages from requirements.txt, then run:

python ai-training/validate_data.py
python ai-training/train_lora.py --model Qwen/Qwen3-0.6B --epochs 2 --rank 8 --learning-rate 0.0001 --max-seq-length 512
python ai-training/evaluate_lora.py --model Qwen/Qwen3-0.6B --adapter artifacts/qwen3-local-lora --output artifacts/tuned-evaluation.json

By default, the model is downloaded from Hugging Face. Use --offline after the base model is already present in the local cache. Training data and adapters remain local to the machine running the script. The workflow uploads training artifacts to GitHub Actions for retrieval; do not put private examples in this public repository.

## Parameters

- Base model: Qwen/Qwen3-0.6B
- Method: LoRA causal-language-model fine-tuning
- Target modules: attention projections and MLP projections
- Initial rank: 8; alpha: 16; dropout: 0.05
- Initial learning rate: 1e-4
- Initial sequence length: 512
- Batch size: 1 with gradient accumulation: 4
- Initial run: 2 epochs

These are starting values, not proven optimal values. Compare different ranks, learning rates, and epochs against a held-out evaluation set. Never choose a run solely by training loss.

## Evaluation contract

The evaluation script checks a separate held-out JSONL suite using deterministic assertions: required facts, forbidden strings, and regex constraints. It records the actual model output and pass rate. A perfect score on this limited set means only that all included checks passed. It cannot prove that every possible question will receive a perfect answer.

The 250-agent selector remains a prompt/configuration experiment; the LoRA trainer is the component that modifies learned adapter weights. These are different techniques and their scores must not be combined as though they measure the same thing.

## Export to Android

After a trained adapter passes review, merge it into its base model with ai-training/merge_adapter.py. Convert the merged Hugging Face directory to GGUF using the matching llama.cpp conversion script, then quantize the GGUF for the device. The Android app accepts a GGUF file through the system file picker. Model weights are intentionally not bundled inside the APK so that the app remains small and the model can be replaced independently.

The APK uses the upstream llama.cpp Android binding, pinned by commit in the build workflow. Its local inference engine runs on the device; no remote inference API is configured. The app requires Android API 33 or newer in this initial build.

## Limits

No process can guarantee 100% correctness for every possible prompt. The goal is measured improvement on a transparent, increasingly broad test suite, zero regressions on critical tasks, clear uncertainty, and reproducible artifacts. Avoid training on synthetic judge labels without human review, because that can teach the model to imitate a judge rather than improve underlying correctness.
