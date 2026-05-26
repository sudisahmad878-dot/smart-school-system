"""
create_shortcut.py
==================
Creates a desktop shortcut for Smart School System.
- Double-clicking the icon starts the Flask server
- Browser opens automatically to the LOGIN page
- After login, you are redirected to the Dashboard

Run once:
    python create_shortcut.py

Requirements:
    pip install pywin32
"""

import os
import sys
import subprocess

# ── Install pywin32 if needed ─────────────────────────────────
try:
    import win32com.client
except ImportError:
    print("Installing pywin32 (required for shortcut creation)...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pywin32", "--quiet"])
    import win32com.client

# ── Get Desktop path (works even if OneDrive has moved it) ────
try:
    import winreg
    key = winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders"
    )
    desktop = winreg.QueryValueEx(key, "Desktop")[0]
    winreg.CloseKey(key)
except Exception:
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")

print(f"Desktop path: {desktop}")

# ── Project paths ─────────────────────────────────────────────
script_dir    = os.path.dirname(os.path.abspath(__file__))
run_py        = os.path.join(script_dir, "run.py")
ico_path      = os.path.join(script_dir, "smart_school.ico")
vbs_path      = os.path.join(script_dir, "launcher.vbs")
shortcut_path = os.path.join(desktop, "Smart School System.lnk")

if not os.path.exists(run_py):
    print(f"ERROR: run.py not found at {run_py}")
    input("Press Enter to exit...")
    sys.exit(1)

# ── Create the VBS silent launcher ───────────────────────────
# Opens browser to /login specifically — after login Flask
# redirects automatically to /dashboard
vbs_content = f"""' Smart School System - Silent Launcher
' Opens LOGIN page; Flask redirects to Dashboard after login.
Dim shell
Set shell = CreateObject("WScript.Shell")

' Start Flask server silently (no black window)
shell.Run "cmd /c cd /d ""{script_dir}"" && python run.py", 0, False

' Wait 3 seconds for server to start, then open LOGIN page
WScript.Sleep 3000
shell.Run "http://localhost:5000/login", 1, False

Set shell = Nothing
"""

with open(vbs_path, "w") as f:
    f.write(vbs_content)

print(f"Launcher script created: {vbs_path}")

# ── Pick icon ─────────────────────────────────────────────────
if os.path.exists(ico_path):
    icon = ico_path
else:
    # Fall back to a built-in Windows school/building icon
    icon = "C:\\Windows\\System32\\SHELL32.dll, 14"

# ── Create desktop shortcut ───────────────────────────────────
try:
    shell    = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortcut(shortcut_path)
    shortcut.TargetPath       = vbs_path
    shortcut.WorkingDirectory = script_dir
    shortcut.Description      = "Smart School System - Login & Dashboard"
    shortcut.IconLocation     = icon
    shortcut.save()

    print()
    print("=" * 55)
    print("  ✅  Shortcut created successfully!")
    print(f"      {shortcut_path}")
    print()
    print("  HOW IT WORKS:")
    print("  1. Double-click 'Smart School System' on Desktop")
    print("  2. Flask server starts silently in background")
    print("  3. Browser opens LOGIN page automatically")
    print("  4. Enter credentials → redirected to DASHBOARD")
    print()
    print("  Default login:  admin / Admin@123")
    print("=" * 55)

except Exception as e:
    # Fallback: create a .bat file on the Desktop instead
    print(f"Shortcut creation failed ({e})")
    print("Creating .bat launcher on Desktop instead...")

    bat_path = os.path.join(desktop, "Smart School System.bat")
    bat_content = f"""@echo off
title Smart School System
cd /d "{script_dir}"
echo Starting Smart School System...
start /B python run.py
timeout /t 3 /nobreak >nul
start http://localhost:5000/login
"""
    with open(bat_path, "w") as f:
        f.write(bat_content)

    print()
    print("=" * 55)
    print(f"  ✅  .bat launcher created on Desktop:")
    print(f"      {bat_path}")
    print()
    print("  Double-click it to start the system.")
    print("  Browser will open the LOGIN page.")
    print("=" * 55)

input("\nPress Enter to exit...")
