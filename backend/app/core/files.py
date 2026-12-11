from pathlib import Path


UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"


def save_upload(pdf_bytes: bytes, filename: str) -> Path:
    safe_name = Path(filename.replace("\\", "/")).name.strip()
    if not safe_name or safe_name in {".", ".."}:
        safe_name = "contract.pdf"
    destination_dir = Path(UPLOAD_DIR)
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / safe_name
    version = 1
    while destination.exists():
        destination = destination_dir / f"{Path(safe_name).stem}_{version}{Path(safe_name).suffix}"
        version += 1
    destination.write_bytes(pdf_bytes)
    return destination
