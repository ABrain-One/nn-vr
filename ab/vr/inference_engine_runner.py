"""Unity 6 / Inference Engine invocation isolated to Experiment B."""

from __future__ import annotations

import json
import os
import platform
import shutil
import signal
import socket
import subprocess
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent.parent


def _resolve_unity_executable() -> Path:
    """Honor an explicit editor path and preserve the recorded Linux setup."""
    override = os.environ.get("UNITY_EDITOR_PATH")
    if override:
        return Path(override).expanduser().resolve()
    version = "6000.6.5f1"
    system = platform.system()
    if system == "Windows":
        return Path(r"C:\Program Files\Unity\Hub\Editor") / version / "Editor" / "Unity.exe"
    if system == "Darwin":
        return Path("/Applications/Unity/Hub/Editor") / version / "Unity.app" / "Contents" / "MacOS" / "Unity"
    editor_root = Path.home() / "Unity" / "Hub" / "Editor" / version
    candidates = (editor_root / "Unity", editor_root / "Editor" / "Unity")
    return next((path for path in candidates if path.is_file()), candidates[0])


UNITY_EXE = _resolve_unity_executable()
UNITY_PROJECT = ROOT_DIR / "NNVRBenchmark"
UNITY_MODELS_DIR = UNITY_PROJECT / "Assets" / "Models"
UNITY_RESULTS_DIR = UNITY_PROJECT / "Assets" / "Results"


def get_device_type() -> str:
    """Use the same Linux hostname result-key convention as Experiment A."""
    return socket.gethostname()


def clear_model_assets() -> None:
    # Unity creates a .meta file next to every copied ONNX asset. Remove only
    # the known transient model and its metadata, never arbitrary project data.
    for filename in (
        "model.onnx", "model.onnx.meta", "model.onnx.data", "model.onnx.data.meta",
        "model_input_shape.json", "model_input_shape.json.meta",
    ):
        (UNITY_MODELS_DIR / filename).unlink(missing_ok=True)


def _signal_unity(process: subprocess.Popen, *, force: bool) -> None:
    try:
        if platform.system() == "Windows":
            if force:
                process.kill()
            else:
                process.terminate()
        else:
            os.killpg(process.pid, signal.SIGKILL if force else signal.SIGTERM)
    except ProcessLookupError:
        pass


def run_unity_benchmark(onnx_path: Path, input_shape: tuple[int, ...], timeout_sec: float = 300.0) -> dict:
    """Copy one temporary ONNX artifact into B's Unity project and benchmark it."""
    if not UNITY_EXE.is_file():
        raise FileNotFoundError(f"Unity 6 executable not found: {UNITY_EXE}")
    onnx_path = onnx_path.resolve()
    if not onnx_path.is_file():
        raise FileNotFoundError(onnx_path)

    UNITY_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    UNITY_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    clear_model_assets()
    target_onnx = UNITY_MODELS_DIR / "model.onnx"
    shutil.copy2(onnx_path, target_onnx)
    (UNITY_MODELS_DIR / "model_input_shape.json").write_text(
        json.dumps({"shape": list(input_shape)}) + "\n", encoding="utf-8"
    )
    data_file = onnx_path.with_suffix(".onnx.data")
    if data_file.is_file():
        shutil.copy2(data_file, UNITY_MODELS_DIR / "model.onnx.data")

    result_file = UNITY_RESULTS_DIR / "_results.json"
    result_file.unlink(missing_ok=True)

    command = [
        str(UNITY_EXE),
        "-batchmode",
        "-force-vulkan",
        "-projectPath", str(UNITY_PROJECT),
        "-executeMethod", "BenchmarkCLI.RunBenchmark",
        "-quit",
    ]
    print("RUNNING UNITY 6 INFERENCE ENGINE BENCHMARK...", flush=True)
    print(" ".join(command), flush=True)
    environment = os.environ.copy()
    nvidia_icd = Path("/usr/share/vulkan/icd.d/nvidia_icd.json")
    if platform.system() == "Linux" and nvidia_icd.is_file():
        environment.setdefault("VK_ICD_FILENAMES", str(nvidia_icd))
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=environment,
        start_new_session=(platform.system() != "Windows"),
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout_sec)
    except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
        _signal_unity(process, force=False)
        try:
            process.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            pass
        finally:
            # The editor may exit before another process in its group does.
            _signal_unity(process, force=True)
            process.wait()
            process.stdout.close()
            process.stderr.close()
        if isinstance(exc, KeyboardInterrupt):
            raise
        raise RuntimeError(f"Unity 6 benchmark timed out after {timeout_sec:g} seconds") from exc

    if stdout:
        print("UNITY STDOUT:\n" + stdout, flush=True)
    if stderr:
        print("UNITY STDERR:\n" + stderr, flush=True)
    if process.returncode != 0:
        raise RuntimeError(f"Unity 6 exited with code {process.returncode}")

    if not result_file.is_file():
        raise RuntimeError("No Unity 6 results JSON found.")
    try:
        return json.loads(result_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid Unity 6 result JSON: {result_file}") from exc
