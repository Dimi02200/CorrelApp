# correlai.spec
# PyInstaller spec file — run with: pyinstaller correlai.spec

import os
block_cipher = None

a = Analysis(
    ['server.py'],
    pathex=['.'],
    binaries=[],
    # Bundle app.html as a data file so it's accessible at runtime
    datas=[('app.html', '.')],
    hiddenimports=[
        'flask',
        'flask_cors',
        'yfinance',
        'numpy',
        'pandas',
        'requests',
        'urllib3',
        'certifi',
        'charset_normalizer',
        'bs4',
        'lxml',
        'multitasking',
        'appdirs',
        'frozendict',
        'peewee',
        'platformdirs',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib', 'tkinter', 'PyQt5', 'PyQt6',
        'IPython', 'jupyter', 'notebook', 'scipy',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='CorrelApp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,          # shows a terminal window — set False to hide it
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,             # add 'correlai.ico' here if you have one
)
