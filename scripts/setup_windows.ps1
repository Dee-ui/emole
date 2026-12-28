# setup_windows.ps1: set Emole up for local mode on a Windows computer, step by step.
# Started by setup_windows.bat (double-click it). Safe to run again: finished steps are skipped.
# Step 4 group 3, decision E-146 and E-162. Kept to plain ASCII so every Windows PowerShell reads it.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Name = "Emol" + [char]0x00E9
$Py = Join-Path $Root ".venv\Scripts\python.exe"

function Say($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Green }
function Ask($question) {
    $answer = Read-Host "$question [Y/n]"
    return ($answer -eq "" -or $answer -match "^[Yy]")
}
function Stop-Setup($text) { Write-Host ""; Write-Host $text -ForegroundColor Yellow; exit 1 }

Write-Host "Setting up $Name on this computer. It takes 10 to 30 minutes, mostly downloads."
Write-Host "Nothing you ask her will leave this computer once she is set up."

# 1. Python 3.11 (the voice libraries do not support newer versions yet)
Say "1/7 Checking for Python 3.11"
$HasPy = $false
try { & py -3.11 --version | Out-Null; $HasPy = ($LASTEXITCODE -eq 0) } catch { $HasPy = $false }
if (-not $HasPy) {
    $HasWinget = [bool](Get-Command winget -ErrorAction SilentlyContinue)
    if ($HasWinget -and (Ask "Python 3.11 is not installed. Install it now with winget?")) {
        winget install --id Python.Python.3.11 -e --accept-source-agreements --accept-package-agreements
        Stop-Setup "Python is installed. Close this window and double-click setup_windows.bat again."
    }
    Stop-Setup "Please install Python 3.11 from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this again."
}

# 2. The project's own Python environment (.venv), so nothing else on the computer changes
Say "2/7 Making the project's Python environment (.venv)"
if (-not (Test-Path $Py)) { & py -3.11 -m venv .venv }
& $Py -m pip install --upgrade pip --quiet

# 3. The libraries
Say "3/7 Installing the libraries (a few minutes)"
& $Py -m pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) { Stop-Setup "Installing the libraries failed. Check the internet connection and run this again." }

# 4. Settings: local mode, nothing secret needed
Say "4/7 Settings (.env)"
if (-not (Test-Path ".env")) {
    (Get-Content ".env.example") -replace "^EMOLE_MODE=.*$", "EMOLE_MODE=local" | Set-Content ".env" -Encoding UTF8
    Write-Host "Made .env in local mode."
} else {
    Write-Host ".env is already there; left as it is."
}

# 5. The data (built from the copy that comes with the project, no download)
Say "5/7 Building the database"
if (-not (Test-Path "data\emole.duckdb")) {
    & $Py scripts\build_data.py --from-snapshot
} else {
    Write-Host "The database is already built."
}

# 6. The model that answers (Ollama, on this computer)
Say "6/7 The answering model (Ollama with Qwen 2.5 7B, about 4.7 GB)"
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    ollama pull qwen2.5:7b-instruct
} else {
    Write-Host "Ollama is not installed. Get it from https://ollama.com/download (or: winget install Ollama.Ollama)," -ForegroundColor Yellow
    Write-Host "then run:  ollama pull qwen2.5:7b-instruct" -ForegroundColor Yellow
}

# 7. Her voice (optional, about 1 GB)
Say "7/7 Her voice on this computer (optional)"
if (Ask "Install her voice, so she can listen and speak with no internet? (about 1 GB)") {
    & $Py -m pip install -r requirements-voice.txt --quiet
    & $Py scripts\download_models.py
} else {
    Write-Host "Skipped. She will use your browser's own voices instead. Run this setup again to add it later."
}

# A desktop shortcut that starts her and opens the browser
$Desktop = [Environment]::GetFolderPath("Desktop")
$Shell = New-Object -ComObject WScript.Shell
$Link = $Shell.CreateShortcut((Join-Path $Desktop "$Name.lnk"))
$Link.TargetPath = Join-Path $Root "start_emole.bat"
$Link.WorkingDirectory = $Root
$Link.Description = "Start $Name, expert on Movement, Output, Life and Energy"
$Link.Save()

Say "Done"
Write-Host "Double-click '$Name' on your desktop to start her. Her page opens in your browser."
Write-Host "Keep the black window open while you use her; close it to stop her."
