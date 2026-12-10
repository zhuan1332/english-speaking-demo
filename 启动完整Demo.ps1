$ErrorActionPreference = 'Stop'
$backendDir = Join-Path $PSScriptRoot 'backend'
$pythonPath = Join-Path $backendDir '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw '请先安装 backend/requirements.txt 中的依赖。' }
$backendRunning = $false
try {
    $request = [System.Net.HttpWebRequest]::Create('http://127.0.0.1:8000/api/health')
    $request.Proxy = $null
    $request.Timeout = 3000
    $response = $request.GetResponse()
    $reader = [System.IO.StreamReader]::new($response.GetResponseStream())
    $health = $reader.ReadToEnd() | ConvertFrom-Json
    $reader.Dispose()
    $response.Dispose()
    if ($health.storage -eq 'mysql') { $backendRunning = $true }
} catch {}
if (-not $backendRunning) {
    $process = Start-Process -FilePath $pythonPath -ArgumentList '-m uvicorn app:app --host 127.0.0.1 --port 8000' -WorkingDirectory $backendDir -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'backend-output.log') -RedirectStandardError (Join-Path $PSScriptRoot 'backend-error.log') -PassThru
    $process.Id | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'backend.pid')
}
& (Join-Path $PSScriptRoot '启动前端.ps1')
Write-Output '完整 Demo 地址：http://127.0.0.1:5174/'
