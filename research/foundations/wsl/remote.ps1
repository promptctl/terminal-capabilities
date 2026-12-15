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
        $extension.stage = 'install'
        $install = New-ProcessResult $App.file (@($cli) + $profileArguments + @('--install-extension',$id)) 90000 $envForCLI
        $extension.exit_code = $install.exit_code
        $extension.install = $install.status
        if ($install.exit_code -ne 0) { return $launch }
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
