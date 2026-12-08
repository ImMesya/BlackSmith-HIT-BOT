param([string]$Python = "python")

$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $app = "BlackSmith-HIT-Bot"
    & $Python -m PyInstaller --noconfirm --clean --onedir --name $app `
        --hidden-import dxcam.processor._numpy_kernels main.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }

    $version = (& "dist/$app/$app.exe" --version).Split()[-1]
    if ($LASTEXITCODE -ne 0 -or $version -notmatch '^\d+\.\d+\.\d+$') {
        throw "The packaged executable did not return its version."
    }

    $notices = New-Item -ItemType Directory -Force -Path "dist/$app/Third-party licenses"
    $licenseScript = @'
import importlib.metadata as metadata
from pathlib import Path
import shutil
import sys

destination = Path(sys.argv[1])
for package in ('comtypes', 'dxcam', 'mss', 'numpy', 'PyInstaller'):
    distribution = metadata.distribution(package)
    for entry in distribution.files or ():
        if len(entry.parts) > 2 and entry.parts[1] == 'licenses':
            target = destination.joinpath(package, *entry.parts[2:])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(distribution.locate_file(entry), target)
shutil.copyfile(Path(sys.base_prefix) / 'LICENSE.txt', destination / 'Python.txt')
'@
    & $Python -c $licenseScript $notices.FullName
    if ($LASTEXITCODE -ne 0) { throw "Could not collect third-party notices." }

    Copy-Item -LiteralPath README.md -Destination "dist/$app/README.md"
    Copy-Item -LiteralPath assets -Destination "dist/$app/assets" -Recurse
    $zip = "dist/$app-$version-windows-x64.zip"
    Compress-Archive -LiteralPath "dist/$app" -DestinationPath $zip -Force
    $digest = (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash.ToLowerInvariant()
    "$digest  $(Split-Path -Leaf $zip)" | Set-Content -Encoding ascii -LiteralPath "$zip.sha256"
    Write-Host "Built $zip"
}
finally {
    Pop-Location
}
