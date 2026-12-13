"""Where uploads live on disk, and what their bytes really are.

Nothing here trusts the file extension. Every upload is checked against the
signature (magic bytes) of the format its name claims, so a renamed executable
or a half-written download is rejected with a clear message instead of being
handed to a parser. Original files are kept under
`<UPLOAD_DIR>/<user_id>/<uuid>.<ext>` so a document can always be downloaded
again exactly as it was uploaded.
"""
import hashlib
import io
import re
import uuid
import zipfile
from pathlib import Path
from typing import Optional, Tuple

import config


class FormatError(Exception):
    """Raised when the bytes do not match any supported document format."""


# ext -> (mime, kind).  `kind` groups the formats that share a container.
FORMATS = {
    ".pdf": ("application/pdf", "pdf"),
    ".docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"),
    ".pptx": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", "pptx"),
    ".doc": ("application/msword", "doc"),
    ".ppt": ("application/vnd.ms-powerpoint", "ppt"),
    ".txt": ("text/plain", "text"),
    ".md": ("text/markdown", "text"),
    ".markdown": ("text/markdown", "text"),
}

# Supported extensions, in the order they are shown to the user.
SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".pptx", ".doc", ".ppt", ".txt", ".md")

# OLE2 compound-file signature: legacy .doc/.ppt are both this container.
_OLE_SIG = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

# The internal part an OOXML (zip) package must contain to be its claimed type.
_ZIP_PARTS = {
    ".docx": "word/document.xml",
    ".pptx": "ppt/presentation.xml",
}

_UNSAFE = re.compile(r"[^\w.\- ]+", re.UNICODE)
_EXT_LABEL = "PDF, DOCX, PPTX, DOC, PPT, TXT or MD"


# --------------------------------------------------------------------- names
def sanitize_filename(name: str, ext: str) -> str:
    """Reduce a client-supplied filename to a safe base name (no directory parts)."""
    base = Path(name or "document").name                 # strips any ../ or C:\ prefix
    base = _UNSAFE.sub("_", base).strip(" ._")[:120]
    if not base or base == ext.lstrip("."):
        base = "document" + ext
    if not base.lower().endswith(ext):
        base = (base.rstrip(".") or "document") + ext
    return base


# ------------------------------------------------------------------- hashing
def sha256(data: bytes) -> str:
    """Hex sha256, used both for de-duplication and for a stable file identity."""
    return hashlib.sha256(data).hexdigest()


# ------------------------------------------------------- format verification
def sniff(data: bytes, filename: str) -> Tuple[str, str]:
    """Return (extension, mime) after checking the bytes match the claimed format.

    Raises FormatError with a message that is safe to show the user.
    """
    ext = Path(filename or "").suffix.lower()
    if ext not in FORMATS:
        raise FormatError(f"Unsupported file type. Upload a {_EXT_LABEL} file.")
    if not data:
        raise FormatError("The uploaded file is empty.")
    mime, kind = FORMATS[ext]
    if kind == "pdf":
        _check_pdf(data)
    elif kind in ("docx", "pptx"):
        _check_ooxml(data, ext)
    elif kind in ("doc", "ppt"):
        _check_ole(data, ext)
    else:
        _check_text(data)
    return ext, mime


def _check_pdf(data: bytes) -> None:
    if not data.startswith(b"%PDF-"):
        raise FormatError("This file does not start with %PDF, so it is not a real PDF.")


def _check_ooxml(data: bytes, ext: str) -> None:
    """A .docx/.pptx must be a zip package that contains its main part."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise FormatError(
            f"This {ext} file is not a valid Office file (expected a zip package). "
            "If it is an old .doc/.ppt, save it again in the modern format."
        )
    names = zf.namelist()
    wanted = _ZIP_PARTS[ext]
    if wanted not in names:
        looks_like = _other_ooxml(names)
        if looks_like:
            raise FormatError(f"This looks like a {looks_like} file renamed to {ext}. Rename it correctly and try again.")
        raise FormatError(f"This {ext} file is damaged: it is missing its content ({wanted}).")
    try:
        with zf.open(wanted) as f:
            f.read(1)
    except RuntimeError:
        raise FormatError("This file is password-protected. Remove the password and upload it again.")


def _other_ooxml(names) -> Optional[str]:
    """Name the OOXML type a mislabelled package really is, or None."""
    if any(n.startswith("word/") for n in names):
        return "DOCX (Word)"
    if any(n.startswith("ppt/") for n in names):
        return "PPTX (PowerPoint)"
    if any(n.startswith("xl/") for n in names):
        return "XLSX (Excel)"
    return None


def _check_ole(data: bytes, ext: str) -> None:
    """Legacy .doc/.ppt share the OLE2 container; tell them apart by stream name."""
    if not data.startswith(_OLE_SIG):
        raise FormatError(f"This is not a real legacy {ext} file.")
    if ext == ".doc" and "WordDocument".encode("utf-16-le") not in data:
        raise FormatError("This .doc file does not look like a Word document.")
    if ext == ".ppt" and "PowerPoint Document".encode("utf-16-le") not in data:
        raise FormatError("This .ppt file does not look like a PowerPoint presentation.")


def _check_text(data: bytes) -> None:
    if b"\x00" in data[:8192]:
        raise FormatError("This file looks like binary data, not plain text.")


# -------------------------------------------------------------------- storing
def user_dir(user_id: int) -> Path:
    return config.UPLOAD_DIR / str(user_id)


def save_upload(user_id: int, data: bytes, ext: str) -> Path:
    """Write an original upload to disk under a random name and return its path."""
    folder = user_dir(user_id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}{ext}"
    path.write_bytes(data)
    return path


def delete_upload(file_path: Optional[str]) -> None:
    """Best-effort removal of a stored original (missing files are fine)."""
    if not file_path:
        return
    try:
        Path(file_path).unlink()
    except OSError:
        pass
