"""
setup.py for creating macOS application bundle
Run: python setup.py py2app
"""

from setuptools import setup

APP = ["gui.py"]
DATA_FILES = [(".", [".env"])]
OPTIONS = {
    "argv_emulation": False,
    "packages": ["discord", "requests", "dotenv", "asyncio", "tkinter"],
    "includes": ["discord.ext.commands", "_tkinter"],
    "excludes": ["matplotlib", "numpy", "scipy"],
    "plist": {
        "CFBundleName": "Discord Pomodoro Bot",
        "CFBundleDisplayName": "Discord Pomodoro Bot",
        "CFBundleIdentifier": "com.local.discord-pomodoro-bot",
        "CFBundleVersion": "1.0.0",
        "CFBundleShortVersionString": "1.0.0",
        "NSHighResolutionCapable": True,
    },
    "iconfile": None,  # Add .icns file path here if you have a custom icon
}

setup(
    name="Discord Pomodoro Bot",
    app=APP,
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
