# M13.8. Only in the private Windows job after package and WSL verification.
function Get-EditorLaunch([hashtable]$App, [ValidateSet('native','wsl')][string]$Target,
                          [string]$Command, [string[]]$Arguments, [string]$CaseDir) {
    if ($App.status -ne 'available' -or $App.name -ne 'vscode') { throw 'Expected verified editor.' }
    $fixture = Join-Path $App.root "observer-$Target"
    $options = @{ root = $CaseDir; authority = $null; command = $Command; args = $Arguments }
    if ($Target -eq 'wsl') {
        # [LAW:one-source-of-truth] Use M13.4b's pinned extension and distribution-specific URI.
        $launch = Get-RemoteEditorLaunch -App $App -Arguments $Arguments
        if ($launch.status -ne 'ready') { return $launch }
        $userData = $launch.arguments[[array]::IndexOf($launch.arguments, '--user-data-dir') + 1]
        $options.authority = 'wsl+' + $Arguments[[array]::IndexOf($Arguments, '--distribution') + 1]
        $exec = [array]::IndexOf($Arguments, '--exec')
        $options.command = $Arguments[$exec + 1]
        $options.args = $Arguments[($exec + 2)..($Arguments.Length - 1)]
    } else {
        $userData = Join-Path $App.root 'native-user'
        $extensions = Join-Path $App.root 'native-extensions'
        [System.IO.Directory]::CreateDirectory($extensions) | Out-Null
        $launch = @{
            status = 'ready'; category = 'local-editor-terminal'; file = $App.file
            arguments = @('--user-data-dir',$userData,'--extensions-dir',$extensions,'--new-window')
        }
    }
    # [LAW:single-enforcer] Only the observer creates a terminal. No startup shell or restored session.
    $user = Join-Path $userData 'User'
    [System.IO.Directory]::CreateDirectory($user) | Out-Null
    Write-JsonFile (Join-Path $user 'settings.json') @{
        'window.title' = "C8_READY_vscode-$Target"
        'workbench.startupEditor' = 'none'
        'workbench.tips.enabled' = $false
        'workbench.secondarySideBar.defaultVisibility' = 'hidden'
        'workbench.colorTheme' = 'Default Dark Modern'
        'chat.disableAIFeatures' = $true
        'terminal.integrated.shellIntegration.enabled' = $false
        'terminal.integrated.gpuAcceleration' = 'off'
        'terminal.integrated.enablePersistentSessions' = $false
        'terminal.integrated.initialHint' = $false
        'extensions.autoUpdate' = $false
        'telemetry.telemetryLevel' = 'off'
        'update.mode' = 'none'
    }
    [System.IO.Directory]::CreateDirectory($fixture) | Out-Null
    Write-JsonFile (Join-Path $fixture 'package.json') @{
        name = 'terminal-pair'; publisher = 'local'; version = '0.0.1'
        engines = @{ vscode = '^1.100.0' }; main = './editor.cjs'
        extensionKind = @('ui'); activationEvents = @('onStartupFinished')
    }
    Write-JsonFile (Join-Path $fixture 'settings.json') $options
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'editor.cjs') -Destination $fixture
    $launch.arguments += @("--extensionDevelopmentPath=$fixture",'--skip-welcome','--skip-release-notes',
                           '--disable-workspace-trust')
    return $launch
}
