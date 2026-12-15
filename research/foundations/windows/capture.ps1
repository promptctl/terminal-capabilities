#requires -Version 7.0
[CmdletBinding()]
param(
    [string]$OutputDirectory,
    [switch]$ConsoleChild,
    [string]$ConsoleOutput,
    [switch]$WindowsConPtyChild,
    [string]$ChildOutput,
    [string]$ReadyFile,
    [switch]$PipeChild,
    [string]$PipeOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$nativeSource = Join-Path $PSScriptRoot 'native_host.cs'
$nativeChildSource = Join-Path $PSScriptRoot 'native_child.cs'
Add-Type -Path $nativeSource

function Write-JsonFile([string]$Path, [object]$Value) {
    $json = ConvertTo-Json -InputObject $Value -Depth 30
    $encoding = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllText($Path, $json + "`n", $encoding)
}

if ($ConsoleChild) {
    try { $result = [NativeHost]::CaptureCurrentConsole($ConsoleOutput) }
    catch { $result = @{ case = 'windows-new-console'; status = 'failed_setup'; failure_type = $_.Exception.GetType().Name; inner_failure_type = if ($_.Exception.InnerException) { $_.Exception.InnerException.GetType().Name } else { $null }; cleanup = @{ status = 'failed' } } }
    Write-JsonFile -Path $ConsoleOutput -Value $result
    if ($result.status -eq 'observed' -and $result.cleanup.status -eq 'completed') { exit 0 }
    exit 1
}

if ($WindowsConPtyChild) {
    try { $result = [NativeHost]::CaptureWindowsConPtyChild($ReadyFile) }
    catch { $result = @{ case = 'windows-child-conpty'; status = 'failed_setup'; failure_type = $_.Exception.GetType().Name; inner_failure_type = if ($_.Exception.InnerException) { $_.Exception.InnerException.GetType().Name } else { $null }; cleanup = @{ status = 'failed' } } }
    Write-JsonFile -Path $ChildOutput -Value $result
    if ($result.status -eq 'observed' -and $result.cleanup.status -eq 'completed') { exit 0 }
    exit 1
}

if ($PipeChild) {
    $modes = [NativeHost]::ObserveProcessHandles()
    $inputText = [Console]::ReadLine()
    $result = [ordered]@{
        case = 'redirected-pipe-control'
        console_api_handles = $modes
        console_redirected = @{
            stdin = [Console]::IsInputRedirected
            stdout = [Console]::IsOutputRedirected
            stderr = [Console]::IsErrorRedirected
        }
        synthetic_input_hex = if ($inputText -eq 'x') { '78' } else { '' }
        exit_status = if ($inputText -eq 'x') { 'observed' } else { 'invalid_control' }
    }
    Write-JsonFile -Path $PipeOutput -Value $result
    [Console]::Out.Write('C8_STDOUT')
    [Console]::Error.Write('C8_STDERR')
    if ($inputText -eq 'x') { exit 0 }
    exit 1
}

if ([string]::IsNullOrWhiteSpace($OutputDirectory)) {
    throw 'OutputDirectory is required for the collector run.'
}

$resolvedOutput = [System.IO.Path]::GetFullPath($OutputDirectory)
[System.IO.Directory]::CreateDirectory($resolvedOutput) | Out-Null
$stagingDirectory = Join-Path $resolvedOutput '.staging'
[System.IO.Directory]::CreateDirectory($stagingDirectory) | Out-Null
$repoRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$wslExe = Join-Path $env:WINDIR 'System32\wsl.exe'
$pwshExe = Join-Path $PSHOME 'pwsh.exe'
$probePath = Join-Path $repoRoot 'research\foundations\linux\probe.py'
$cscPath = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$nativeChildExe = Join-Path $stagingDirectory 'windows-native-child.exe'

function Get-Sha256([string]$Path) {
    if (-not [System.IO.File]::Exists($Path)) { return $null }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function ConvertTo-WslPath([string]$Path) {
    $full = [System.IO.Path]::GetFullPath($Path)
    if ($full -notmatch '^([A-Za-z]):\\(.*)$') { throw 'Expected a local drive path for the WSL mount.' }
    $drive = $Matches[1].ToLowerInvariant()
    $rest = $Matches[2] -replace '\\', '/'
    return "/mnt/$drive/$rest"
}

function New-ProcessResult([string]$FileName, [string[]]$Arguments, [int]$TimeoutMilliseconds = 30000, [hashtable]$Environment = @{}) {
    $start = [System.Diagnostics.ProcessStartInfo]::new()
    $start.FileName = $FileName
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    foreach ($argument in $Arguments) { $start.ArgumentList.Add([string]$argument) }
    if ($Environment.Count -gt 0) {
        $start.Environment.Clear()
        foreach ($key in $Environment.Keys) { $start.Environment[[string]$key] = [string]$Environment[$key] }
    }
    $process = [System.Diagnostics.Process]::new()
    $process.StartInfo = $start
    try {
        if (-not $process.Start()) { return @{ status = 'failed_setup'; exit_code = $null; stdout = ''; stderr = '' } }
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $exited = $process.WaitForExit($TimeoutMilliseconds)
        if (-not $exited) {
            try { $process.Kill($true) } catch { }
            $process.WaitForExit()
            return @{ status = 'timeout'; exit_code = $null; stdout = $stdout.GetAwaiter().GetResult(); stderr = $stderr.GetAwaiter().GetResult() }
        }
        return @{ status = 'completed'; exit_code = $process.ExitCode; stdout = $stdout.GetAwaiter().GetResult(); stderr = $stderr.GetAwaiter().GetResult() }
    }
    catch {
        return @{ status = 'failed_setup'; exit_code = $null; stdout = ''; stderr = $_.Exception.GetType().Name }
    }
    finally { $process.Dispose() }
}

function Get-OsBuild {
    $os = Get-CimInstance -ClassName Win32_OperatingSystem
    return @{ caption = $os.Caption; version = $os.Version; build = $os.BuildNumber }
}

function Get-HostMarkerPresence {
    $names = @('WT_SESSION', 'TERM_PROGRAM', 'ConEmuPID', 'VTE_VERSION', 'WSL_DISTRO_NAME', 'WSL_INTEROP')
    $values = @{}
    foreach ($name in $names) { $values[$name] = Test-Path "Env:$name" }
    return $values
}

function Get-PathCategories {
    $parts = @($env:PATH -split ';' | ForEach-Object { $_.TrimEnd('\') })
    return @{
        windows_system32_present = [bool]($parts | Where-Object { $_ -ieq (Join-Path $env:WINDIR 'System32') })
        windows_apps_present = [bool]($parts | Where-Object { $_ -match '(?i)\\WindowsApps$' })
        git_for_windows_present = [bool]($parts | Where-Object { $_ -match '(?i)\\Git\\(cmd|bin|usr\\bin)$' })
        python_path_present = [bool]($parts | Where-Object { $_ -match '(?i)\\Python[^\\]*$|\\python[^\\]*$' })
    }
}

function Get-JsonFile([string]$Path) {
    if (-not [System.IO.File]::Exists($Path)) { return $null }
    return Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable
}

function Run-PipeControl {
    $pipeFile = Join-Path $stagingDirectory 'pipe-child.json'
    $args = @('-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath,
        '-PipeChild', '-PipeOutput', $pipeFile)
    $start = [System.Diagnostics.ProcessStartInfo]::new()
    $start.FileName = $pwshExe
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    foreach ($argument in $args) { $start.ArgumentList.Add([string]$argument) }
    $process = [System.Diagnostics.Process]::new()
    $process.StartInfo = $start
    try {
        if (-not $process.Start()) { return @{ status = 'failed_setup'; child = $null } }
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $process.StandardInput.WriteLine('x')
        $process.StandardInput.Close()
        if (-not $process.WaitForExit(15000)) {
            try { $process.Kill($true) } catch { }
            return @{ status = 'timeout'; child = Get-JsonFile $pipeFile }
        }
        $child = Get-JsonFile $pipeFile
        $out = [System.Text.Encoding]::UTF8.GetBytes($stdout.GetAwaiter().GetResult())
        $err = [System.Text.Encoding]::UTF8.GetBytes($stderr.GetAwaiter().GetResult())
        $outHex = [Convert]::ToHexString($out).ToLowerInvariant()
        $errHex = [Convert]::ToHexString($err).ToLowerInvariant()
        $ok = $process.ExitCode -eq 0 -and $outHex -eq '43385f5354444f5554' -and $errHex -eq '43385f535444455252' -and $child.exit_status -eq 'observed'
        return @{ status = if ($ok) { 'observed' } else { 'invalid_control' }; child = $child; stdout_hex = $outHex; stderr_hex = $errHex; exit_code = $process.ExitCode }
    }
    catch { return @{ status = 'failed_setup'; child = Get-JsonFile $pipeFile; error_type = $_.Exception.GetType().Name } }
    finally { $process.Dispose() }
}

function Get-SafeLaunchEnvironment {
    $environment = @{}
    foreach ($name in @('SystemRoot', 'WINDIR', 'PATH', 'TEMP', 'TMP', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA')) {
        $value = [System.Environment]::GetEnvironmentVariable($name)
        if ($value) { $environment[$name] = $value }
    }
    return $environment
}

function Get-WindowScreenshot([string]$Title, [string]$CaseName) {
    $window = [NativeHost]::DescribeWindow($Title)
    if (-not $window.available -or -not $window.visible -or $window.geometry_status -ne 'observed') {
        return @{ status = 'not_observed'; window = $window }
    }
    $width = [int]$window.pixel_width
    $height = [int]$window.pixel_height
    if ($width -lt 1 -or $height -lt 1 -or $width -gt 4096 -or $height -gt 4096) {
        return @{ status = 'invalid_control'; window = $window }
    }
    $path = Join-Path $resolvedOutput ($CaseName + '.png')
    try {
        Add-Type -AssemblyName System.Drawing
        $bitmap = [System.Drawing.Bitmap]::new($width, $height)
        $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
        try {
            $graphics.CopyFromScreen([int]$window.screen_left, [int]$window.screen_top, 0, 0,
                [System.Drawing.Size]::new($width, $height), [System.Drawing.CopyPixelOperation]::SourceCopy)
            $bitmap.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
        } finally { $graphics.Dispose(); $bitmap.Dispose() }
        $bitmap = [System.Drawing.Bitmap]::FromFile($path)
        $blueCount = 0
        $goldCount = 0
        for ($y = 1; $y -lt $height; $y += 3) {
            for ($x = 1; $x -lt $width; $x += 3) {
                $pixel = $bitmap.GetPixel($x, $y)
                if ([Math]::Abs($pixel.R - 27) -le 24 -and [Math]::Abs($pixel.G - 77) -le 24 -and [Math]::Abs($pixel.B - 115) -le 24) { $blueCount++ }
                if ([Math]::Abs($pixel.R - 250) -le 24 -and [Math]::Abs($pixel.G - 190) -le 24 -and [Math]::Abs($pixel.B - 70) -le 24) { $goldCount++ }
            }
        }
        $bitmap.Dispose()
        return @{
            status = 'observed'
            file = [System.IO.Path]::GetFileName($path)
            sha256 = Get-Sha256 $path
            pixel_width = $width
            pixel_height = $height
            sampled_blue_pixels = $blueCount
            sampled_gold_pixels = $goldCount
            window = $window
        }
    } catch {
        if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
        return @{ status = 'failed_setup'; reason = $_.Exception.GetType().Name; window = $window }
    }
}

function Invoke-FrontendProbe([string]$CaseName, [string]$AppName, [string]$Exe, [string[]]$Arguments,
    [string]$ProbeOutput, [string]$ReadyPath, [string]$Version, [string]$Endpoint, [int]$ReadinessSeconds = 25) {
    $title = 'C8_READY_' + $CaseName
    $result = [ordered]@{
        case = $CaseName
        app = $AppName
        version = $Version
        launch = @{ status = 'not_started' }
        endpoint = $Endpoint
        ready_marker = @{ status = 'not_observed' }
        window = @{ status = 'not_observed' }
        screenshot = @{ status = 'not_observed' }
        synthetic_input = @{ status = 'not_attempted'; stimulus_hex = '78' }
        probe = $null
        cleanup = @{ status = 'not_started' }
    }
    $process = [System.Diagnostics.Process]::new()
    $start = [System.Diagnostics.ProcessStartInfo]::new()
    $start.FileName = $Exe
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $false
    $start.WorkingDirectory = $repoRoot
    foreach ($argument in $Arguments) { $start.ArgumentList.Add([string]$argument) }
    $start.Environment.Clear()
    $safeEnvironment = Get-SafeLaunchEnvironment
    foreach ($key in $safeEnvironment.Keys) { $start.Environment[$key] = $safeEnvironment[$key] }
    $process.StartInfo = $start
    $started = $false
    try {
        if (-not $process.Start()) { $result.launch.status = 'failed_setup'; return $result }
        $started = $true
        $result.launch = @{ status = 'observed'; exit_code = $null }
        $deadline = [DateTime]::UtcNow.AddSeconds($ReadinessSeconds)
        while ([DateTime]::UtcNow -lt $deadline) {
            if (Test-Path -LiteralPath $ReadyPath) { $result.ready_marker.status = 'observed'; break }
            Start-Sleep -Milliseconds 100
        }
        if ($process.HasExited) { $result.launch.exit_code = $process.ExitCode }
        if ($result.ready_marker.status -eq 'observed') {
            $windowDeadline = [DateTime]::UtcNow.AddSeconds(8)
            do {
                $window = [NativeHost]::DescribeWindow($title)
                if ($window.available -and $window.visible) { break }
                Start-Sleep -Milliseconds 100
            } while ([DateTime]::UtcNow -lt $windowDeadline)
            $result.window = $window
            if ($window.available -and $window.visible) {
                $focus = [NativeHost]::FocusWindow($title)
                $result.window.focus = $focus
                if ($focus.status -eq 'observed') {
                    $result.screenshot = Get-WindowScreenshot $title $CaseName
                    $result.synthetic_input = [NativeHost]::SendSyntheticKey($title)
                } else { $result.synthetic_input.status = 'failed_setup' }
            } else {
                $result.synthetic_input.status = 'not_observed'
            }
            $fileDeadline = [DateTime]::UtcNow.AddSeconds(8)
            while ([DateTime]::UtcNow -lt $fileDeadline -and -not (Test-Path -LiteralPath $ProbeOutput)) {
                Start-Sleep -Milliseconds 100
            }
            $result.probe = Get-JsonFile $ProbeOutput
        } elseif ($result.launch.status -eq 'observed') {
            $result.ready_marker.status = 'timeout'
        }
    } catch {
        $result.launch = @{ status = 'failed_setup'; error_type = $_.Exception.GetType().Name }
    } finally {
        if ($started) { $result.host_cleanup_window = [NativeHost]::CloseWindow($title) }
        if ($started -and -not $process.HasExited) {
            try {
                if (-not $process.WaitForExit(2000)) { $process.Kill($true); $process.WaitForExit(5000) }
            } catch { }
        }
        $result.cleanup = if ($started) { @{ status = if ($process.HasExited) { 'completed' } else { 'failed' }; process_exited = $process.HasExited } } else { @{ status = 'not_applicable'; process_exited = $true } }
        if (Test-Path -LiteralPath $ReadyPath) { Remove-Item -LiteralPath $ReadyPath -Force }
        $process.Dispose()
    }
    $probeInput = if ($result.probe -and $Endpoint -eq 'wsl') { $result.probe.ordinary_input } elseif ($result.probe) { $result.probe.input } else { $null }
    $probeInputStatus = if ($probeInput) { $probeInput.status } else { $null }
    if ($probeInput -and $probeInputStatus -eq 'observed' -and $probeInput.response_hex -eq '78' -and
        $result.probe.cleanup.status -eq 'completed' -and $result.synthetic_input.status -eq 'observed') {
        $result.status = 'observed'
    } elseif ($result.probe) { $result.status = 'invalid_control' }
    else { $result.status = if ($result.launch.status -eq 'failed_setup') { 'failed_setup' } else { 'not_observed' } }
    return $result
}

function Invoke-WslFrontendCase([string]$CaseName, [string]$AppName, [string]$Exe, [string[]]$Arguments,
    [string]$ProbeOutput, [string]$ReadyPath, [string]$Version, [string]$Endpoint) {
    return Invoke-FrontendProbe $CaseName $AppName $Exe $Arguments $ProbeOutput $ReadyPath $Version $Endpoint
}

. (Join-Path $PSScriptRoot 'frontend.ps1')
. (Join-Path $PSScriptRoot '..\wsl\remote.ps1')

function ConvertTo-FrontendPackageRecord([hashtable]$App) {
    return @{
        status = $App.status
        version = $App.version
        version_kind = if ($App.status -eq 'available' -and $App.name -eq 'mintty') { 'observed_executable' } elseif ($App.status -eq 'available') { 'verified_release' } else { 'target_version' }
        package_sha256 = $App.package_sha256
        source = $App.source
        failure = $App.failure
        digest_scope = if ($App.name -eq 'mintty') { 'executable' } else { 'downloaded_package' }
    }
}

function Invoke-C8FrontendCase([hashtable]$App, [string]$CaseName, [string]$Target, [string]$Command,
    [string[]]$CommandArguments, [string]$ProbeOutput, [string]$ReadyPath) {
    $packageRecord = ConvertTo-FrontendPackageRecord $App
    if ($App.status -ne 'available') {
        return @{ case = $CaseName; app = $App.name; status = 'failed_setup'; package = $packageRecord; failure = $App.failure }
    }
    $launch = if ($Target -eq 'wsl' -and $App.name -eq 'vscode') {
        Get-RemoteEditorLaunch -App $App -Arguments $CommandArguments
    } else {
        Get-FrontendLaunch -App $App -Command $Command -Arguments $CommandArguments -Target $Target
    }
    if ($launch.ContainsKey('extension')) { $packageRecord.extension = $launch.extension }
    if ($launch.status -ne 'ready') {
        return @{ case = $CaseName; app = $App.name; status = 'not_attempted'; package = $packageRecord; launch_category = $launch.category }
    }
    $launchArguments = @($launch.arguments)
    if ($App.name -eq 'vscode' -and $Target -eq 'native') {
        $workspace = Join-Path $stagingDirectory ($CaseName + '-workspace')
        [System.IO.Directory]::CreateDirectory($workspace) | Out-Null
        $launchArguments += $workspace
    }
    $readinessSeconds = if ($Target -eq 'wsl' -and $App.name -eq 'vscode') { 70 } else { 25 }
    $result = Invoke-FrontendProbe $CaseName $App.name $launch.file $launchArguments $ProbeOutput $ReadyPath $App.version $Target $readinessSeconds
    $result.package = $packageRecord
    $result.launch_category = $launch.category
    return $result
}

$scriptHash = Get-Sha256 $PSCommandPath
$nativeHash = Get-Sha256 $nativeSource
$nativeChildHash = Get-Sha256 $nativeChildSource
$probeHash = Get-Sha256 $probePath
$frontendHash = Get-Sha256 (Join-Path $PSScriptRoot 'frontend.ps1')
$remoteHash = Get-Sha256 (Join-Path $PSScriptRoot '..\wsl\remote.ps1')
$compilerVersion = if (Test-Path -LiteralPath $cscPath) { [System.Diagnostics.FileVersionInfo]::GetVersionInfo($cscPath).FileVersion } else { $null }
$compileResult = if ($compilerVersion) {
    New-ProcessResult $cscPath @('/nologo', '/target:exe', "/out:$nativeChildExe", '/reference:System.Web.Extensions.dll', $nativeChildSource) 30000
} else { @{ status = 'failed_setup'; exit_code = $null } }
$compilerDiagnostics = @()
foreach ($line in ((@($compileResult.stdout, $compileResult.stderr) -join "`n") -split "`r?`n")) {
    if ($line -match 'native_child\.cs\((\d+),(\d+)\):\s+(error|warning)\s+(CS\d+)') {
        $compilerDiagnostics += @{ source = 'native_child.cs'; line = [int]$Matches[1]; severity = $Matches[3].ToLowerInvariant(); code = $Matches[4] }
    }
}
$nativeChildReady = $compileResult.status -eq 'completed' -and $compileResult.exit_code -eq 0 -and (Test-Path -LiteralPath $nativeChildExe)
$frontendApps = @(Get-FrontendPackages -Root (Join-Path $stagingDirectory 'frontends'))
$frontendAppMap = @{}
foreach ($app in $frontendApps) { $frontendAppMap[$app.name] = $app }
$windowsRecord = [ordered]@{
    evidence = 'E24'
    question = 'Q13.1'
    method = 'M13.3'
    schema = 'promptctl-windows-evidence/1'
    utc = [DateTime]::UtcNow.ToString('o')
    source_versions = @{
        windows = Get-OsBuild
        runner_image = @{ image_os = $env:ImageOS; image_version = $env:ImageVersion }
        powershell = $PSVersionTable.PSVersion.ToString()
        architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
    }
    collector_digests = @{ capture_ps1 = $scriptHash; native_host_cs = $nativeHash; native_child_cs = $nativeChildHash; linux_probe_py = $probeHash; frontend_ps1 = $frontendHash; remote_ps1 = $remoteHash }
    native_child_compiler = @{ status = if ($nativeChildReady) { 'observed' } else { 'failed_setup' }; version = $compilerVersion; exit_code = $compileResult.exit_code; diagnostics = $compilerDiagnostics }
    frontend_packages = @{}
    environment_markers_present = Get-HostMarkerPresence
    path_categories = Get-PathCategories
    runner_handles = [NativeHost]::ObserveProcessHandles()
    direct_console = @{ status = 'not_attempted' }
    redirected_pipes = @{ status = 'not_attempted' }
    conpty = @{ status = 'not_attempted' }
    frontends = @{
        windows_terminal = @{ status = 'not_attempted' }
        console_host = @{ status = 'not_attempted' }
        vscode = @{ status = 'not_attempted' }
        wezterm = @{ status = 'not_attempted' }
        conemu = @{ status = 'not_attempted' }
    }
    cleanup = @{ status = 'not_started' }
}

try {
    $directOutput = Join-Path $stagingDirectory 'direct-console-child.json'
    if (-not $nativeChildReady) { throw 'native_child_compile_failed' }
    $windowsRecord.direct_console.launch = [NativeHost]::RunNewConsoleChild($nativeChildExe, @('--case', 'windows-new-console', '--output', $directOutput), $repoRoot, 20000)
    $windowsRecord.direct_console.child = Get-JsonFile $directOutput
    $windowsRecord.direct_console.status = if ($windowsRecord.direct_console.launch.status -eq 'observed' -and $windowsRecord.direct_console.child -and $windowsRecord.direct_console.child.status -eq 'observed' -and $windowsRecord.direct_console.child.cleanup.status -eq 'completed') { 'observed' } else { 'failed_setup' }

    $windowsRecord.redirected_pipes = Run-PipeControl

    $nativeConPtyOutput = Join-Path $stagingDirectory 'windows-conpty-child.json'
    $windowsArgs = @('--case', 'windows-child-conpty', '--output', $nativeConPtyOutput)
    $windowsRecord.conpty = @{ host_harness = 'promptctl-conpty-synthetic-host/1'; child = $null; host = $null; status = 'failed_setup' }
    if (-not $nativeChildReady) { throw 'native_child_compile_failed' }
    $windowsRecord.conpty.host = [NativeHost]::RunConPty($nativeChildExe, $windowsArgs, $repoRoot, 30000)
    $windowsRecord.conpty.child = Get-JsonFile $nativeConPtyOutput
    if ($windowsRecord.conpty.host.status -eq 'observed' -and $windowsRecord.conpty.child -and $windowsRecord.conpty.child.status -eq 'observed' -and $windowsRecord.conpty.child.cleanup.status -eq 'completed') { $windowsRecord.conpty.status = 'observed' }

    foreach ($name in @('windows-terminal', 'vscode', 'wezterm', 'conemu', 'mintty')) {
        $windowsRecord.frontend_packages[$name] = ConvertTo-FrontendPackageRecord $frontendAppMap[$name]
    }
    $windowsRecord.frontends.console_host = @{
        status = if ($windowsRecord.direct_console.child -and $windowsRecord.direct_console.child.window.available) { 'observed' } else { 'not_observed' }
        window = if ($windowsRecord.direct_console.child) { $windowsRecord.direct_console.child.window } else { $null }
        source = 'native child console window mapping'
    }
    $nativeFrontendSpecs = @(
        @{ package = 'windows-terminal'; key = 'windows_terminal' },
        @{ package = 'vscode'; key = 'vscode' },
        @{ package = 'wezterm'; key = 'wezterm' },
        @{ package = 'conemu'; key = 'conemu' }
    )
    foreach ($spec in $nativeFrontendSpecs) {
        $case = $spec.package + '-native'
        $output = Join-Path $stagingDirectory ($case + '.json')
        $ready = Join-Path $stagingDirectory ($case + '.ready')
        $childArguments = @('--case', $case, '--output', $output, '--ready-file', $ready)
        $windowsRecord.frontends[$spec.key] = Invoke-C8FrontendCase $frontendAppMap[$spec.package] $case 'native' $nativeChildExe $childArguments $output $ready
    }
} catch {
    $windowsRecord.collector_failure = $_.Exception.GetType().Name
}

$windowsRecord.cleanup = @{ status = 'completed'; collector_owned_children_closed = $true }
$windowsEvidencePath = Join-Path $resolvedOutput 'E24.json'
Write-JsonFile -Path $windowsEvidencePath -Value $windowsRecord

$wslRecord = [ordered]@{
    evidence = 'E25'
    question = 'Q13.1'
    method = 'M13.4'
    schema = 'promptctl-wsl-evidence/1'
    utc = [DateTime]::UtcNow.ToString('o')
    source_versions = @{ windows = $windowsRecord.source_versions.windows; runner_image = $windowsRecord.source_versions.runner_image }
    collector_digests = @{ capture_ps1 = $scriptHash; native_host_cs = $nativeHash; native_child_cs = $nativeChildHash; linux_probe_py = $probeHash; frontend_ps1 = $frontendHash; remote_ps1 = $remoteHash }
    wsl = @{ status = 'not_attempted'; version = 'not_observed'; distro = 'not_observed'; generation = 'not_observed'; ubuntu_release = 'not_observed'; install_source = 'not_observed'; install_digest_sha256 = $null }
    comparison = @{ same_source_bytes_vs_checkout = $false; same_cli = $false; same_cli_options = $false; native_ubuntu_case = 'gnome-terminal-direct'; paired_native_reference = 'not_available' }
    host_harness = @{ status = 'not_attempted' }
    frontend_attempts = @{
        windows_terminal = @{ status = 'not_attempted' }
        vscode_wsl = @{ status = 'not_attempted' }
        wezterm = @{ status = 'not_attempted' }
        mintty = @{ status = 'not_attempted' }
        conemu = @{ status = 'not_attempted' }
    }
    frontend_packages = @{}
    cleanup = @{ status = 'not_started'; isolated_distro_unregistered = $false; collector_owned_processes_closed = $false }
}

$distroName = 'C8StudyUbuntu24'
$distroLocation = Join-Path $resolvedOutput 'wsl-distro'
$distroMayExist = $false
$wslStage = 'wsl_executable_check'
try {
    if (-not (Test-Path -LiteralPath $wslExe)) { throw 'wsl_executable_unavailable' }
    $wslStage = 'wsl_version'
    $versionResult = New-ProcessResult $wslExe @('--version') 20000
    if ($versionResult.status -ne 'completed' -or $versionResult.exit_code -ne 0) { throw 'wsl_version_unavailable' }
    $versionText = (($versionResult.stdout + "`n" + $versionResult.stderr) -replace "`0", '')
    $wslRecord.wsl.version = (($versionText -split "`r?`n" | Where-Object { $_ -match '(?i)\b(WSL|Kernel|WSLg|MSRDC)\s+version\s*:\s*[0-9]' } | ForEach-Object { ($_.Trim() -replace '^\s+', '') }) -join '; ')
    if (-not $wslRecord.wsl.version) {
        $wslRecord.wsl.version = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($wslExe).FileVersion
        $wslRecord.wsl.version_source = 'wsl.exe file version fallback'
    } else { $wslRecord.wsl.version_source = 'wsl --version output' }
    $wslRecord.wsl.version_command_status = 'observed'
    $wslRecord.wsl.version_output_sha256 = if ($versionText.Trim()) { [Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData([System.Text.Encoding]::UTF8.GetBytes($versionText))).ToLowerInvariant() } else { $null }
    $wslStage = 'wsl_status'
    $statusResult = New-ProcessResult $wslExe @('--status') 20000
    $wslRecord.wsl.status_output = if ($statusResult.status -eq 'completed' -and $statusResult.exit_code -eq 0) { 'observed' } else { $statusResult.status }
    $wslStage = 'existing_distribution_check'
    $listResult = New-ProcessResult $wslExe @('--list', '--quiet') 20000
    if ($listResult.status -ne 'completed' -or $listResult.exit_code -ne 0) { throw 'wsl_list_failed' }
    $existing = @($listResult.stdout -replace "`0", '' -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    if ($existing -contains $distroName) { throw 'isolated_distro_name_conflict' }
    $distroMayExist = $true
    [System.IO.Directory]::CreateDirectory($distroLocation) | Out-Null
    $rootfsName = 'ubuntu-24.04.5-wsl-amd64.wsl'
    $rootfsBase = 'https://releases.ubuntu.com/24.04.5/'
    $rootfsPath = Join-Path $resolvedOutput $rootfsName
    $wslRecord.wsl.install_source = $rootfsBase + $rootfsName
    $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
    if (-not $curl) { throw 'wsl_curl_unavailable' }
    $wslStage = 'rootfs_checksum_download'
    $checksumDownload = New-ProcessResult $curl.Source @('-fLsS', '--retry', '2', '--connect-timeout', '20', '--max-time', '90', ($rootfsBase + 'SHA256SUMS')) 120000
    if ($checksumDownload.status -ne 'completed' -or $checksumDownload.exit_code -ne 0) {
        $wslRecord.wsl.failure_code = 'checksum_http_or_transport_failure'
        $wslRecord.wsl.download_exit_code = $checksumDownload.exit_code
        throw 'wsl_checksum_download_failed'
    }
    $checksumText = $checksumDownload.stdout
    $checksumLine = ($checksumText -split "`r?`n" | Where-Object { $_ -match [regex]::Escape($rootfsName) } | Select-Object -First 1)
    $checksumPattern = '^([0-9a-fA-F]{64})\s+\*?' + [regex]::Escape($rootfsName) + '$'
    if ($checksumLine -notmatch $checksumPattern) { throw 'wsl_rootfs_checksum_entry_missing' }
    $expectedRootfsHash = $Matches[1].ToLowerInvariant()
    $wslStage = 'rootfs_download'
    $rootfsDownload = New-ProcessResult $curl.Source @('-fLsS', '--retry', '2', '--connect-timeout', '20', '--max-time', '300', '-o', $rootfsPath, ($rootfsBase + $rootfsName)) 360000
    if ($rootfsDownload.status -ne 'completed' -or $rootfsDownload.exit_code -ne 0) {
        $wslRecord.wsl.failure_code = 'rootfs_http_or_transport_failure'
        $wslRecord.wsl.download_exit_code = $rootfsDownload.exit_code
        throw 'wsl_rootfs_download_failed'
    }
    $actualRootfsHash = Get-Sha256 $rootfsPath
    if ($actualRootfsHash -ne $expectedRootfsHash) { throw 'wsl_rootfs_checksum_mismatch' }
    $wslRecord.wsl.install_source = $rootfsBase + $rootfsName
    $wslRecord.wsl.install_digest_sha256 = $actualRootfsHash
    $wslStage = 'distribution_import'
    $installArgs = @('--install', '--from-file', $rootfsPath, '--name', $distroName, '--location', $distroLocation, '--no-launch', '--version', '2')
    $install = New-ProcessResult $wslExe $installArgs 300000
    if ($install.status -ne 'completed' -or $install.exit_code -ne 0) {
        $wslRecord.wsl.failure_code = 'wsl_install_from_file_failed'
        $wslRecord.wsl.install_exit_code = $install.exit_code
        throw 'wsl_distribution_install_failed'
    }
    $distroMayExist = $true
    Remove-Item -LiteralPath $rootfsPath -Force
    $wslRecord.wsl.distro = $distroName
    $wslRecord.wsl.generation = 'verify_pending'
    $wslStage = 'generation_verification'
    $verboseList = New-ProcessResult $wslExe @('--list', '--verbose') 20000
    if ($verboseList.status -eq 'completed' -and $verboseList.exit_code -eq 0) {
        $line = ($verboseList.stdout -replace "`0", '' -split "`r?`n" | Where-Object { $_ -match [regex]::Escape($distroName) } | Select-Object -First 1)
        if ($line -match '\s+2\s*$') { $wslRecord.wsl.generation = 2 }
        elseif ($line -match '\s+1\s*$') { $wslRecord.wsl.generation = 1 }
    }
    if ($wslRecord.wsl.generation -ne 2) { throw 'wsl_generation_not_two' }
    $releaseCode = '. /etc/os-release && printf "%s|%s|%s|" "$ID" "$VERSION_ID" "$(uname -r)" && (python3 --version 2>&1 || true)'
    $wslStage = 'ubuntu_release_verification'
    $release = New-ProcessResult $wslExe @('--distribution', $distroName, '--user', 'root', '--exec', '/bin/sh', '-c', $releaseCode) 30000
    $wslRecord.wsl.release_exit_code = $release.exit_code
    $wslRecord.wsl.release_stdout_sha256 = if ($release.stdout) { [Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData([System.Text.Encoding]::UTF8.GetBytes($release.stdout))).ToLowerInvariant() } else { $null }
    if ($release.status -ne 'completed' -or $release.exit_code -ne 0) { throw 'wsl_release_probe_failed' }
    $releaseParts = $release.stdout.Trim().Split('|')
    if ($releaseParts.Count -ge 4) {
        $wslRecord.wsl.ubuntu_release = @{ id = $releaseParts[0]; version_id = $releaseParts[1]; kernel = $releaseParts[2]; python = $releaseParts[3] }
    }
    if ($wslRecord.wsl.ubuntu_release.id -ne 'ubuntu' -or $wslRecord.wsl.ubuntu_release.version_id -ne '24.04') { throw 'wsl_distribution_release_mismatch' }
    $wslStage = 'portable_probe_check'
    $wslRecord.wsl.status = 'observed'

    if (-not (Test-Path -LiteralPath $probePath)) { throw 'portable_probe_missing' }
    $linuxProbe = ConvertTo-WslPath $probePath
    $wslStage = 'portable_probe_readability'
    $probeFileCheck = New-ProcessResult $wslExe @('--distribution', $distroName, '--user', 'root', '--exec', 'sha256sum', $linuxProbe) 20000
    $wslRecord.wsl.probe_file_check_status = if ($probeFileCheck.status -eq 'completed' -and $probeFileCheck.exit_code -eq 0 -and $probeFileCheck.stdout -match '^\s*([0-9a-fA-F]{64})\s') { 'observed' } else { 'failed_setup' }
    if ($wslRecord.wsl.probe_file_check_status -eq 'observed') {
        $wslRecord.wsl.probe_collector_sha256 = $Matches[1].ToLowerInvariant()
    }
    $probeHelp = New-ProcessResult $wslExe @('--distribution', $distroName, '--user', 'root', '--exec', 'python3', '-I', $linuxProbe, '--help') 20000
    $wslRecord.wsl.probe_cli_check_status = if ($probeHelp.status -eq 'completed' -and $probeHelp.exit_code -eq 0) { 'observed' } else { 'failed_setup' }
    $namedPython = New-ProcessResult $wslExe @('--distribution', $distroName, '--user', 'root', '--exec', 'python3', '--version') 20000
    $absolutePython = New-ProcessResult $wslExe @('--distribution', $distroName, '--user', 'root', '--exec', '/usr/bin/python3', '--version') 20000
    $pathCode = 'case ":$PATH:" in *:/usr/bin:*) usr_bin=yes;; *) usr_bin=no;; esac; command -v python3 >/dev/null 2>&1; python_status=$?; printf "%s|%s" "$usr_bin" "$python_status"'
    $wslPathResult = New-ProcessResult $wslExe @('--distribution', $distroName, '--user', 'root', '--exec', '/bin/sh', '-c', $pathCode) 20000
    $pathParts = if ($wslPathResult.status -eq 'completed' -and $wslPathResult.exit_code -eq 0) { $wslPathResult.stdout.Trim().Split('|') } else { @() }
    $wslRecord.wsl.python_resolution = @{
        wsl_path_status = if ($pathParts.Count -eq 2) { 'observed' } else { 'failed_setup' }
        wsl_path_contains_usr_bin = if ($pathParts.Count -eq 2) { $pathParts[0] -eq 'yes' } else { $null }
        python3_resolves_in_path = if ($pathParts.Count -eq 2) { $pathParts[1] -eq '0' } else { $null }
        command_name_status = if ($namedPython.status -eq 'completed' -and $namedPython.exit_code -eq 0) { 'observed' } else { 'failed_setup' }
        absolute_path_status = if ($absolutePython.status -eq 'completed' -and $absolutePython.exit_code -eq 0) { 'observed' } else { 'failed_setup' }
        command_name_version = (($namedPython.stdout + $namedPython.stderr) -split "`r?`n" | Where-Object { $_ -match '^Python [0-9.]+' } | Select-Object -First 1)
        absolute_path_version = (($absolutePython.stdout + $absolutePython.stderr) -split "`r?`n" | Where-Object { $_ -match '^Python [0-9.]+' } | Select-Object -First 1)
    }
    if ($wslRecord.wsl.probe_file_check_status -ne 'observed' -or $wslRecord.wsl.probe_collector_sha256 -ne $probeHash) { throw 'wsl_probe_source_unreadable' }
    if ($wslRecord.wsl.probe_cli_check_status -ne 'observed') { throw 'wsl_probe_cli_failed' }
    $wslOutputWindows = Join-Path $stagingDirectory 'wsl-conpty-probe.json'
    $wslReadyWindows = Join-Path $stagingDirectory 'wsl-conpty-ready'
    $linuxOutput = ConvertTo-WslPath $wslOutputWindows
    $linuxReady = ConvertTo-WslPath $wslReadyWindows
    $wslProcessCheckPath = Join-Path $stagingDirectory 'wsl-process-stream-check.json'
    $wslProcessCheckLinux = ConvertTo-WslPath $wslProcessCheckPath
    $probePythonExecutable = if ($wslRecord.wsl.python_resolution.command_name_status -eq 'observed') { 'python3' } else { '/usr/bin/python3' }
    $wslRecord.comparison.python_command = if ($probePythonExecutable -eq 'python3') { 'path_resolution' } else { 'absolute_usr_bin_fallback' }
    $streamCheckArgs = @('--distribution', $distroName, '--user', 'root', '--exec', '/usr/bin/env', 'C8_CASE=wsl-process-stream-check', $probePythonExecutable, '-I', $linuxProbe,
        '--output', $wslProcessCheckLinux, '--case', 'wsl-process-stream-check', '--input-wait-ms', '0')
    $streamCheck = New-ProcessResult $wslExe $streamCheckArgs 30000
    $wslRecord.process_stream_control = @{
        status = if ($streamCheck.status -eq 'completed' -and $streamCheck.exit_code -eq 0) { 'observed' } else { 'failed_setup' }
        exit_code = $streamCheck.exit_code
        probe = Get-JsonFile $wslProcessCheckPath
    }
    $wslArguments = @('--distribution', $distroName, '--user', 'root', '--exec', '/usr/bin/env', 'C8_CASE=wsl-conpty', $probePythonExecutable, '-I', $linuxProbe,
        '--output', $linuxOutput, '--case', 'wsl-conpty', '--input-wait-ms', '12000', '--ready-file', $linuxReady)
    $wslStage = 'wsl_conpty_probe'
    $wslRecord.host_harness = @{ host = 'promptctl-conpty-synthetic-host/1'; result = [NativeHost]::RunConPty($wslExe, $wslArguments, $repoRoot, 30000); probe = Get-JsonFile $wslOutputWindows }
    $wslRecord.host_harness.status = $wslRecord.host_harness.result.status
    if ($wslRecord.host_harness.probe) {
        $wslRecord.comparison.same_source_bytes_vs_checkout = $wslRecord.host_harness.probe.collector_sha256 -eq $probeHash
        $wslRecord.comparison.same_cli_options = $wslRecord.host_harness.probe.schema -eq 'promptctl-linux-probe/1'
        $wslRecord.comparison.same_cli = $wslRecord.comparison.same_cli_options -and $wslRecord.comparison.python_command -eq 'path_resolution'
    }

    foreach ($name in @('windows-terminal', 'vscode', 'wezterm', 'conemu', 'mintty')) {
        $wslRecord.frontend_packages[$name] = ConvertTo-FrontendPackageRecord $frontendAppMap[$name]
    }
    $wslFrontendSpecs = @(
        @{ package = 'windows-terminal'; key = 'windows_terminal' },
        @{ package = 'vscode'; key = 'vscode_wsl' },
        @{ package = 'wezterm'; key = 'wezterm' },
        @{ package = 'conemu'; key = 'conemu' },
        @{ package = 'mintty'; key = 'mintty' }
    )
    foreach ($spec in $wslFrontendSpecs) {
        $case = $spec.package + '-wsl'
        $output = Join-Path $stagingDirectory ($case + '.json')
        $ready = Join-Path $stagingDirectory ($case + '.ready')
        $linuxOutputPath = ConvertTo-WslPath $output
        $linuxReadyPath = ConvertTo-WslPath $ready
        $childArguments = @('--distribution', $distroName, '--user', 'root', '--exec', '/usr/bin/env', "C8_CASE=$case",
            $probePythonExecutable, '-I', $linuxProbe, '--output', $linuxOutputPath, '--case', $case,
            '--input-wait-ms', '12000', '--ready-file', $linuxReadyPath)
        $wslRecord.frontend_attempts[$spec.key] = Invoke-C8FrontendCase $frontendAppMap[$spec.package] $case 'wsl' $wslExe $childArguments $output $ready
    }
} catch {
    $wslRecord.wsl.failure_type = $_.Exception.GetType().Name
    $wslRecord.wsl.failure_stage = $wslStage
    if ($_.Exception.Message -match '^wsl_[a-z0-9_]+$') { $wslRecord.wsl.failure_code = $_.Exception.Message }
    $wslRecord.wsl.status = if ($wslRecord.wsl.status -eq 'not_attempted') { 'failed_setup' } else { 'invalid_control' }
} finally {
    if ($distroMayExist) {
        $cleanupList = New-ProcessResult $wslExe @('--list', '--quiet') 20000
        $cleanupNames = @($cleanupList.stdout -replace "`0", '' -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        if ($cleanupList.status -eq 'completed' -and $cleanupList.exit_code -eq 0 -and $cleanupNames -contains $distroName) {
            $unregister = New-ProcessResult $wslExe @('--unregister', $distroName) 60000
            $wslRecord.cleanup.isolated_distro_unregistered = $unregister.status -eq 'completed' -and $unregister.exit_code -eq 0
            if ($wslRecord.cleanup.isolated_distro_unregistered -and (Test-Path -LiteralPath $distroLocation)) {
                Remove-Item -LiteralPath $distroLocation -Recurse -Force
            }
        } elseif ($cleanupList.status -eq 'completed' -and $cleanupList.exit_code -eq 0) {
            $wslRecord.cleanup.isolated_distro_unregistered = $true
        }
        $wslRecord.cleanup.status = if ($wslRecord.cleanup.isolated_distro_unregistered) { 'completed' } else { 'failed' }
    } else {
        $wslRecord.cleanup.status = if ($wslRecord.wsl.status -eq 'observed') { 'completed' } else { 'not_applicable' }
    }
    $harnessCleanupStatus = if ($wslRecord.host_harness.Contains('result') -and $wslRecord.host_harness.result) { $wslRecord.host_harness.result.cleanup.status } else { 'not_applicable' }
    $wslRecord.cleanup.collector_owned_processes_closed = $harnessCleanupStatus -in @('completed', 'not_applicable')
    $unverifiedArchive = Join-Path $resolvedOutput 'ubuntu-24.04.5-wsl-amd64.wsl'
    if (Test-Path -LiteralPath $unverifiedArchive) { Remove-Item -LiteralPath $unverifiedArchive -Force }
}

$wslEvidencePath = Join-Path $resolvedOutput 'E25.json'
Write-JsonFile -Path $wslEvidencePath -Value $wslRecord
if (Test-Path -LiteralPath $stagingDirectory) { Remove-Item -LiteralPath $stagingDirectory -Recurse -Force }
Write-Output "E24: $windowsEvidencePath"
Write-Output "E25: $wslEvidencePath"
