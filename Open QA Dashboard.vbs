Dim path
path = CreateObject("Scripting.FileSystemObject").GetAbsolutePathName("nayax_qa_dashboard.html")
CreateObject("WScript.Shell").Run "explorer """ & path & """", 0
