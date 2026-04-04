"""
scripts/download_model.py — Download the default GGUF model for llama-cpp-python.

Default: Qwen2.5-3B-Instruct-Q4_K_M (~2 GB)
  - Excellent structured JSON output (best-in-class for its size)
  - Runs on CPU only; fits in 4 GB RAM with context window

Usage:
    python scripts/download_model.py                          # default model
    python scripts/download_model.py --model phi3             # Phi-3-mini (2.3 GB)
    python scripts/download_model.py --model mistral          # Mistral-7B (4.1 GB)
    python scripts/download_model.py --url <url> --out <path> # custom

After download, set in .env:
    LLM_PROVIDER=llamacpp
    LLAMACPP_MODEL_PATH=models/qwen2.5-3b-instruct-q4_k_m.gguf
"""

import argparse
import os
import sys
import urllib.request
from pathlib import Path

MODELS = {
    "qwen2.5-3b": {
        "url": (
            "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/"
            "qwen2.5-3b-instruct-q4_k_m.gguf"
        ),
        "out": "models/qwen2.5-3b-instruct-q4_k_m.gguf",
        "size": "~2.0 GB",
        "notes": "Best structured JSON output. Recommended default.",
    },
    "phi3": {
        "url": (
            "https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/"
            "Phi-3-mini-4k-instruct-q4.gguf"
        ),
        "out": "models/phi-3-mini-4k-instruct-q4.gguf",
        "size": "~2.3 GB",
        "notes": "Fast, low memory. Good instruction following.",
    },
    "mistral": {
        "url": (
            "https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF/resolve/main/"
            "mistral-7b-instruct-v0.2.Q4_K_M.gguf"
        ),
        "out": "models/mistral-7b-instruct-v0.2.q4_k_m.gguf",
        "size": "~4.1 GB",
        "notes": "Higher quality. Requires ~6 GB RAM.",
    },
}


def _progress_hook(count: int, block_size: int, total_size: int) -> None:
    downloaded = count * block_size
    if total_size > 0:
        pct = min(100, downloaded * 100 // total_size)
        bar = "█" * (pct // 2) + "░" * (50 - pct // 2)
        mb = downloaded / 1024 / 1024
        total_mb = total_size / 1024 / 1024
        sys.stdout.write(f"\r  [{bar}] {pct}%  {mb:.0f}/{total_mb:.0f} MB")
        sys.stdout.flush()
    else:
        mb = downloaded / 1024 / 1024
        sys.stdout.write(f"\r  {mb:.1f} MB downloaded...")
        sys.stdout.flush()


def download(url: str, out_path: str) -> None:
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)

    tmp_path = out_path + ".part"
    print(f"\n  Downloading → {out_path}")
    print(f"  Source: {url}\n")

    try:
        urllib.request.urlretrieve(url, tmp_path, reporthook=_progress_hook)
        print()
        os.rename(tmp_path, out_path)
        size_mb = Path(out_path).stat().st_size / 1024 / 1024
        print(f"\n  ✅ Saved to {out_path} ({size_mb:.0f} MB)")
    except KeyboardInterrupt:
        print("\n  Cancelled. Removing partial file.")
        if Path(tmp_path).exists():
            os.remove(tmp_path)
        sys.exit(1)
    except Exception as e:
        print(f"\n  ❌ Download failed: {e}")
        if Path(tmp_path).exists():
            os.remove(tmp_path)
        sys.exit(1)


def print_env_hint(out_path: str) -> None:
    print("\n  Add to your .env file:")
    print(f"    LLM_PROVIDER=llamacpp")
    print(f"    LLM_MODE=local-only")
    print(f"    LLAMACPP_MODEL_PATH={out_path}")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download GGUF model for llama-cpp-python")
    parser.add_argument(
        "--model",
        choices=list(MODELS.keys()),
        default="qwen2.5-3b",
        help="Preset model to download (default: qwen2.5-3b)",
    )
    parser.add_argument("--url", help="Custom model URL (use with --out)")
    parser.add_argument("--out", help="Custom output path (use with --url)")
    args = parser.parse_args()

    if args.url:
        if not args.out:
            print("Error: --out is required when using --url")
            sys.exit(1)
        url, out_path = args.url, args.out
    else:
        chosen = MODELS[args.model]
        url, out_path = chosen["url"], chosen["out"]
        print(f"\n  Model  : {args.model}")
        print(f"  Size   : {chosen['size']}")
        print(f"  Notes  : {chosen['notes']}")

    if Path(out_path).exists():
        size_mb = Path(out_path).stat().st_size / 1024 / 1024
        print(f"\n  ✅ Already exists: {out_path} ({size_mb:.0f} MB)")
        print_env_hint(out_path)
        sys.exit(0)

    download(url, out_path)
    print_env_hint(out_path)
