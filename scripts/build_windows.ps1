param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command failed ($LASTEXITCODE)" }
}
Invoke-Checked $Python @('-m','pip','install','-e','.[package]')
Invoke-Checked 'cmake' @('-S','.','-B','build/package','-G','Visual Studio 17 2022','-A','x64','-DRENDERER_CUDA=OFF','-DRENDERER_OPENMP=OFF','-DRENDERER_STATIC_MSVC=ON')
Invoke-Checked 'cmake' @('--build','build/package','--config','Release')
Invoke-Checked $Python @('-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed','--name','RenderStudio','--add-data','assets/bottle.obj:assets','--add-data','assets/cube.obj:assets','--add-binary','build/package/bin/Release/renderer_cpu.dll:native','main.py')
# Verify the executable can render without the Python interpreter or source tree.
$exe = (Resolve-Path 'dist/RenderStudio.exe').Path
$tempDir = Join-Path ([System.IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $tempDir | Out-Null
try {
    foreach ($backend in @('reference','native','auto')) {
        $p = Start-Process -FilePath $exe -WorkingDirectory $tempDir -ArgumentList "--backend $backend --render $backend.png --width 128 --height 128" -PassThru -Wait
        if ($p.ExitCode -ne 0 -or -not (Test-Path (Join-Path $tempDir "$backend.png"))) { throw "Smoke test failed: $backend" }
    }
    $p = Start-Process -FilePath $exe -WorkingDirectory $tempDir -ArgumentList '--backend native --color EB8C00 --render material.png --width 128 --height 128' -PassThru -Wait
    if ($p.ExitCode -ne 0 -or -not (Test-Path (Join-Path $tempDir 'material.png'))) { throw 'Native material smoke failed' }
    $p = Start-Process -FilePath $exe -WorkingDirectory $tempDir -ArgumentList '--diagnostics hardware.json' -PassThru -Wait
    if ($p.ExitCode -ne 0) { throw 'Diagnostics failed' }
    $info = Get-Content (Join-Path $tempDir 'hardware.json') -Raw | ConvertFrom-Json
    if ($info.auto -ne 'native' -or -not $info.backends.native.custom_material) { throw 'Native v2 backend not packaged' }
    New-Item -ItemType Directory -Force -Path artifacts | Out-Null
    Copy-Item (Join-Path $tempDir 'hardware.json') artifacts/
    Copy-Item (Join-Path $tempDir '*.png') artifacts/
} finally { Remove-Item -Recurse -Force $tempDir }
Get-FileHash $exe -Algorithm SHA256 | Format-List
$hash = (Get-FileHash $exe -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  RenderStudio.exe" | Set-Content -Encoding ascii dist/SHA256SUMS.txt
