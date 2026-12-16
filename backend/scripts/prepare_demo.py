"""Create a writable demo workspace once, leaving the original fixture read-only."""
from contextlib import closing
from pathlib import Path
import sqlite3


def prepare(folder: Path):
    source = folder / "arthos.db"
    target = folder / "workspace.db"
    if target.exists():
        with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("SELECT id FROM merchants LIMIT 1")
        return
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
        original.execute("SELECT id FROM merchants LIMIT 1")
        with closing(sqlite3.connect(target)) as workspace:
            original.backup(workspace)


if __name__ == "__main__":
    prepare(Path(__file__).resolve().parents[1] / "data")
