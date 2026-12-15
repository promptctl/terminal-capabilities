#requires -Version 7.0
# M13.8. Only on the disposable Windows desktop in observe.yml.
param([Parameter(Mandatory)][string]$Python, [Parameter(Mandatory)][string]$OutputDirectory)

$ErrorActionPreference = 'Stop'
$foundation = Join-Path $PSScriptRoot '..\..\foundations'
. (Join-Path $foundation 'windows\frontend.ps1')
. (Join-Path $PSScriptRoot 'editor.ps1')

function Write-JsonFile($Path, $Value) {
    ConvertTo-Json -InputObject $Value -Depth 32 | Set-Content -LiteralPath $Path -Encoding utf8NoBOM
}

function Get-JsonFile($Path) {
    Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -AsHashtable
}

function Get-Sha256($Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

# [LAW:locality-or-seam] The pinned frontend installer needs only the exit status and error category.
function New-ProcessResult($FileName, [string[]]$Arguments, $TimeoutMilliseconds) {
    $start = [Diagnostics.ProcessStartInfo]::new($FileName)
    $start.UseShellExecute = $false
    foreach ($argument in $Arguments) { $start.ArgumentList.Add($argument) }
    $start.RedirectStandardOutput = $true
    $process = [Diagnostics.Process]::Start($start)
    try {
        $read = $process.StandardOutput.ReadToEndAsync()
        if (!$process.WaitForExit($TimeoutMilliseconds)) {
            $process.Kill($true)
            return @{status='timeout'; exit_code=$null; stdout=''}
        }
        return @{status='completed'; exit_code=$process.ExitCode; stdout=$read.GetAwaiter().GetResult()}
    } finally { $process.Dispose() }
}

function ConvertTo-MountedPath([string]$Path) {
    if ($Path -notmatch '^([A-Za-z]):\\(.*)$') { throw 'Expected a local drive' }
    return '/mnt/' + $Matches[1].ToLowerInvariant() + '/' + ($Matches[2] -replace '\\','/')
}

function Invoke-PairMember($App, [string]$Target) {
    $name = $App.name + '-' + $Target
    $dir = Join-Path $scratch $name
    [IO.Directory]::CreateDirectory($dir) | Out-Null
    $row = @{ case=$name; target=$Target; app=$App.name; version=$App.version; stage='prepare' }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    try {
        $command = $native
        $arguments = @('-IB', $child, $dir, $name)
        if ($Target -eq 'wsl') {
            $command = $wsl
            $arguments = @('--distribution',$distro,'--user','root','--exec','/usr/bin/env','python3',
                '-IB',(ConvertTo-MountedPath $child),(ConvertTo-MountedPath $dir),$name)
        }
        $row.stage = 'launcher'
        if ($App.name -eq 'console') {
            $launch = @{status='ready';file=$command;arguments=$arguments;category='new-console'}
        } elseif ($App.name -eq 'vscode') {
            $launch = Get-EditorLaunch $App $Target $command $arguments $dir
            if ($launch.extension) { $row.extension = $launch.extension }
        } else {
            $launch = Get-FrontendLaunch -App $App -Command $command -Arguments $arguments -Target $Target
        }
        if ($App.name -eq 'wezterm') {
            # [LAW:verifiable-goals] Pin the requested renderer in the dedicated config.
            $config = Join-Path $App.root 'wezterm.lua'
            [IO.File]::WriteAllText($config, "return {front_end='WebGpu',webgpu_force_fallback_adapter=true,check_for_updates=false}")
            $launch.category = 'private-gui-webgpu-fallback'
            $row.config = Get-Sha256 $config
        }
        $row.category = $launch.category
        if ($launch.status -ne 'ready') { $row.failure = $launch.status; return }
        $row.stage = 'host'
        $descriptor = Join-Path $scratch 'launch.json'
        Write-JsonFile $descriptor @{
            case=$name; app=$row.app; target=$Target; version=$row.version
            exe=$launch.file; args=@($launch.arguments)
        }
        & $Python -IB (Join-Path $PSScriptRoot 'host.py') $descriptor $dir
        $row.observer_exit = $LASTEXITCODE
        $row.stage = 'read'
        # [LAW:effects-at-boundaries] Only these three derived observations may leave the runner.
        foreach ($source in @('host','child','editor')) {
            $file = Join-Path $dir ($source + '.json')
            if (Test-Path -LiteralPath $file) { $row[$source] = Get-JsonFile $file }
        }
        $row.stage = 'collected'
    } catch {
        $row.failure = $_.Exception.GetType().Name
        $row.line = $_.InvocationInfo.ScriptLineNumber
    } finally {
        $row.elapsed_ms = $watch.ElapsedMilliseconds
        $record.cases += @($row)
        Write-JsonFile $out $record
        Write-Host "$name stage=$($row.stage) host=$($row.host.stage) done=$($row.host.done) key=$($row.child.key) failure=$($row.failure)"
    }
}

function Get-Distributions {
    $list = & $wsl --list --quiet
    if ($LASTEXITCODE) { throw 'Cannot identify distributions' }
    return @($list | ForEach-Object { ($_ -replace '\x00','').Trim() } | Where-Object { $_ })
}

$native = (Get-Command python.exe).Source
$wsl = Join-Path $env:WINDIR 'System32\wsl.exe'
$child = Join-Path $PSScriptRoot 'child.py'
$distro = 'B73Desktop'
$scratch = Join-Path $env:RUNNER_TEMP 'study-b73'
New-Item -ItemType Directory -Path $scratch | Out-Null
New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
$out = Join-Path $OutputDirectory 'E48.json'
$build = [Environment]::OSVersion.Version.ToString()
$record = @{
    question='Q13.1'; method='M13.8b'; utc=[DateTime]::UtcNow.ToString('o')
    run=$env:GITHUB_RUN_ID; commit=$env:GITHUB_SHA; os=$build; image=$env:ImageVersion
    pwsh=$PSVersionTable.PSVersion.ToString(); digests=@{}; packages=@{}; cases=@()
    wsl=@{stage='unattempted'}; cleanup=@{}
}
foreach ($file in @((Get-ChildItem $PSScriptRoot -File).FullName) +
         @((Join-Path $foundation 'windows\frontend.ps1'),(Join-Path $foundation 'wsl\remote.ps1'))) {
    $record.digests[[IO.Path]::GetFileName($file)] = Get-Sha256 $file
}
$owns = $false
try {
    $apps = @(Get-FrontendPackages (Join-Path $scratch 'apps') | Where-Object { $_.name -ne 'mintty' })
    foreach ($app in $apps) {
        $record.packages[$app.name] = @{
            version=$app.version; sha256=$app.package_sha256; status=$app.status
            failure=$app.failure; source=$app.source
        }
    }
    $available = @($apps | Where-Object { $_.status -eq 'available' })
    Invoke-PairMember @{name='console'; version=$build} 'native'
    foreach ($app in $available) { Invoke-PairMember $app 'native' }

    # [LAW:one-source-of-truth] Use exactly the Ubuntu image from the E25 pairing.
    $record.wsl.stage = 'inventory'
    if (@(Get-Distributions) -contains $distro) { throw 'Existing study distro' }
    $record.wsl.stage = 'image'
    $base = (Get-JsonFile (Join-Path $foundation 'wsl\E25.json')).wsl
    $image = Join-Path $scratch 'ubuntu.wsl'
    & curl.exe -fsSL --max-time 300 --output $image $base.install_source
    if ($LASTEXITCODE) { throw 'Image download failed' }
    $record.wsl.sha256 = Get-Sha256 $image
    if ($record.wsl.sha256 -ne $base.install_digest_sha256) { throw 'Wrong image' }
    $record.wsl.stage = 'install'
    $owns = $true
    & $wsl --install --from-file $image --name $distro --location (Join-Path $scratch 'linux') --no-launch --version 2
    if ($LASTEXITCODE) { throw 'WSL install failed' }
    $record.wsl.stage = 'verify'
    $version = & $wsl --version
    $record.wsl.version = ($version -join ' ' -replace '\x00','').Trim()
    $list = & $wsl --list --verbose
    $record.wsl.v2 = [bool](($list -replace '\x00','') -match "$distro\s+\S+\s+2\s*$")
    if (!$record.wsl.v2) { throw 'Missing generation control' }
    $record.wsl.release = & $wsl -d $distro -u root --exec /usr/bin/python3 -c 'import platform;print(platform.freedesktop_os_release()["VERSION_ID"])'
    if ($LASTEXITCODE -or $record.wsl.release -ne '24.04') { throw 'Missing Linux control' }
    $record.wsl.stage = 'verified'
    foreach ($app in $available) { Invoke-PairMember $app 'wsl' }
} catch {
    $record.failure = $_.Exception.GetType().Name
    $record.line = $_.InvocationInfo.ScriptLineNumber
    Write-Host "Stopped at line $($record.line) in $($record.wsl.stage)"
} finally {
    if ($owns) {
        & $wsl --terminate $distro | Out-Null
        & $wsl --unregister $distro | Out-Null
        $record.cleanup.unregistered = $LASTEXITCODE -eq 0 -and @(Get-Distributions) -notcontains $distro
    }
    Write-JsonFile $out $record
    # [LAW:no-ambient-temporal-coupling] VS Code's background log writer can outlive its window.
    $deadline = [DateTime]::UtcNow.AddSeconds(30)
    while (Test-Path -LiteralPath $scratch) {
        try { Remove-Item -LiteralPath $scratch -Recurse -Force }
        catch {
            if ([DateTime]::UtcNow -ge $deadline) { throw }
            Start-Sleep -Milliseconds 500
        }
    }
    $record.cleanup.removed = !(Test-Path -LiteralPath $scratch)
    Write-JsonFile $out $record
}
if ($record.failure) { throw 'Desktop run incomplete. See the retained stage.' }
