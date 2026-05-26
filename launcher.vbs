' Smart School System - Silent Launcher
' Opens LOGIN page; Flask redirects to Dashboard after login.
Dim shell
Set shell = CreateObject("WScript.Shell")

' Start Flask server silently (no black window)
shell.Run "cmd /c cd /d ""D:\smart_school_system\school_managment"" && python run.py", 0, False

' Wait 3 seconds for server to start, then open LOGIN page
WScript.Sleep 3000
shell.Run "http://localhost:5000/login", 1, False

Set shell = Nothing
