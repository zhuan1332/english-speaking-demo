$ErrorActionPreference = 'Stop'
$projectDir = Split-Path $PSScriptRoot -Parent
$credentialFile = Join-Path $env:LOCALAPPDATA 'CodexMysql\root-password.xml'
$secret = Import-Clixml -LiteralPath $credentialFile
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:MYSQL_ROOT_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    & "$projectDir\backend\.venv\Scripts\python.exe" "$projectDir\backend\migrate_users.py"
    if ($LASTEXITCODE -ne 0) { throw '数据库初始化失败。' }
} finally {
    Remove-Item Env:MYSQL_ROOT_PASSWORD -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    $secret.Dispose()
}
