import shutil
import uuid
from pathlib import Path
from app.config import ensure_temp_root
from app.utils.log import get_logger

logger = get_logger(__name__)


def make_workspace() -> Path:
    root = ensure_temp_root()
    path = root / f"run-{uuid.uuid4().hex}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def remove_workspace(path: Path | None) -> None:
    if not path or not Path(path).exists():
        return
    shutil.rmtree(path, ignore_errors=True)
    if Path(path).exists():
        logger.warning("cleanup incomplete name=%s", Path(path).name)
