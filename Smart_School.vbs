' Smart School System - Silent Launcher
' Double-click this to open your project with NO black window

Dim shell, projectDir

Set shell = CreateObject("WScript.Shell")

' Get the folder where this .vbs file is located
projectDir = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)

' Run the Flask server silently in background
shell.Run "cmd /c cd /d """ & projectDir & """ && pip install -r requirements.txt --quiet && start python run.py", 0, False

' Wait 1 second then open LOGIN page
WScript.Sleep 1000
shell.Run "http://localhost:5000/login", 1, False

Set shell = Nothing