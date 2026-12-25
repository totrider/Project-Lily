# Regenerates every Lily sprite: pixel-art generator -> Godot assets -> Godot import, then checks the import.
# Run from anywhere:  powershell -File Art\Pipeline\make_sprites.ps1
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$godot = "C:\Godot\Godot_v4.7.2-stable_mono_win64_console.exe"
$tmp = "$root\Art\Work\drawn"
$out = "$root\assets\sprites\lily"
$imported = "$root\.godot\imported"
New-Item -ItemType Directory -Force $tmp, $out | Out-Null

# 1. Draw the frames into an empty work folder (old frames there would be installed again).
Remove-Item "$tmp\*.png" -ErrorAction SilentlyContinue
python -I "$root\Art\Pipeline\lily_anim.py" $tmp "$out\animations.json"
if ($LASTEXITCODE -ne 0) { Write-Error "The sprite generator failed; nothing was installed."; exit 1 }
# The art with generators of their own goes through the same work folder, or step 2 would remove it.
foreach ($extra in "lily_presents", "lily_traps", "lily_thief", "lily_expedition", "lily_food", "lily_cooking") {
    python -I "$root\Art\Pipeline\$extra.py" $tmp | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Error "The generator $extra failed; nothing was installed."; exit 1 }
}
$frames = Get-ChildItem "$tmp\*_[0-9][0-9].png"
if (-not $frames) { Write-Error "The generator wrote no frames; nothing was installed."; exit 1 }

# 2. Install: remove frames that no longer exist (with their .import files), then copy the new ones.
$names = $frames | ForEach-Object { $_.Name }
Get-ChildItem "$out\*.png" | Where-Object { $names -notcontains $_.Name } | ForEach-Object {
    Remove-Item $_.FullName, "$($_.FullName).import" -Force -ErrorAction SilentlyContinue
}
$frames | Copy-Item -Destination $out -Force

# 2b. Her clothes as layers (lily_items_build.py): the bare frames she is put together on (assets/sprites/lily_base) and what
#     each item changes (assets/sprites/items/<id>), one sheet each. Run it after her own frames are installed: it measures against them.
python "$root\Art\Pipeline\lily_items_build.py"
if ($LASTEXITCODE -ne 0) { Write-Error "Building the clothes layers failed."; exit 1 }

# 3. Import. Godot's cached textures for these frames are deleted first, so every frame is converted again, and the import
#    runs headless with the call operator (Start-Process split the project path at its space, so Godot exited at once).
if (Test-Path $imported) {
    foreach ($n in $names) { Get-ChildItem $imported -Filter "$n-*" | Remove-Item -Force }
}
$stale = $names
foreach ($pass in 1, 2, 3) {
    & $godot --headless --path $root --import 2>&1 | Out-Null
    $stale = @($names | Where-Object {
        $png = Get-Item "$out\$_"
        -not (Get-ChildItem $imported -Filter "$_-*.ctex" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $png.LastWriteTime })
    })
    $layerStale = @(Get-ChildItem "$root\assets\sprites\items\*.png", "$root\assets\sprites\lily_base.png" | Where-Object { -not (Test-Path "$($_.FullName).import") })
    if ($stale.Count -eq 0 -and $layerStale.Count -eq 0) { break }
}

# 4. Report honestly.
if ($stale.Count -gt 0) {
    Write-Error "$($stale.Count) of $($names.Count) frames were NOT imported (first: $($stale[0])). The game would show old art."
    exit 1
}
if ($layerStale.Count -gt 0) {
    Write-Error "$($layerStale.Count) clothes layers were NOT imported (first: $($layerStale[0].FullName))."
    exit 1
}
"sprites updated in $out ($($names.Count) frames, all imported, $pass import pass(es))"
