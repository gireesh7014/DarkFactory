param(
    [ValidateSet('Prepare','Probe','Create')][string]$Action = 'Prepare',
    [ValidateSet('opencode/hy4-flash-free','opencode/deepseek-v4.1-flash-free',
        'openrouter/nvidia/nemotron-3.5-super-vl:free','google/gemma-4-31b-it',
        'google/gemini-3.5-flash-lite')]
    [string]$Model = 'openrouter/nvidia/nemotron-3.5-super-vl:free',
    [switch]$GoogleFreeProject
)
$ErrorActionPreference = 'Stop'
if ($Model.StartsWith('google/') -and -not $GoogleFreeProject) {
    throw 'Google routes require a confirmed free project. Use -GoogleFreeProject after verifying it.'
}
$work = Join-Path $PSScriptRoot '.local\band-work'
$repo = Join-Path $work 'toy-result'
$release = Join-Path $PSScriptRoot '.local\starfield-buildathon-2026'
$roles = @('Coordinator','Implementer','Reviewer')
$provider = switch ($Model.Split('/')[0]) {
    'openrouter' { 'OpenRouter' }
    'google' { 'Google Gemini API' }
    'opencode' { 'OpenCode Console' }
}
$utf8 = New-Object System.Text.UTF8Encoding($false)
if ($Action -eq 'Prepare') {
    if (Test-Path -LiteralPath "$repo\.git") {
        git -C $repo rev-parse --verify --quiet HEAD | Out-Null
        if ($LASTEXITCODE -eq 0) { throw 'Existing Toy history. Resume the room without re-seeding.' }
    }
    python -B (Join-Path $PSScriptRoot 'bootstrap.py')
    if ($LASTEXITCODE) { throw 'Kickoff verification failed' }
    New-Item -ItemType Directory -Force -Path "$repo\mandates","$repo\stage-1" | Out-Null
    if (-not (Test-Path -LiteralPath "$repo\.git")) {
        git -C $repo init -b main
        if ($LASTEXITCODE) { throw 'Git init failed' }
    }
    git -C $repo config core.autocrlf false
    git -C $repo config core.filemode false
    foreach ($file in Get-ChildItem -LiteralPath "$release\scaffold" -File) {
        $dest = Join-Path "$repo\stage-1" $file.Name
        if (-not (Test-Path -LiteralPath $dest)) { Copy-Item -LiteralPath $file.FullName -Destination $dest }
    }
    foreach ($role in $roles) {
        $slug = $role.ToLowerInvariant()
        $src = "$release\challenges\toy\mandates\$slug.md"
        $dest = "$repo\mandates\$slug.md"
        $body = [IO.File]::ReadAllText($src).Split(@("Effort:`n"), [StringSplitOptions]::None)[1]
        if (-not $body) { throw "Unexpected sample mandate $slug" }
        $content = "Harness: OpenCode`nModel: $Model`nProvider: $provider (hosted)`n`n# $slug`n" + $body
        if ((Test-Path $dest) -and ([IO.File]::ReadAllText($dest) -ne $content)) {
            throw "Existing mandate differs. Preserve the run and use a fresh workspace."
        }
        [IO.File]::WriteAllText($dest, $content, $utf8)
    }
    Write-Output "Practice checkout $repo"
    return
}
if (-not (Test-Path "$repo\.git")) { throw 'Run Prepare first' }
$existing = @(band list)
if ($LASTEXITCODE) { throw 'Start Band Desktop and run band preflight first' }
foreach ($role in $roles) {
    $slug = $role.ToLowerInvariant()
    $path = "$repo\mandates\$slug.md"
    if (-not ([IO.File]::ReadAllText($path).StartsWith("Harness: OpenCode`nModel: $Model`n"))) {
        throw "Runtime and mandate disagree for $role"
    }
    $options = @('agent','create','--session',"toy-$slug",'--name',$role,'--handle',$slug,
        '--description',"Toy practice $role",'--transport','opencode','--cwd',$repo,
        '--spawn-cwd',$repo,'--runtime-model',$Model,'--git-author-name',$role,
        '--git-author-email',"$slug@example.test",'--json')
    if ($Action -eq 'Probe') {
        $response = band @options --dry-run
    } else {
        if ($existing -match "/$slug\s") {
            Write-Output "Existing $role skipped. Check its model, path and mandate separately."
            continue
        }
        $response = band @options --instructions-file $path
    }
    if ($LASTEXITCODE) { throw "BAND $Action failed for $role. $response" }
    $result = $response | ConvertFrom-Json
    if (-not $result.ok) { throw "$role failed. $($result.error)" }
    if ($Action -eq 'Create') {
        if (-not $result.instructions_saved) { throw "Check instructions for $role" }
        band --session "toy-$slug" agent access set --chats own --grant send_as_owner=off --grant manage_chat_people=off --grant credentials=off --grant files_outside_workspace=off --grant manage_agent_runtimes=off --grant create_hosted_agents=off --grant manage_teams=off --grant routines=off --grant provider_programs=off --grant integrations=off | Out-Null
        if ($LASTEXITCODE) { throw "Check grants for $role before dispatch" }
    }
    Write-Output "$role $Action OK"
}
