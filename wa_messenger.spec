# -*- mode: python ; coding: utf-8 -*-
# ════════════════════════════════════════════════════════════════
#  wa_messenger.spec  —  PyInstaller build specification
#
#  Usage (run from project root in your virtual-env):
#
#    pyinstaller wa_messenger.spec
#
#  Output:  dist/WA_Bulk_Messenger/WA_Bulk_Messenger.exe
#           (a folder-based build; see note below on --onefile)
#
#  NOTE: A --onedir build is strongly recommended for Selenium
#  apps because --onefile re-extracts to a TEMP folder on every
#  launch, which can confuse Chrome's user-data-dir paths.
# ════════════════════════════════════════════════════════════════

from PyInstaller.utils.hooks import collect_all, collect_data_files

# Collect *all* CustomTkinter assets (themes, images, fonts)
ctk_datas, ctk_binaries, ctk_hidden = collect_all('customtkinter')

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=ctk_binaries,
    datas=ctk_datas + [
        # Bundle the application sub-packages so imports resolve
        ('ui',    'ui'),
        ('core',  'core'),
        ('utils', 'utils'),
    ],
    hiddenimports=ctk_hidden + [
        # ── Data stack ──────────────────────────────────
        'pandas',
        'pandas._libs.tslibs.np_datetime',
        'pandas._libs.tslibs.nattype',
        'pandas._libs.tslibs.timedeltas',
        'openpyxl',
        'openpyxl.cell._writer',
        'openpyxl.styles.stylesheet',
        'xlrd',
        # ── Selenium / WebDriver ─────────────────────────
        'selenium',
        'selenium.webdriver',
        'selenium.webdriver.chrome',
        'selenium.webdriver.chrome.service',
        'selenium.webdriver.chrome.options',
        'selenium.webdriver.common.by',
        'selenium.webdriver.common.keys',
        'selenium.webdriver.support.ui',
        'selenium.webdriver.support.expected_conditions',
        'selenium.common.exceptions',
        'webdriver_manager',
        'webdriver_manager.chrome',
        'webdriver_manager.core.utils',
        # ── Image / GUI support ──────────────────────────
        'PIL',
        'PIL.Image',
        'PIL.ImageTk',
        'PIL.ImageDraw',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Strip unused heavy packages to reduce .exe size
        'matplotlib', 'scipy', 'numpy', 'IPython',
        'jupyter', 'notebook', 'pytest', 'docutils',
        'tkinter.test', 'unittest',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zlib, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='WA_Bulk_Messenger',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,              # ← No black console window on Windows
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon='assets/icon.ico',   # ← Uncomment after adding a .ico file
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='WA_Bulk_Messenger',
)
