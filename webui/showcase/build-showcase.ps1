#requires -Version 5.1
<#
    build-showcase.ps1 - record the book page reader showcase take end to end.

    1. starts the OCR engine (llama-server) and the app (Flask), waits for both
    2. drives the browser through the whole workflow while the compositor is
       screencast frame by frame
    3. turns the event log into a sound track
    4. muxes and encodes the final mp4, and extracts the poster frame

    Everything runs on the same machine as the recording. The app and engine
    have to answer /api/health and /health before the take opens, or the video
    shows an offline banner.

    Usage:
      powershell -NoProfile -ExecutionPolicy Bypass -File build-showcase.ps1
      powershell ... -OutDir C:\somewhere -PosterAt 30
#>

param(
  [string]$AppUrl = "http://127.0.0.1:18090",
  [string]$OutDir = "",
  [double]$PosterAt = 32.2,
  [switch]$KeepApp
)

$ErrorActionPreference = "Continue"
$demo = Split-Path -Parent $MyInvocation.MyCommand.Path
$webui = Split-Path -Parent $demo
$root = Split-Path -Parent $webui

$engineBin = "C:\Users\YourName\llama-cuda-new2\llama-server.exe"
$model = "D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf"
$mmproj = "D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf"
$imageFile = Join-Path $webui "fixtures\D_CHEM_86e0e8cb.png"

if (-not $OutDir) { $OutDir = Join-Path $demo "showcase-out" }
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null

$rawVideo = Join-Path $OutDir "raw.mp4"
$eventsFile = Join-Path $OutDir "events.json"
$audioFile = Join-Path $OutDir "audio.wav"
$finalVideo = Join-Path $OutDir "showcase.mp4"
$posterFile = Join-Path $OutDir "poster.jpg"
foreach ($stale in @($rawVideo, $eventsFile, $audioFile, $finalVideo, $posterFile)) {
  Remove-Item -LiteralPath $stale -Force -ErrorAction SilentlyContinue
}

# The engine must not be simulated: MOCK_ENGINE would fabricate the take.
Remove-Item Env:\MOCK_ENGINE -ErrorAction SilentlyContinue

Write-Host "== 1/4  starting the app ==" -ForegroundColor Cyan

# A stale server on the port will serve the take while the new one dies on
# "port in use", and a leftover one from an earlier run is worse than none.
# 8090 is deliberately not touched: another tool owns it.
foreach ($port in @(18090, 8085)) {
  $stale = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
  foreach ($p in @($stale)) {
    if ($p.OwningProcess) {
      Write-Host ("  clearing port {0} (PID {1})" -f $port, $p.OwningProcess)
      taskkill /PID $p.OwningProcess /T /F 2>&1 | Out-Null
    }
  }
}
Start-Sleep -Seconds 1

# ---------------------------------------------------------------- engine
$engineLog = Join-Path $OutDir "engine.log"
$engineErr = Join-Path $OutDir "engine.err.log"
$engineProc = $null
$engineStarted = $false
$health = $null
for ($i = 0; $i -lt 45; $i++) {
  try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8085/health" -TimeoutSec 3
    break
  } catch {
    $health = $null
    if ($i -eq 0) {
      Write-Host "  starting the OCR engine" -ForegroundColor Cyan
      $engineArgs = "-m `"$model`" --mmproj `"$mmproj`" -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 8192 -n 256 -np 1 --jinja --temp 0 --host 127.0.0.1 --port 8085"
      $engineProc = Start-Process -FilePath $engineBin -ArgumentList $engineArgs `
        -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $engineLog -RedirectStandardError $engineErr
      $engineStarted = $true
    }
    Start-Sleep -Seconds 2
  }
}
if ($health) {
  Write-Host "  engine up on 127.0.0.1:8085"
} else {
  Write-Host "  the engine did not come up - the recording will show it offline" -ForegroundColor Yellow
}

# ---------------------------------------------------------------- app
$env:WEBUI_PORT = "18090"
$webuiLog = Join-Path $OutDir "webui.log"
# "< nul" gives the server an empty stdin so it does not die with the wrapper.
$proc = Start-Process -FilePath "cmd.exe" `
  -ArgumentList "/c", "python app.py < nul > `"$webuiLog`" 2>&1" `
  -WorkingDirectory $webui -WindowStyle Hidden -PassThru

$up = $false
$uiHealth = $null
for ($i = 0; $i -lt 60; $i++) {
  try {
    $uiHealth = Invoke-RestMethod -Uri "$AppUrl/api/health" -TimeoutSec 3
    $up = $true
    break
  } catch {
    $uiHealth = $null
    Start-Sleep -Milliseconds 800
  }
}
if (-not $up) {
  Write-Host "  the app did not start; see $webuiLog" -ForegroundColor Red
  Get-Content -LiteralPath $webuiLog -Tail 20 -Encoding UTF8 -ErrorAction SilentlyContinue
  Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
  if ($engineStarted -and $engineProc) { Stop-Process -Id $engineProc.Id -Force -ErrorAction SilentlyContinue }
  Remove-Item Env:\WEBUI_PORT -ErrorAction SilentlyContinue
  exit 1
}
Write-Host ("  app up on {0} (engine {1})" -f $AppUrl, $uiHealth.engine)

try {
  Write-Host "== 2/4  recording the take ==" -ForegroundColor Cyan
  $env:APP_URL = $AppUrl
  $env:OUT_DIR = $OutDir
  $env:DEMO_IMAGE = $imageFile
  Push-Location $demo
  node record-showcase.mjs
  $recordExit = $LASTEXITCODE
  Pop-Location
  Remove-Item Env:\APP_URL, Env:\OUT_DIR, Env:\DEMO_IMAGE -ErrorAction SilentlyContinue
  if ($recordExit -ne 0) { Write-Host "  the recorder exited with $recordExit" -ForegroundColor Yellow }
  $captured = @(Get-ChildItem -LiteralPath (Join-Path $OutDir "frames") -Filter "*.jpg" -ErrorAction SilentlyContinue).Count
  if ($captured -lt 1) {
    Write-Host "  no frames captured - the recording failed" -ForegroundColor Red
    exit 1
  }
  Write-Host ("  captured {0} frames" -f $captured)

  Write-Host "== 3/4  building the sound track ==" -ForegroundColor Cyan
  python (Join-Path $demo "showcase-audio.py") $eventsFile $audioFile
  if (-not (Test-Path -LiteralPath $audioFile)) {
    Write-Host "  no audio - continuing without it" -ForegroundColor Yellow
  }

  Write-Host "== 4/4  encoding the deliverable ==" -ForegroundColor Cyan
  $frames = Join-Path $OutDir "frames"
  $frameCount = @(Get-ChildItem -LiteralPath $frames -Filter "*.jpg" -ErrorAction SilentlyContinue).Count
  if ($frameCount -lt 1) {
    Write-Host "  no frames captured - the recording failed" -ForegroundColor Red
    exit 1
  }
  # the frames are the record; the encode happens here, off the critical path
  & ffmpeg -y -framerate 30 -i (Join-Path $frames "f%06d.jpg") `
    -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p $rawVideo 2>&1 | Out-Null
  if (-not (Test-Path -LiteralPath $rawVideo)) {
    Write-Host "  the frame encode failed" -ForegroundColor Red
    exit 1
  }
  Write-Host ("  encoded {0} frames -> raw {1:N1} MB" -f $frameCount, ((Get-Item -LiteralPath $rawVideo).Length / 1MB))
  if (Test-Path -LiteralPath $audioFile) {
    & ffmpeg -y -i $rawVideo -i $audioFile `
      -map 0:v:0 -map 1:a:0 `
      -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p `
      -c:a aac -b:a 160k -ar 48000 -ac 2 `
      -movflags +faststart -shortest $finalVideo 2>&1 | Out-Null
  } else {
    & ffmpeg -y -i $rawVideo `
      -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p `
      -movflags +faststart $finalVideo 2>&1 | Out-Null
  }
  if (Test-Path -LiteralPath $finalVideo) {
    & ffmpeg -y -ss $PosterAt -i $finalVideo -frames:v 1 -q:v 2 $posterFile 2>&1 | Out-Null
  }
}
finally {
  if (-not $KeepApp) {
    taskkill /PID $proc.Id /T /F 2>&1 | Out-Null
    if ($engineStarted -and $engineProc) {
      taskkill /PID $engineProc.Id /T /F 2>&1 | Out-Null
    }
  }
  Remove-Item Env:\WEBUI_PORT -ErrorAction SilentlyContinue
}

if (Test-Path -LiteralPath $finalVideo) {
  $size = (Get-Item -LiteralPath $finalVideo).Length / 1MB
  $probe = & ffprobe -v error -show_entries format=duration -show_entries stream=width,height,r_frame_rate -of default=noprint_wrappers=1 $finalVideo 2>$null
  Write-Host ""
  Write-Host ("  showcase.mp4  {0:N1} MB" -f $size) -ForegroundColor Green
  $probe | ForEach-Object { "  $_" }
  if (Test-Path -LiteralPath $posterFile) {
    Write-Host ("  poster.jpg    {0:N0} KB (frame at {1:N1}s)" -f ((Get-Item -LiteralPath $posterFile).Length / 1KB), $PosterAt)
  }
} else {
  Write-Host "  encoding failed" -ForegroundColor Red
  exit 1
}
