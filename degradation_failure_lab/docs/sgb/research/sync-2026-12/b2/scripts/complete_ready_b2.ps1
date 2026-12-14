$ErrorActionPreference = 'Stop'
$env:PYTHONUNBUFFERED = '1'
& 'D:\AS\AutoSkill-main\degradation_failure_lab\scripts\Invoke-ProjectCredential.ps1' -Action {
    & 'D:\anoconda1\python.exe' -X utf8 -B 'D:\ASdoc\2026-12-13_B2二十任务扩展\scripts\complete_ready_b2.py'
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}