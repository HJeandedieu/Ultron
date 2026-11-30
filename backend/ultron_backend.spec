from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules


backend_root = Path(SPECPATH)

hidden_imports = (
    collect_submodules("uvicorn")
    + collect_submodules("websockets")
    + collect_submodules("db.models")
)

analysis = Analysis(
    [str(backend_root / "launcher.py")],
    pathex=[str(backend_root)],
    binaries=[],
    datas=[
        (
            str(backend_root / "db" / "alembic"),
            "db/alembic",
        ),
    ],
    hiddenimports=hidden_imports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

python_archive = PYZ(analysis.pure)

executable = EXE(
    python_archive,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="ultron-backend",
    debug=False,
    strip=False,
    upx=False,
    console=True,
)

bundle = COLLECT(
    executable,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=False,
    name="ultron-backend",
)