# VR-Ready AI: Verification and Deployment in Virtual Reality

NN-VR studies the deployment path from NN-Dataset/PyTorch through ONNX to Unity inference. The checked-in Unity project uses **Unity 6000.6.5f1** and **Unity Inference Engine 2.6.1**, the Sentis successor, for Experiment B. The completion-aware Barracuda baseline is preserved in Git history.

The primary runtime entry point is `python -m ab.vr.experiment_b --help`. See [Experiment B setup and commands](#running-new-pipeline-work) to run one model or all six campaigns.

## Start here for project review

The [standalone NN-VR reproducibility repository](https://github.com/alisyed3505/nn-vr-reproducibility) hosts the retained evidence and verification scripts for **From Barracuda to Sentis: Completion-Aware Compatibility Across 1,762 Vision Models in Unity**. The standalone repository is **private pending public release**.

The [public artifact release v1.0.0](https://github.com/ABrain-One/nn-vr/releases/tag/paper-v1-arxiv) provides the downloadable archive and its checksum. The archive README documents how to run all 347 canonical checks offline and optionally reproduce the paper's tables and figures.

## Repository layout

```text
nn-vr/
├── ab/vr/                       # Python exporters, runners and experiment protocols
│   ├── experiment_a.py          # Completion-aware Barracuda protocol
│   ├── experiment_b.py          # Primary Unity 6 Inference Engine protocol
│   ├── inference_engine_runner.py
│   ├── onnx_exporter.py
│   └── onnx_validator.py
├── NNVRBenchmark/              # Unity Assets, Packages and ProjectSettings
├── scripts/                    # Shape helpers and historical setup/diagnostics
├── main.py                     # Legacy general pipeline CLI
├── requirements.txt            # Pipeline Python dependencies
└── EXPERIMENT_B_PROTOCOL.md    # Experiment B contract and campaign namespace
```

Private manuscript drafts, practicum sources, raw campaign statistics, model caches, generated Unity state, temporary files, local ZIP bundles and local copies of the reproducibility artifact are intentionally ignored.

## Experiment protocols

| Protocol | Unity/runtime | Completion endpoint | Source configuration |
|---|---|---|---|
| Experiment A | Unity 2022.3.62f3, Barracuda 3.0.2 | `Execute` → `PeekOutput` → `ToReadOnlyArray` | [Barracuda baseline commit](https://github.com/ABrain-One/nn-vr/tree/27cd3c2) |
| Experiment B | Unity 6000.6.5f1, Inference Engine 2.6.1 | `Schedule` → `PeekOutput` → `DownloadToArray` | Current `NNVRBenchmark/` and `ab/vr/experiment_b.py` |

Both protocols use five completed warm-ups and 20 completed measurements per backend, model-specific input shapes, FP32, and the opset-12/IR-7 export contract. Six runtime campaigns reuse one temporary export per model within an experiment. A retained export/validation outcome can propagate into the six records; these are not six independent exports.

Timing includes blocking host-output materialization. It is not isolated kernel timing or an application/XR frame-time measurement. Temporary ONNX artifacts were removed by the low-storage workflow, so byte-identical reuse between A and B cannot be verified. The standalone PyTorch comparison remains contextual because its measurement semantics differ.

See [Experiment B protocol](EXPERIMENT_B_PROTOCOL.md), [Experiment A timing notes](EXPERIMENT_A_TIMING_FIX.md), and the artifact provenance for the recorded controls and limitations.

## Running new pipeline work

The following setup and commands perform real downloads, exports and benchmarks.

### Python and model metadata

Use Python 3.10 or newer in a virtual environment:

```bash
python -m pip install -r requirements.txt
python -m pip install 'git+https://github.com/ABrain-One/nn-dataset.git'
python -c 'import ab.nn.nn; print("NN-Dataset import OK")'
```

`ab` is a namespace package shared with NN-Dataset. Model/checkpoint access and dataset downloads require the corresponding network access and storage. Select a PyTorch build appropriate for the intended hardware; these general pipeline dependencies are not a reconstruction of historically unrecorded framework versions.

### Unity 6 configuration

Install the exact editor recorded in [ProjectVersion.txt](NNVRBenchmark/ProjectSettings/ProjectVersion.txt), then open `NNVRBenchmark/` and resolve the packages declared in [manifest.json](NNVRBenchmark/Packages/manifest.json). The inference package is `com.unity.ai.inference@2.6.1`, accessed through `Unity.InferenceEngine`.

Set `UNITY_EDITOR_PATH` when the editor is installed outside the standard locations:

```bash
export UNITY_EDITOR_PATH=/absolute/path/to/Unity
```

The Experiment B runner supports an explicit editor path and standard platform installation paths. Its recorded benchmark environment remains Linux, forced Vulkan and a physical NVIDIA RTX 4090. The Unity benchmark intentionally checks that GPU/API contract. Configuring a different editor location does not make this a portable CPU-only benchmark or a new scientifically equivalent hardware setup.

Experiment B runs in the Unity editor on the workstation. The Unity installation scripts target the historical Unity 2022.3.62f3 Barracuda setup. The Android and ADB tools belong to the legacy workflow.

### Experiment B commands

Inspect options without running a model:

```bash
python -m ab.vr.experiment_b --help
```

Run one model in the separate validation namespace:

```bash
python -m ab.vr.experiment_b InceptionV3-1 --campaign inference_engine_opset12_completion_aware_validation
```

Run the established population across all six primary runtime campaigns:

```bash
python -m ab.vr.experiment_b --all --all-versions
```

The driver resumes from completed success and classified failure records. `--rerun` explicitly retries requested models for the current host. Each campaign keeps the `manifest.json` from its first invocation. Run one Experiment B process per checkout because Unity uses fixed staging paths. Use a separate checkout for an independent campaign with the same name.

### Recreating the Barracuda configuration

Use the historical baseline in a separate worktree instead of running Experiment A against the current Unity 6 project:

```bash
git worktree add ../nn-vr-barracuda 27cd3c2
```

That checkout retains the Unity 2022/Barracuda project and its corresponding runner. The current `main.py`, `unity_runner.py`, and Android helpers belong to the legacy workflow; they are not substitutes for the explicit Experiment B entry point.

## Result storage and repository hygiene

Experiment B writes primary per-model JSON records to:

```text
out/nn/stat/inference_engine_opset12_completion_aware_v1/ ... v6/
├── manifest.json
├── onnx/fp32/<model-configuration>/<host>.json
└── failed_benchmarks/<model>/<host>.json
```

The validation pilot uses its own `_validation` campaign. Failures are retained both in the per-model records and as host-specific copies. The driver writes per-model records for the requested repeats before deleting the shared temporary ONNX export and its sidecar. Each new record includes the outcome of that cleanup.

Flattened duration, minimum, and maximum fields remain integer nanoseconds. The flattened `cpu_std_dev` and `gpu_std_dev` fields remain in milliseconds for compatibility with the established NN-Dataset schema. The nested `unity.cpu` and `unity.gpu` timing samples and summaries use milliseconds.

Keep `Assets/`, `Packages/` and `ProjectSettings/` under version control. Unity `Library/`, generated IDE files, `_work/`, local environments and raw output trees are ignored. `.gitignore` preserves these local files; it does not delete them.

## Licensing

The repository code uses the [MIT License](LICENSE). The artifact's `LICENSE_NOTES.md` maps artifact-authored code to MIT and derived evidence and documentation to CC BY 4.0. Copied project-source snapshots retain their original notices. Its `CITATION.cff` provides the paper and artifact citation metadata. Both files are included in the public v1.0.0 archive.
