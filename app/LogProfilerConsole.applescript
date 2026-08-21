-- Applet do LogProfiler Console.
-- Aceita arquivos arrastados sobre o icone e tambem "Abrir com".

on run
	try
		set theFile to choose file with prompt "Selecione o console.log do AppServer"
		analyzeOne(theFile)
	on error number -128
		-- usuario cancelou
	end try
end run

on open theFiles
	repeat with f in theFiles
		analyzeOne(f)
	end repeat
end open

on analyzeOne(theFile)
	set logPath to POSIX path of theFile
	set appPath to POSIX path of (path to me)
	set tool to appPath & "Contents/Resources/analyze.py"
	try
		set outPath to do shell script ¬
			"/usr/bin/python3 " & quoted form of tool & " " & quoted form of logPath
		do shell script "open " & quoted form of outPath
	on error errMsg
		display dialog "Nao consegui analisar o log." & return & return & errMsg ¬
			buttons {"OK"} default button 1 with icon stop
	end try
end analyzeOne
