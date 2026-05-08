# ============================================================
#  Aluminum Cabinet Designer - Home Setup
#  Run once on your home PC.  Re-run is safe (idempotent).
# ============================================================
$ErrorActionPreference = "Stop"
$ProgressPreference    = "SilentlyContinue"

function Step($n, $msg) { Write-Host "`n[$n] $msg" -ForegroundColor Cyan }
function Ok($msg)       { Write-Host "  [OK] $msg"  -ForegroundColor Green }
function Warn($msg)     { Write-Host "  [!!] $msg"  -ForegroundColor Yellow }

# ------------------------------------------------------------ 1. Python
Step "1/5" "Checking Python..."
$pyOk = $false
try { $v = (& python --version) 2>&1; if ($v -match "Python 3") { Ok $v; $pyOk = $true } } catch {}
if (-not $pyOk) {
    Warn "Python not found. Installing via winget..."
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
    Warn "Open a NEW terminal after this script, then re-run to verify."
}

# ------------------------------------------------------------ 2. Git
Step "2/5" "Checking Git..."
try { $v = (& git --version); Ok $v } catch {
    Warn "Git missing. Installing via winget..."
    winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
}

# ------------------------------------------------------------ 3. OpenSCAD
Step "3/5" "Checking OpenSCAD Nightly..."
$openscad = "C:\Program Files\OpenSCAD (Nightly)\openscad.exe"
if (Test-Path $openscad) {
    Ok "Already installed at $openscad"
} else {
    Warn "Installing OpenSCAD Nightly via winget..."
    winget install -e --id OpenSCAD.OpenSCAD.Nightly --accept-source-agreements --accept-package-agreements
    if (-not (Test-Path $openscad)) {
        Warn "winget install failed. Manual download:"
        Warn "   https://files.openscad.org/snapshots/OpenSCAD-2025.09.07-x86-64-Installer.exe"
        Read-Host "Press ENTER after you've installed OpenSCAD"
    } else { Ok "Installed" }
}

# ------------------------------------------------------------ 4. NopSCADlib
Step "4/5" "Setting up NopSCADlib..."
# Find correct OpenSCAD libraries path (handle OneDrive redirection)
$libRoot = & $openscad --info 2>&1 | Select-String "User Library Path:" |
    ForEach-Object { ($_ -split ":\s+", 2)[1].Trim() -replace "/", "\" }
if (-not $libRoot) { $libRoot = "$env:USERPROFILE\Documents\OpenSCAD\libraries" }
Ok "Library path: $libRoot"

if (-not (Test-Path $libRoot)) { New-Item -ItemType Directory -Path $libRoot -Force | Out-Null }
$nopPath = Join-Path $libRoot "NopSCADlib"

if (Test-Path "$nopPath\lib.scad") {
    Ok "NopSCADlib already present"
} else {
    Write-Host "  Cloning NopSCADlib (~40 MB)..."
    git clone --depth 1 https://github.com/nophead/NopSCADlib.git $nopPath
    Ok "Cloned to $nopPath"
}

# Persist OPENSCADPATH so future sessions find the libs
[Environment]::SetEnvironmentVariable("OPENSCADPATH", $libRoot, "User")
$env:OPENSCADPATH = $libRoot
Ok "OPENSCADPATH set to $libRoot"

# ------------------------------------------------------------ 5. Verify
Step "5/5" "Running design pipeline to verify..."
Push-Location $PSScriptRoot
try {
    python design.py
    Ok "All good. Open cabinet.scad in OpenSCAD GUI to start designing."
    Write-Host ""
    Write-Host "Daily usage:" -ForegroundColor Magenta
    Write-Host "  1. Edit parameters at top of design.py (or cabinet.scad)"
    Write-Host "  2. python design.py        # regenerate everything"
    Write-Host "  3. Or open cabinet.scad in OpenSCAD GUI and press F5"
} catch {
    Warn "design.py failed. Check that Python is in PATH (open a new terminal)."
    Warn "Error: $_"
} finally { Pop-Location }
