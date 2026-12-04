# Cursed Local AI APK

This build produces an Android chat app backed by the llama.cpp Android native inference library. It has no remote inference endpoint and does not ask for a cloud API key.

The build workflow checks out a pinned upstream llama.cpp revision, applies the local app identifier and branding, restricts native binaries to arm64-v8a, disables Android backup, and builds the debug APK. The upstream project remains external to this repository to avoid copying a large native runtime source tree.

The app requires Android API 33 or newer. It is compatible at the API level with Android 14 (API 34) devices. The APK does not contain model weights. On first launch, use the folder button to select a GGUF model file from Downloads or other shared storage. The app copies the selected model to its private app storage and performs inference on the device. Keep enough free storage for both the source model and its private copy.

The trained LoRA adapter is not automatically included in the APK. After training and evaluation, merge the adapter into the base model and convert/quantize it to GGUF using the same llama.cpp revision. Then select that GGUF file inside the app. This separation avoids a very large APK and lets the model be replaced without reinstalling the app.

Build output is published as a GitHub Actions artifact named cursed-local-ai-debug-apk. Download it from the successful "Build Cursed Local AI APK" workflow run.
