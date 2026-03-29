Set objShell = CreateObject("WScript.Shell")
objShell.CurrentDirectory = Left(WScript.ScriptFullName, InStrRev(WScript.ScriptFullName, "\")) & "edans automation test 1"
objShell.Run "pythonw app.py", 0, False
Set objShell = Nothing
