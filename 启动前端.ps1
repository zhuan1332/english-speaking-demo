$ErrorActionPreference = 'Stop'
$frontendDir = Join-Path $PSScriptRoot 'frontend'
$nodePath = (Get-Command node -ErrorAction SilentlyContinue).Source
if (-not $nodePath) {
  $nodePath = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
}
if (-not (Test-Path -LiteralPath $nodePath)) { throw '未找到 Node.js，请先安装 Node.js。' }
try {
  $request = [System.Net.HttpWebRequest]::Create('http://127.0.0.1:5174/')
  $request.Proxy = $null
  $request.Timeout = 2000
  $response = $request.GetResponse()
  $reader = [System.IO.StreamReader]::new($response.GetResponseStream())
  $page = $reader.ReadToEnd()
  $reader.Dispose()
  $response.Dispose()
  if ($page -like '*SpeakEasy*') { Write-Output 'SpeakEasy 已在运行：http://127.0.0.1:5174/'; return }
  throw '5174 端口已被其他服务占用。'
} catch {
  if ($_.Exception.Message -eq '5174 端口已被其他服务占用。') { throw }
}
$outLog = Join-Path $PSScriptRoot 'frontend-output.log'
$errLog = Join-Path $PSScriptRoot 'frontend-error.log'
$process = Start-Process -FilePath $nodePath -ArgumentList 'node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174' -WorkingDirectory $frontendDir -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru
$process.Id | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'frontend.pid')
Write-Output '前端正在后台启动：http://127.0.0.1:5174/'
