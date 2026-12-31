Option Explicit

Dim fso, sh, scriptDir, appPath, portablePyW, pyExe, rc

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
appPath = scriptDir & "\teams_meeting_assistant.py"
portablePyW = scriptDir & "\portable_python\pythonw.exe"

If Not fso.FileExists(appPath) Then
    MsgBox "App file not found:" & vbCrLf & appPath, vbCritical, "Teams Stealth Assistant (Final)"
    WScript.Quit 1
End If

If fso.FileExists(portablePyW) Then
    pyExe = portablePyW
Else
    pyExe = ""
    rc = sh.Run("cmd /c where pythonw >nul 2>&1", 0, True)
    If rc = 0 Then
        pyExe = "pythonw"
    Else
        rc = sh.Run("cmd /c where python >nul 2>&1", 0, True)
        If rc = 0 Then pyExe = "python"
    End If
End If

If pyExe = "" Then
    MsgBox "portable_python\pythonw.exe missing and system Python not found.", vbCritical, "Teams Stealth Assistant (Final)"
    WScript.Quit 1
End If

sh.CurrentDirectory = scriptDir
sh.Run """" & pyExe & """ """ & appPath & """", 0, False
