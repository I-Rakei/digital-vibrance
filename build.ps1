# Builds the app with PyInstaller and then the installer with Inno Setup.
# The result is installer\DigitalVibranceSetup.exe
Set-Location $PSScriptRoot

if (-not (Test-Path .venv)) {
    python -m venv .venv
}
.\.venv\Scripts\python.exe -m pip install --quiet pyinstaller

.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --windowed --name "Digital Vibrance" --icon icon.ico --version-file version_info.txt --add-data "icon.ico;." vibrance.pyw
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed, see the messages above.' }

$compiler = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe",
    "${env:ProgramFiles}\Inno Setup 7\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $compiler) { throw 'Inno Setup not found. Run: winget install JRSoftware.InnoSetup' }

& $compiler installer.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed, see the messages above.' }
