# Dot-sourced by capture.ps1 on a disposable Windows runner.
. (Join-Path $PSScriptRoot '..\wsl\remote.ps1')

# [LAW:one-source-of-truth] These releases identify both what we execute and what appears in E24/E25.
function Get-FrontendPackages([string]$Root) {
    $packages = @(
        @{
            name = 'windows-terminal'; exe = 'WindowsTerminal.exe'; version = '1.25.3131.0'
            source = 'https://github.com/microsoft/terminal/releases/download/v1.25.3131.0/Microsoft.WindowsTerminal_1.25.3131.0_x64.zip'
            digest = '273d6f1502eca1b5bd95c43f5d4d7ec72cc503df340102f8659717e5bead3437'
        },
        @{
            name = 'wezterm'; exe = 'wezterm-gui.exe'; version = '20240203-110809-5046fc22'
            source = 'https://github.com/wezterm/wezterm/releases/download/20240203-110809-5046fc22/WezTerm-windows-20240203-110809-5046fc22.zip'
            digest = '57e5d03b585303d81e8b8e96d1230362852eb39aca92b3b29c7a42cfb82f9ac4'
        },
        @{
            name = 'conemu'; exe = 'ConEmu64.exe'; version = '23.07.24'
            source = 'https://github.com/ConEmu/ConEmu/releases/download/v23.07.24/ConEmuPack.230724.7z'
            digest = '2a9b98ebecaede62665ef427b05b3a5ccdac7bd3202414fc0f4c10825b4f4ea2'
        },
        @{
            name = 'vscode'; exe = 'Code.exe'; version = '1.150.0'
            source = 'https://vscode.download.prss.microsoft.com/dbazure/download/stable/c1c08d4bc39acf595a956a93846b9cd257d466af/VSCode-win32-x64-1.150.0.zip'
            digest = '8c9d11299e55e46248c344542a9aa0b4943297ff06665fed4c3033b1c6e30f01'
        }
    )
    foreach ($pkg in $packages) {
        $directory = Join-Path $Root $pkg.name
        $app = @{
            name = $pkg.name; status = 'failed_setup'; version = $pkg.version
            package_sha256 = $null; source = $pkg.source; failure = 'prepare'
            file = $null; root = $directory
        }
        try {
            [System.IO.Directory]::CreateDirectory($directory) | Out-Null
            $archive = Join-Path $directory ([System.IO.Path]::GetFileName($pkg.source))
            $app.failure = 'download'
            $fetch = New-ProcessResult 'curl.exe' @('--fail','--silent','--show-error','--location','--proto','=https','--max-time','150','--output',$archive,$pkg.source) 160000
            if ($fetch.exit_code -ne 0) { $app; continue }
            $app.failure = 'checksum'
            $app.package_sha256 = Get-Sha256 $archive
            if ($app.package_sha256 -ne $pkg.digest) { $app; continue }
            $app.failure = 'extract'
            $unpack = New-ProcessResult '7z.exe' @('x','-y',"-o$directory",$archive) 120000
            if ($unpack.exit_code -ne 0) { $app; continue }
            $app.failure = 'executable_missing_or_ambiguous'
            $match = @(Get-ChildItem -LiteralPath $directory -Recurse -File -Filter $pkg.exe)
            if ($match.Count -eq 1) {
                $app.file = $match[0].FullName
                $app.status = 'available'
                $app.failure = $null
            }
        } catch { $app.failure += '/' + $_.Exception.GetType().Name }
        $app
    }

    $mintty = Join-Path $env:ProgramFiles 'Git\usr\bin\mintty.exe'
    $app = @{
        name = 'mintty'; status = 'failed_setup'; version = $null
        package_sha256 = $null; source = 'Git for Windows runner executable'
        failure = 'executable_missing'; file = $null; root = $Root
    }
    if (Test-Path -LiteralPath $mintty -PathType Leaf) {
        $app.file = $mintty
        $app.package_sha256 = Get-Sha256 $mintty
        $app.version = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($mintty).FileVersion
        if (-not $app.version) {
            $version = New-ProcessResult $mintty @('--version') 5000
            if ($version.stdout -match 'mintty ([\d.]+)') { $app.version = $Matches[1] }
        }
        $app.failure = 'unknown_version'
        if ($app.version) { $app.status = 'available'; $app.failure = $null }
    }
    $app
}

function Get-FrontendLaunch([hashtable]$App, [string]$Command, [string[]]$Arguments,
                            [ValidateSet('native','wsl')][string]$Target) {
    if ($App.status -ne 'available') { throw 'Cannot launch an unverified frontend.' }
    $launch = @{ status = 'ready'; category = $null; file = $App.file; arguments = @() }
    $child = @($Command) + $Arguments
    switch ($App.name) {
        'windows-terminal' {
            $directory = [System.IO.Path]::GetDirectoryName($App.file)
            [System.IO.File]::WriteAllText((Join-Path $directory '.portable'), '')
            $settings = Join-Path $directory 'settings'
            [System.IO.Directory]::CreateDirectory($settings) | Out-Null
            Write-JsonFile (Join-Path $settings 'settings.json') @{
                initialCols = 80; initialRows = 24
                profiles = @{ defaults = @{ startingDirectory = $directory } }
            }
            $launch.category = 'portable-new-window-new-tab'
            $launch.arguments = @('-w','new','new-tab') + $child
        }
        'wezterm' {
            $launch.category = 'private-gui-software-renderer'
            $configPath = Join-Path $App.root 'wezterm.lua'
            [System.IO.File]::WriteAllText($configPath, "return {front_end='Software',check_for_updates=false}")
            $launch.arguments = @('--config-file',$configPath,'start','--always-new-process','--') + $child
        }
        'conemu' {
            $launch.category = 'basic-new-process'
            $launch.arguments = @('-basic','-NoSingle','-NoUpdate','-Title',"C8_READY_conemu-$Target",'-run') + $child
        }
        'mintty' {
            if ($Target -ne 'wsl') { return @{ status = 'unavailable'; category = 'wsl-only-control' } }
            $launch.category = 'git-for-windows-msys-wsl-exec'
            $launch.arguments = @('-e','/usr/bin/env','MSYS2_ARG_CONV_EXCL=*') + $child
        }
        'vscode' {
            if ($Target -eq 'wsl') {
                return Get-RemoteEditorLaunch -App $App -Arguments $Arguments
            }
            $launch.category = 'empty-profile-terminal-startup'
            $profilePath = Join-Path $App.root 'isolated-profile'
            $user = Join-Path $profilePath 'User'
            [System.IO.Directory]::CreateDirectory($user) | Out-Null
            $settings = @{
                'terminal.integrated.profiles.windows' = @{ C8 = @{ path = $Command; args = $Arguments } }
                'terminal.integrated.defaultProfile.windows' = 'C8'
                'terminal.integrated.shellIntegration.enabled' = $false
                'terminal.integrated.hideOnStartup' = 'never'
                'workbench.startupEditor' = 'terminal'
                'window.title' = 'C8_READY_vscode-native'
                'update.mode' = 'none'
                'telemetry.telemetryLevel' = 'off'
            }
            Write-JsonFile (Join-Path $user 'settings.json') $settings
            $launch.arguments = @('--user-data-dir',$profilePath,'--disable-extensions','--new-window')
        }
        default { throw 'Unknown frontend.' }
    }
    return $launch
}
