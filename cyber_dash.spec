# Build natively on the target Pi OS/architecture: python -m PyInstaller cyber_dash.spec
from pathlib import Path

root = Path(SPECPATH)
a = Analysis(
    [str(root / "main.py")],
    pathex=[str(root)],
    datas=[
        (str(root / "settings.toml"), "."),
        (str(root / "assets/oni.png"), "assets"),
        (str(root / "assets/maps/albuquerque.json.gz"), "assets/maps"),
    ],
    excludes=["numpy", "tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="cyber_dash",
          console=True, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="cyber_dash", upx=False)
