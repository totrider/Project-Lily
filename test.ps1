# Runs the self-test from a frozen copy of the project, with its own saved-data folder, so edits, builds and other test
# runs going on in the meantime cannot disturb it. Headless: shows nothing and never touches the mouse.
#
#   .\test.ps1 traps,props      only those groups (what you use while working on something)
#   .\test.ps1                  everything, split over several processes
#   .\test.ps1 -List            the group names
param(
    [string[]]$Only,
    [int]$Jobs = 4,
    [switch]$List
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$all = [regex]::Matches((Get-Content "$root\src\App\AppQuietTest.cs" -Raw), '(?m)^\s+\("(\w+)", (?:Now\()?Test\w+\)?\),') | ForEach-Object { $_.Groups[1].Value }
if ($List) { $all -join ', '; exit 0 }
$Only = @($Only | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$unknown = @($Only | Where-Object { $all -notcontains $_ })
if ($unknown) { "No test group called: $($unknown -join ', ')"; "Groups: $($all -join ', ')"; exit 2 }

$godot = $env:GODOT_EXE
if (-not $godot -and (Test-Path "$root\build\Lily.launch.cfg")) {
    $godot = (Get-Content "$root\build\Lily.launch.cfg" | Where-Object { $_ -like 'godot=*' } | Select-Object -First 1) -replace '^godot=', ''
}
if (-not $godot -or -not (Test-Path $godot)) { "Godot not found: set GODOT_EXE, or godot=<path> in build\Lily.launch.cfg"; exit 2 }
$console = $godot -replace '(?<!_console)\.exe$', '_console.exe'
if (Test-Path $console) { $godot = $console }

$clock = [Diagnostics.Stopwatch]::StartNew()
# A few copies are kept and only updated (copying everything takes half a minute). Each run holds one for itself by
# keeping its lock file open; the next run gets the next free one.
$base = Join-Path $env:TEMP ("lily-selftest\" + ($root -replace '[^A-Za-z0-9]+', '-'))
New-Item -ItemType Directory -Force $base | Out-Null
$lock = $null
for ($slot = 0; -not $lock; $slot++) {
    if ($slot -ge 8) { "Eight test runs are already going: wait for one to finish"; exit 2 }
    try { $lock = [IO.File]::Open("$base\$slot.lock", 'OpenOrCreate', 'ReadWrite', 'None'); $work = "$base\$slot" } catch [IO.IOException] { }
}
$copy = "$work\project"
$code = 1
try {
    robocopy $root $copy /MIR /XD "$copy\build" "$copy\.godot\mono" "$copy\UiaHelper\bin" "$copy\UiaHelper\obj" "$root\.git" "$root\Art" "$root\Docs" "$root\Design" "$root\build" "$root\Launcher" "$root\assets\reference" "$root\.godot\mono" "$root\.godot\editor" "$root\UiaHelper\bin" "$root\UiaHelper\obj" /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "copying the project failed" }
    # the window-parts helper as already built (same file times, so the build does not make it again)
    if (Test-Path "$root\build\LilyUia.exe") { robocopy "$root\build" "$copy\build" LilyUia.* /NFL /NDL /NJH /NJS /NP | Out-Null }

    $build = dotnet build "$copy\Lily.csproj" --nologo -v q --no-incremental 2>&1
    if ($LASTEXITCODE -ne 0) {
        "BUILD FAILED (the copy holds the files as they are right now, other people's half-finished ones too):"
        $build | Where-Object { "$_" -match ': error ' } | Select-Object -Unique -First 15 | ForEach-Object { "$_".Replace($copy, '.') }
        exit 1
    }
    if (-not (Test-Path "$copy\.godot\imported")) { & $godot --headless --path $copy --import | Out-Null }

    # share the groups out: longest first (by the last run's times), each to the process with the least to do
    $timesFile = "$root\build\selftest-times.json"
    $times = @{}
    if (Test-Path $timesFile) { (Get-Content $timesFile -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $times[$_.Name] = [double]$_.Value } }
    $run = if ($Only) { @($all | Where-Object { $Only -contains $_ }) } else { @($all) }
    $count = [Math]::Max(1, [Math]::Min($Jobs, $run.Count))
    $buckets = @(0..($count - 1) | ForEach-Object { [pscustomobject]@{ Load = 0.0; Names = [Collections.Generic.List[string]]::new() } })
    foreach ($name in ($run | Sort-Object { if ($times.ContainsKey($_)) { -$times[$_] } else { -10 } })) {
        $b = $buckets | Sort-Object Load | Select-Object -First 1
        $b.Names.Add($name)
        $b.Load += if ($times.ContainsKey($name)) { $times[$name] + 0.1 } else { 10 }
    }

    $appData = $env:APPDATA
    $procs = @()
    for ($i = 0; $i -lt $count; $i++) {
        Remove-Item -LiteralPath "$work\data$i" -Recurse -Force -ErrorAction SilentlyContinue      # saved data starts empty
        New-Item -ItemType Directory -Force "$work\data$i" | Out-Null
        $env:APPDATA = "$work\data$i"          # Godot keeps her saved files under it: one folder per process
        $names = $buckets[$i].Names -join ','
        $p = Start-Process $godot -ArgumentList "--headless --path `"$copy`" -- --selftest --only=$names" -NoNewWindow -PassThru `
            -RedirectStandardOutput "$work\out$i.txt" -RedirectStandardError "$work\err$i.txt"
        $null = $p.Handle                      # (without this the exit code is lost)
        $procs += $p
    }
    $env:APPDATA = $appData
    $procs | ForEach-Object { if (-not $_.WaitForExit(900000)) { $_.Kill() } }

    $passed = 0; $failed = 0; $broken = @()
    for ($i = 0; $i -lt $count; $i++) {
        $group = ''
        $finished = $false
        foreach ($line in (Get-Content "$work\out$i.txt" -Encoding UTF8)) {
            if ($line -match '^GROUP: (\w+)') { $group = $Matches[1] }
            elseif ($line -match '^TIME: (\w+) (\d+)') { $times[$Matches[1]] = [double]$Matches[2] }
            elseif ($line -like 'PASS:*') { $passed++ }
            elseif ($line -like 'FAIL:*') { $failed++; "[$group] $line" }
            elseif ($line -like 'SELFTEST RESULT:*') { $finished = $true }
        }
        if (-not $finished) { $broken += "$($buckets[$i].Names -join ',') (stopped in '$group')"; Get-Content "$work\err$i.txt" -Tail 15 }
    }
    if (Test-Path "$root\build") { $times | ConvertTo-Json | Set-Content $timesFile -Encoding utf8 }
    $broken | ForEach-Object { "DID NOT FINISH: $_" }
    $what = if ($Only) { $run -join ',' } else { 'everything' }
    "$what : $passed passed, $failed failed, in $([int]$clock.Elapsed.TotalSeconds) s"
    $code = if ($failed -or $broken -or $passed -eq 0) { 1 } else { 0 }
}
finally {
    $lock.Close()
}
exit $code
