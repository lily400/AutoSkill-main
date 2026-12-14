[CmdletBinding()]
param(
 [Parameter(Mandatory)][ValidateSet('Probe','Freeze','Activate','Launch')][string]$Phase,
 [Parameter(Mandatory)][string]$Plan,
 [Parameter(Mandatory)][ValidatePattern('^[A-Za-z][A-Za-z0-9]+$')][string]$Task,
 [string]$Attempt='probe01',[string]$Grant,
 [string]$ContractSha,[string]$ApplicationSha,[string]$GrantSha
)
$ErrorActionPreference='Stop'
$OutputEncoding=[Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding=$OutputEncoding
$lab=Split-Path (Split-Path $PSScriptRoot)
$planPath=(Resolve-Path -LiteralPath $Plan).Path
$cfg=Get-Content -Raw -Encoding UTF8 -LiteralPath $planPath | ConvertFrom-Json
$row=$cfg.tasks.PSObject.Properties[$Task].Value
if (-not $row.experiment_id -or $row.experiment_id -notmatch '^csp-[a-z0-9-]+$' -or
    $row.task_id -notmatch '^[a-z0-9_-]+$') {throw 'Invalid batch selection'}
$work=Split-Path $planPath
if ((Split-Path $work -Leaf) -eq 'evidence') {$work=Split-Path $work}
$old='D:\ASdoc\2026-12-10_第一轮剩余三个任务联合修复实验启动审计'
$oldref='D:\ASdoc\2026-12-10_Referee第一轮联合修复实验最终启动门禁'
$archive='D:\ASdoc\2026-12-09_第一轮归档与多缺陷联合修复'
$prior='D:\ASdoc\2026-12-13_Capacity与Monitoring联合修复离线推进'
$sdkHome='D:\ASdoc\2026-12-10_Referee第一轮联合修复真实AB执行与诊断\evidence'
$runnerPolicy=Join-Path $oldref 'package/runner_policy.json'
$guard=Join-Path $prior 'scripts/paired_wire_guard.py'
$sdk=Join-Path $sdkHome 'sdk_identity.json'
$policy=Join-Path $prior 'drafts/native_gate_scopes.json'
$dest=Join-Path $lab "runs/eval/sgb/$($row.task_id)/$($row.experiment_id)"
$stack='sha256:8326adaa60a40c4dac1aa2f86daa9593d6c0e682cb49da565cc3919d0459c5ec'
function LinuxPath([string]$item) {
    if (!$item.StartsWith('D:\',[StringComparison]::OrdinalIgnoreCase)) {throw "Outside admitted drive: $item"}
    return '/run/desktop/mnt/host/d/'+$item.Substring(3).Replace('\','/')
}
function AssertHash([string]$item,[string]$sha) {
    if ($sha -notmatch '^[a-f0-9]{64}$' -or (Get-FileHash -Algorithm SHA256 -LiteralPath $item).Hash -ne $sha) {
        throw "Asset hash changed: $item"
    }
}
$project=LinuxPath $lab
$workLinux=LinuxPath $work
$src=LinuxPath 'D:\AS\AutoSkill-main\AutoSkill-main'
$planLinux=LinuxPath $planPath
$out=LinuxPath $dest
if ($Phase -in @('Activate','Launch')) {
    if (-not $row.release) {throw 'Experiment lacks a frozen release'}
    AssertHash (Join-Path $dest 'skill_use_contract.json') $ContractSha
    AssertHash (Join-Path $dest 'authorization_request.json') $ApplicationSha
    AssertHash $Grant $GrantSha
    $grantLinux=LinuxPath ((Resolve-Path -LiteralPath $Grant).Path)
    $grantRecord=Get-Content -Raw -Encoding UTF8 -LiteralPath $Grant | ConvertFrom-Json
    $message=$grantRecord.authorization_message.path
    AssertHash $message $grantRecord.authorization_message.sha256
    $msgLinux=LinuxPath ((Resolve-Path -LiteralPath $message).Path)
}
if ($Phase -eq 'Probe') {
    if ($Attempt -notmatch '^probe[0-9]+$') {throw 'Use a fresh numbered offline probe'}
    $evidenceRoot=Join-Path $work "evidence/native/$Attempt/$Task"
    if (Test-Path -LiteralPath $evidenceRoot) {throw 'Offline probe single use'}
    [IO.Directory]::CreateDirectory($evidenceRoot) | Out-Null
}
if ($Phase -eq 'Freeze') {
    if ($row.reused_native_receipt) {
        $attestation=$row.reused_native_receipt.path
        AssertHash $attestation $row.reused_native_receipt.sha256
    } else {
        if ($Attempt -notmatch '^probe[0-9]+$') {throw 'Missing probe identifier'}
        $evidenceRoot=Join-Path $work "evidence/native/$Attempt/$Task"
        $attestation=Join-Path $evidenceRoot 'native_evidence.json'
    }
    if (-not (Test-Path -LiteralPath $attestation)) {throw 'Current offline acceptance required'}
    if (Test-Path -LiteralPath $dest) {throw 'Existing historical/native run directory'}
    [IO.Directory]::CreateDirectory($dest) | Out-Null
}
$network=if ($Phase -eq 'Launch') {'bridge'} else {'none'}
$container='joint-batch-'+$Task.ToLowerInvariant()+'-'+$Phase.ToLowerInvariant()+'-'+$PID
$argsList=@('run','-d','--rm','--pull','never','--network',$network,'--name',$container,
    '--security-opt','no-new-privileges=true','--label',"autoskill.experiment=$($row.experiment_id)",
    '--mount','type=volume,source=harbor-p0-venv-2de4605-py313,target=/opt/harbor-venv,readonly',
    '--mount','type=bind,source=/run/host-services/docker.proxy.sock,target=/var/run/docker.sock,readonly',
    '--mount',"type=bind,source=$project,target=$project,readonly",
    '--mount',"type=bind,source=$src,target=$src,readonly",
    '--mount',("type=bind,source={0}/data/tokenizer,target=/opt/joint-tokenizer,readonly" -f (LinuxPath $archive)),
    '--env',("PYTHONPATH={0}:{0}/src:{0}/tests:{1}" -f $project,$src),
    '--env',"ANYTHING2SKILL_SOURCE=$src",'--env','TIKTOKEN_CACHE_DIR=/opt/joint-tokenizer',
    '--env','PYTHONDONTWRITEBYTECODE=1','--env','LITELLM_LOCAL_MODEL_COST_MAP=True',
    '--env','LITELLM_TELEMETRY=False','--env','OTEL_SDK_DISABLED=true','--env','LITELLM_LOG=ERROR')
if ($Phase -in @('Probe','Freeze')) {
    $readRoots=@($work,$prior,$old,$oldref,$archive,$sdkHome)
    if ($Phase -eq 'Freeze' -and $row.reused_native_receipt) {
       $receiptDirectory=Split-Path $attestation
       $readRoots+=@($receiptDirectory)
    }
    foreach($p in $readRoots){
      $x=LinuxPath $p
      $argsList+=@('--mount',"type=bind,source=$x,target=$x,readonly")
    }
}
if ($Phase -eq 'Probe') {
    $probe=LinuxPath $evidenceRoot
    $argsList+=@('--mount',"type=bind,source=$probe,target=$probe")
} else {
    $argsList+=@('--mount',"type=bind,source=$out,target=$out")
}
if ($Phase -in @('Activate','Launch')) {
    $argsList+=@('--mount',"type=bind,source=$grantLinux,target=$grantLinux,readonly")
    if ($msgLinux -ne $grantLinux) {$argsList+=@('--mount',"type=bind,source=$msgLinux,target=$msgLinux,readonly")}
}
$overlay=Get-Content -Raw -Encoding UTF8 -LiteralPath $runnerPolicy | ConvertFrom-Json
foreach ($r in $overlay.overlay_files.PSObject.Properties) {
    $spec=$r.Value.referee_overlay
    AssertHash $spec.path $spec.sha256
    if ($row.release -and $row.release.overlay_files.PSObject.Properties[$r.Name].Value.sha256 -ne $spec.sha256) {
        throw "Runtime overlay not admitted by this batch release"
    }
    $argsList+=@('--mount',("type=bind,source={0},target={1}/{2},readonly" -f (LinuxPath $spec.path),$project,$r.Name))
}
$argsList+=@($stack,'sleep','infinity')
& docker.exe @argsList | Out-Null
if ($LASTEXITCODE -ne 0) {exit $LASTEXITCODE}
$result=[pscustomobject]@{Code=1}
try {
    $identity=& docker.exe inspect $container --format '{{.Image}} {{.HostConfig.NetworkMode}} {{.HostConfig.Privileged}}'
    if ($identity -ne "$stack $network false") {throw 'Unexpected native image or network'}
    $python='/opt/harbor-venv/bin/python'
    $entry="$project/scripts/sgb/joint_batch_native.py"
    if ($Phase -eq 'Probe') {
        $probeArgs=@("$workLinux/scripts/probe_native.py",$project,(LinuxPath $archive),$probe,
                     (LinuxPath $old),(LinuxPath $prior),$planLinux,$Task,(LinuxPath $guard),(LinuxPath $sdk))
        & docker.exe exec $container $python -X utf8 -B @probeArgs 2>&1 |
            Tee-Object -FilePath (Join-Path $evidenceRoot 'controller.log')
        $result.Code=$LASTEXITCODE
    } elseif ($Phase -eq 'Freeze') {
        $freezeArgs=@($entry,$Phase,$project,$planLinux,$Task,(LinuxPath $attestation),
                      (LinuxPath $guard),(LinuxPath $sdk),(LinuxPath $policy))
        & docker.exe exec $container $python -X utf8 -B @freezeArgs
        $result.Code=$LASTEXITCODE
    } elseif ($Phase -eq 'Activate') {
        & docker.exe exec $container $python -X utf8 -B "$out/runtime/joint_batch_native.py" $Phase $project $out $grantLinux $ContractSha $ApplicationSha $GrantSha
        $result.Code=$LASTEXITCODE
    } else {
        $relay='import os,sys; secret=sys.stdin.readline().rstrip("\r\n"); os.environ["ZHIZENGZENG_API_KEY"]=secret; os.execv(sys.executable,[sys.executable,"-B",*sys.argv[1:]])'
        & (Join-Path $lab 'scripts/Invoke-ProjectCredential.ps1') -Command {
            $env:ZHIZENGZENG_API_KEY | & docker.exe exec -i --env 'SGB_AUDIT_ALLOW_PAID=1' $container $python -c $relay "$out/runtime/joint_batch_native.py" $Phase $project $out $grantLinux $ContractSha $ApplicationSha $GrantSha
            $result.Code=$LASTEXITCODE
        }
    }
} finally {
    & docker.exe stop --time 3 $container | Out-Null
}
exit $result.Code
