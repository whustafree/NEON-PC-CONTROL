# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['installer/installer.py'],
    pathex=[],
    binaries=[],
    datas=[('build/NEON-PC-CONTROL.exe', 'assets'), ('build/NEON-PC-CONTROL.apk', 'assets'), ('vendor/LibreHardwareMonitor', 'assets/LibreHardwareMonitor'), ('usb', 'assets/usb'), ('docs', 'assets/docs'), ('instalar_sensores.bat', 'assets'), ('README.md', 'assets'), ('version.txt', 'assets')],
    hiddenimports=['comtypes.client', 'tkinter'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='NEON-PC-CONTROL-Setup',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['build/neon.ico'],
)
