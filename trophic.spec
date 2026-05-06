# PyInstaller spec — build with: pyinstaller trophic.spec
# Produces a single-folder Windows app under dist/trophic/.
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

a = Analysis(
    ['src/trophic/__main__.py'],
    pathex=['src'],
    binaries=[],
    datas=[('assets', 'assets')],
    hiddenimports=collect_submodules('trophic'),
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='trophic',
    debug=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='trophic',
)
