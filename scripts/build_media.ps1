$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$mediaDir = Join-Path $projectRoot 'frontend/public/media'
New-Item -ItemType Directory -Force -Path $mediaDir | Out-Null
Add-Type -AssemblyName System.Speech
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speaker.SelectVoice('Microsoft Zira Desktop')
$speaker.Rate = -1
$lessons = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'content.json') -Raw | ConvertFrom-Json
foreach ($lesson in $lessons) {
  $idx = 0
  foreach ($seg in $lesson.segments) {
    $outPath = Join-Path $mediaDir ($lesson.id + '-' + $idx + '.wav')
    $speaker.SetOutputToWaveFile($outPath)
    $speaker.Speak($seg.en)
    $speaker.SetOutputToNull()
    $idx++
  }
}
$speaker.Dispose()
python (Join-Path $PSScriptRoot 'build_media.py')
