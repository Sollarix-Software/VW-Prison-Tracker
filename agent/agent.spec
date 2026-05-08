# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec для Sollarix Log Agent
# PyInstaller 6.x совместимый

a = Analysis(
    ['agent/main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('config.example.yaml', '.'),
    ],
    hiddenimports=[
        # watchdog на Windows
        'watchdog.observers.winapi',
        'watchdog.observers.read_directory_changes',
        # httpx
        'httpx._transports.default',
        # pyyaml
        'yaml',
        # asyncio на Windows
        'asyncio.windows_events',
        'asyncio.windows_utils',
        # anyio
        'anyio',
        'anyio._backends._asyncio',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', 'unittest', 'test', 'distutils',
        'http.server', 'xmlrpc',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='sollarix-agent',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,          # без UPX — не нужен в пути
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,       # консоль — видно логи
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
