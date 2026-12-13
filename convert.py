"""Convert legacy .doc/.ppt files to their modern equivalents with LibreOffice.

Legacy Office formats are OLE2 containers that python-docx / python-pptx cannot
read. The reliable, code-free way to open them is LibreOffice in headless mode:
it re-saves the file as .docx/.pptx, which the existing parsers then handle.

If LibreOffice is not installed the caller gets a clear message instead of a
cryptic failure; the Docker image ships it (see Dockerfile).
"""
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Tuple

import config

_TARGET = {".doc": ".docx", ".ppt": ".pptx"}


class ConversionError(Exception):
    """LibreOffice is missing, timed out, or could not read the file."""


def soffice() -> str:
    """Path to the `soffice` binary, or '' when LibreOffice is not installed."""
    return shutil.which(config.SOFFICE_PATH) or ""


def available() -> bool:
    return bool(soffice())


def to_modern(data: bytes, ext: str, timeout: int = 120) -> Tuple[bytes, str]:
    """Convert legacy bytes to modern bytes. Returns (data, new_ext)."""
    if ext not in _TARGET:
        raise ConversionError(f"Files ending in {ext} cannot be converted.")
    binary = soffice()
    if not binary:
        raise ConversionError(
            "Legacy .doc and .ppt files need LibreOffice to convert them. Install LibreOffice "
            "(so that `soffice` is on the PATH), or open the file and save it as .docx/.pptx, "
            "then upload that instead."
        )
    new_ext = _TARGET[ext]
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / f"input{ext}"
        src.write_bytes(data)
        outdir = Path(tmp) / "out"
        outdir.mkdir()
        try:
            proc = subprocess.run(
                [binary, "--headless", "--norestore", "--convert-to", new_ext.lstrip("."),
                 "--outdir", str(outdir), str(src)],
                capture_output=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            raise ConversionError(
                f"LibreOffice took longer than {timeout}s to convert this file. Try a smaller file."
            )
        produced = outdir / f"input{new_ext}"
        if proc.returncode != 0 or not produced.exists():
            raise ConversionError(
                "LibreOffice could not convert this file. It may be password-protected or damaged."
            )
        return produced.read_bytes(), new_ext
