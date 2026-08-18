from __future__ import annotations

import argparse
import importlib.util
import sys
import time
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CV_MARKDOWN = ROOT / "content" / "cv" / "index.md"
CV_PDF = ROOT / "static" / "CV_Junle_ZHONG.pdf"
PDF_BUILDER = ROOT / "scripts" / "build_cv_pdf.py"


def timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S")


def rebuild(reason: str) -> None:
    module_name = "build_cv_pdf_dynamic"
    spec = importlib.util.spec_from_file_location(module_name, PDF_BUILDER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {PDF_BUILDER}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    module.build_pdf()
    print(f"[{timestamp()}] {reason}: updated {CV_PDF.relative_to(CV_MARKDOWN.parents[2])}", flush=True)


def watch(interval: float) -> None:
    if not CV_MARKDOWN.exists():
        raise FileNotFoundError(f"Cannot find {CV_MARKDOWN}")

    rebuild("initial build")
    last_mtimes = {
        CV_MARKDOWN: CV_MARKDOWN.stat().st_mtime,
        PDF_BUILDER: PDF_BUILDER.stat().st_mtime,
    }

    print(f"[{timestamp()}] watching {CV_MARKDOWN}", flush=True)
    print(f"[{timestamp()}] watching {PDF_BUILDER}", flush=True)
    print("Press Ctrl+C to stop.", flush=True)

    while True:
        try:
            changed = []
            for watched_path, last_mtime in last_mtimes.items():
                current_mtime = watched_path.stat().st_mtime
                if current_mtime != last_mtime:
                    last_mtimes[watched_path] = current_mtime
                    changed.append(watched_path.name)
            if changed:
                # Give editors a moment to finish writing the file.
                time.sleep(0.15)
                rebuild(f"change detected in {', '.join(changed)}")
            time.sleep(interval)
        except KeyboardInterrupt:
            print(f"\n[{timestamp()}] stopped.", flush=True)
            return


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate static/CV_Junle_ZHONG.pdf when content/cv/index.md changes.")
    parser.add_argument(
        "--interval",
        type=float,
        default=0.8,
        help="Polling interval in seconds. Default: 0.8",
    )
    args = parser.parse_args()
    watch(args.interval)


if __name__ == "__main__":
    main()
