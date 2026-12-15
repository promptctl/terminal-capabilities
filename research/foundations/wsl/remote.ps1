# M13.4b runs only in the disposable Windows job, after the isolated distro has been verified.
function Get-RemoteEditorLaunch([hashtable]$App, [string[]]$Arguments) {
    $profilePath = Join-Path $App.root 'remote-user'
    $extensions = Join-Path $App.root 'remote-extensions'
    $user = Join-Path $profilePath 'User'
    $id = 'ms-vscode-remote.remote-wsl'
    $extension = @{ id = $id; version = $null; manifest_sha256 = $null; stage = 'prepare' }
    $launch = @{ status = 'unavailable'; category = 'remote-wsl-setup'; extension = $extension }
    try {
        [System.IO.Directory]::CreateDirectory($user) | Out-Null
        [System.IO.Directory]::CreateDirectory($extensions) | Out-Null
        $distro = [array]::IndexOf($Arguments, '--distribution')
        $exec = [array]::IndexOf($Arguments, '--exec')
        if ($distro -lt 0 -or $exec -lt 0 -or $Arguments[$exec+1] -ne '/usr/bin/env') {
            $extension.stage = 'missing-distribution-or-linux-command'
            return $launch
        }
        $authority = 'wsl+' + $Arguments[$distro+1]
        # The Linux profile starts the exact same env + python argv inside the remote terminal.
        $settings = @{
            'terminal.integrated.profiles.linux' = @{
                C8 = @{ path = '/usr/bin/env'; args = $Arguments[($exec+2)..($Arguments.Length-1)] }
            }
            'terminal.integrated.defaultProfile.linux' = 'C8'
            'terminal.integrated.shellIntegration.enabled' = $false
            'terminal.integrated.hideOnStartup' = 'never'
            'workbench.startupEditor' = 'terminal'
            'window.title' = 'C8_READY_vscode-wsl'
            'extensions.autoUpdate' = $false
            'telemetry.telemetryLevel' = 'off'
            'update.mode' = 'none'
        }
        Write-JsonFile (Join-Path $user 'settings.json') $settings
        $profileArguments = @('--user-data-dir',$profilePath,'--extensions-dir',$extensions)
        $envForCLI = Get-SafeLaunchEnvironment
        $envForCLI.ELECTRON_RUN_AS_NODE = '1'
        $cli = Join-Path $App.root 'resources\app\out\cli.js'
        # [LAW:verifiable-goals] Pin the Marketplace payload independently of editor install status.
        $extension.stage = 'marketplace'
        $extension.source = 'https://marketplace.visualstudio.com/_apis/public/gallery/publishers/ms-vscode-remote/vsextensions/remote-wsl/1.104.7/vspackage'
        $vsix = Join-Path $App.root 'remote-wsl.vsix'
        $download = New-ProcessResult 'curl.exe' @('--fail','--silent','--location','--proto','=https','--max-time','45','--output',$vsix,$extension.source) 50000
        if ($download.exit_code -ne 0) { return $launch }
        if ((Get-Sha256 $vsix) -eq '2ce46f606a385fd0012b882f0f9cc6b90c14a0de58d6e88faa7a52e25a9f253b') {
            $wrapped = [System.IO.File]::OpenRead($vsix)
            $gzip = [System.IO.Compression.GZipStream]::new($wrapped,[System.IO.Compression.CompressionMode]::Decompress)
            $vsix = Join-Path $App.root 'remote-wsl-unpacked.vsix'
            $plain = [System.IO.File]::Create($vsix)
            try { $gzip.CopyTo($plain) } finally { $plain.Dispose(); $gzip.Dispose(); $wrapped.Dispose() }
        }
        $extension.stage = 'checksum'
        $extension.vsix_sha256 = Get-Sha256 $vsix
        if ($extension.vsix_sha256 -ne '859c5cce8355f262a72b4ce6b28602d2a7a7617d82f64703f3783aba4ae4bd3b') { return $launch }
        $extension.stage = 'install'
        $install = New-ProcessResult $App.file (@($cli) + $profileArguments + @('--install-extension',$vsix)) 90000 $envForCLI
        $extension.exit_code = $install.exit_code
        $extension.install = $install.status
        if ($install.exit_code -ne 0) {
            $extension.error_codes = @([regex]::Matches(($install.stdout + $install.stderr), '\b(?:ERR_[A-Z_]+|E[A-Z]{3,30})\b') | ForEach-Object { $_.Value })
            return $launch
        }
        $extension.stage = 'check-installed-extension'
        $installed = @(Get-ChildItem -LiteralPath $extensions -Directory -Filter "$id-*")
        if ($installed.Count -ne 1) { return $launch }
        $manifest = Join-Path $installed[0].FullName 'package.json'
        $metadata = Get-JsonFile $manifest
        if (($metadata.publisher + '.' + $metadata.name) -ne $id) { return $launch }
        $extension.version = $metadata.version
        $extension.manifest_sha256 = Get-Sha256 $manifest
        $extension.stage = 'installed'
        $launch.file = $App.file
        $launch.arguments = $profileArguments + @('--new-window','--skip-welcome','--folder-uri',"vscode-remote://$authority/tmp/")
        $launch.category = 'remote-wsl-linux-terminal'
        $launch.status = 'ready'
    } catch {
        $extension.failure = $_.Exception.GetType().Name
    }
    return $launch
}
