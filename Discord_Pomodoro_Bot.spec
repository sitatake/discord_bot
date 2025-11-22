# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_dynamic_libs
import shutil
import os

# Collect PyNaCl binary dependencies
nacl_binaries = collect_dynamic_libs('nacl')

# Add FFmpeg binary to the bundle
ffmpeg_binaries = []
ffmpeg_path = shutil.which('ffmpeg')
if ffmpeg_path:
    # Bundle FFmpeg as 'ffmpeg' in the root of the bundle
    ffmpeg_binaries = [(ffmpeg_path, '.')]
    print(f"INFO: FFmpeg found at {ffmpeg_path} - will be bundled with the app")
else:
    print("WARNING: FFmpeg not found. Audio playback will require system FFmpeg.")

# Combine all binaries
all_binaries = nacl_binaries + ffmpeg_binaries

# Explicitly list all voice files for reliable bundling (macOS BUNDLE workaround)
voice_files = [
    ('assets/voices/zundamon/work_start.wav', 'assets/voices/zundamon'),
    ('assets/voices/zundamon/break_start.wav', 'assets/voices/zundamon'),
    ('assets/voices/zundamon/stop.wav', 'assets/voices/zundamon'),
]

print("INFO: Voice files to bundle:")
for src, dest in voice_files:
    if os.path.exists(src):
        file_size = os.path.getsize(src)
        print(f"  ✓ {src} ({file_size:,} bytes)")
    else:
        print(f"  ✗ MISSING: {src}")

a = Analysis(
    ['gui.py'],
    pathex=[],
    binaries=all_binaries,
    datas=[
        ('.env', '.'),
    ] + voice_files,
    hiddenimports=[
        'discord.ext.commands',
        'nacl',
        'nacl.secret',
        'nacl.utils',
        'nacl.bindings',
        '_cffi_backend',
    ],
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
    [],
    exclude_binaries=True,  # onedir形式に変更
    name='Discord_Pomodoro_Bot',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Discord_Pomodoro_Bot',
)

app = BUNDLE(
    coll,
    name='Discord_Pomodoro_Bot.app',
    icon=None,
    bundle_identifier=None,
)
