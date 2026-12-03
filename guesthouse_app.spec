# -*- mode: python ; coding: utf-8 -*-
# Build with:  pyinstaller guesthouse_app.spec
# Output:      dist/GuesthouseApp/GuesthouseApp.exe  (folder build - faster startup,
#              and avoids --onefile's slow "unpack to temp folder" step every launch)

a = Analysis(
    ['desktop_app.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('app/templates', 'app/templates'),
        ('app/static/css', 'app/static/css'),
    ],
    hiddenimports=[
        'webview.platforms.edgechromium',
        'webview.platforms.winforms',
        'clr_loader',
        'flask_sqlalchemy',
        'flask_login',
        'flask_wtf',
        'flask_migrate',
        'email_validator',
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GuesthouseApp',
    debug=False,
    strip=False,
    upx=True,
    console=False,   # no black console window behind the app window
    icon=None,       # put a path to a .ico file here if you want a custom icon
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    name='GuesthouseApp',
)
