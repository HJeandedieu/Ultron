[CmdletBinding()]
param(
    [string]$PythonExecutable = "python",
    [string]$BackendEnvironment = "backend/.build-venv",
    [switch]$SkipDependencyInstall
)
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
    function Invoke-Checked {
        param([string]$Executable, [string[]]$CommandArguments)
        & $Executable @CommandArguments
        if ($LASTEXITCODE -ne 0) {
            throw "$Executable failed with exit code $LASTEXITCODE."
        }
    }

    $environmentPath = [IO.Path]::GetFullPath((Join-Path $repoRoot $BackendEnvironment))
    $backendPython = Join-Path $environmentPath "Scripts/python.exe"
    if (!(Test-Path -LiteralPath $backendPython)) {
        if ($SkipDependencyInstall) { throw "Backend environment does not exist." }
        Invoke-Checked $PythonExecutable @("-m", "venv", $environmentPath)
    }
    Invoke-Checked $backendPython @("-c", "import sys; assert sys.version_info[:2] == (3, 13), 'Use Python 3.13 for this build lock'")
    if (!$SkipDependencyInstall) {
        Invoke-Checked $backendPython @("-m", "pip", "install", "-r", "backend/requirements-build.lock.txt")
        Invoke-Checked "npm.cmd" @("ci")
    }
    Invoke-Checked $backendPython @("-m", "pip", "check")
    Invoke-Checked $backendPython @("-m", "PyInstaller", "--clean", "--noconfirm", "--distpath", "backend/dist", "--workpath", "backend/build", "backend/ultron_backend.spec")
    if (!(Test-Path "backend/dist/ultron-backend/ultron-backend.exe")) {
        throw "Backend packaging did not produce an executable."
    }
    $started = Get-Date
    Invoke-Checked "npm.cmd" @("run", "tauri", "build", "--", "--bundles", "nsis")
    $installer = Get-ChildItem "src-tauri/target/release/bundle/nsis" -Filter "*-setup.exe" |
        Where-Object { $_.LastWriteTime -ge $started } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (!$installer) { throw "No fresh installer was produced." }
    Get-FileHash -LiteralPath $installer.FullName -Algorithm SHA256
    Write-Host "Test installer: $($installer.FullName)"
    Write-Host "No installation, Git commit, tag, push, or publication was performed."
} finally {
    Pop-Location
}
