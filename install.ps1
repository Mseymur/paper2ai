# Installs paper2ai on Windows, for people who do not use a terminal otherwise:
#   irm https://raw.githubusercontent.com/Mseymur/paper2ai/main/install.ps1 | iex
# The program goes into .paper2ai\program in your user folder, with a Python of its own. The icon goes into Documents\paper2ai,
# the start menu and, the first time, onto the desktop. Run the same line again to update.
function Install-Paper2AI {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'         # the progress bar makes downloads many times slower
    $ours = if ($env:PAPER2AI_HOME) { $env:PAPER2AI_HOME } else { Join-Path $HOME '.paper2ai' }
    $program = Join-Path $ours 'program'
    $source = if ($env:PAPER2AI_SOURCE) { $env:PAPER2AI_SOURCE } else { 'https://github.com/Mseymur/paper2ai/archive/refs/heads/main.zip' }
    $uv = Join-Path $program 'uv.exe'
    $python = Join-Path $program 'env\Scripts\python.exe'
    $app = Join-Path $program 'env\Scripts\paper2ai.exe'
    $kept = $env:UV_UNMANAGED_INSTALL, $env:UV_PYTHON_INSTALL_DIR, $env:UV_PYTHON_PREFERENCE
    $isFirst = -not (Test-Path $app)
    New-Item -ItemType Directory -Force $program | Out-Null
    Write-Host 'Installing paper2ai. This takes a minute or two. You need not do anything.'
    try {
        if (-not (Test-Path $uv)) {                  # uv, by Astral, fetches Python and the packages
            $env:UV_UNMANAGED_INSTALL = $program
            powershell -NoProfile -ExecutionPolicy Bypass -Command 'irm https://astral.sh/uv/install.ps1 | iex' | Out-Null
        }
        if (-not (Test-Path $uv)) { throw 'The installer uv could not be fetched. Are you online?' }
        $env:UV_PYTHON_INSTALL_DIR = Join-Path $program 'python'
        $env:UV_PYTHON_PREFERENCE = 'only-managed'
        if (-not (Test-Path $python)) {
            & $uv venv --quiet --python 3.12 (Join-Path $program 'env')
            if ($LASTEXITCODE) { throw 'Python could not be fetched. Are you online?' }
        }
        & $uv pip install --quiet --python $python --upgrade --reinstall-package paper2ai "paper2ai @ $source"
        if ($LASTEXITCODE) { throw 'paper2ai could not be installed. If it is open, press Quit on its page and try again.' }
    } finally {
        $env:UV_UNMANAGED_INSTALL, $env:UV_PYTHON_INSTALL_DIR, $env:UV_PYTHON_PREFERENCE = $kept
    }
    Write-Host 'paper2ai is installed. Its page opens now.'
    Start-Process (Join-Path $program 'env\Scripts\pythonw.exe') -ArgumentList '-m', 'paper2ai', 'app' -WorkingDirectory $HOME
    Start-Sleep 4                                    # the page first, so that the folder with the icon is the last thing seen
    Write-Host "`nHOW TO OPEN IT NEXT TIME"
    if ($isFirst) { & $app icon desktop } else { & $app icon }
    Write-Host 'You can close this window.'
}

Install-Paper2AI          # at the end, so that a download that breaks off runs nothing
