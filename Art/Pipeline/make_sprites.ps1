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
foreach ($extra in "lily_presents", "lily_traps", "lily_thief", "lily_expedition", "lily_food") {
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

# 2b. Seasonal outfits (lily_outfits.py): the same frames drawn wearing each outfit, cut to her own frame box. Only the
#     frames that differ from her own are installed (assets/sprites/lily_outfits/<name>/, plus faces.json: an outfit's face
#     strips have their own layout); the game takes everything else from her own set.
$outfitRoot = "$root\assets\sprites\lily_outfits"
$outfitNames = @((python -I "$root\Art\Pipeline\lily_outfits.py" --names) -split "\s+" | Where-Object { $_ })
$outfitNew = @()
foreach ($o in $outfitNames) {
    $otmp = "$root\Art\Work\drawn_outfits\$o"
    $odst = "$outfitRoot\$o"
    New-Item -ItemType Directory -Force $otmp, $odst | Out-Null
    Get-ChildItem $otmp -File | Remove-Item -Force
    python -I "$root\Art\Pipeline\lily_anim.py" $otmp "--outfit=$o" "--like=$out\animations.json" | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Error "The sprite generator failed for the outfit '$o'."; exit 1 }
    Copy-Item "$otmp\faces.json" $odst -Force
    $keep = @("faces.json")
    foreach ($f in Get-ChildItem "$otmp\*_[0-9][0-9].png") {
        $own = "$tmp\$($f.Name)"
        $hash = (Get-FileHash $f.FullName).Hash
        if ((Test-Path $own) -and ((Get-FileHash $own).Hash -eq $hash)) { continue }      # the same as her own frame
        $keep += $f.Name
        $dst = "$odst\$($f.Name)"
        if (-not (Test-Path $dst) -or ((Get-FileHash $dst).Hash -ne $hash)) {
            Copy-Item $f.FullName $dst -Force
            Remove-Item "$dst.import" -Force -ErrorAction SilentlyContinue                # makes Godot import it again
            $outfitNew += $dst
        }
    }
    Get-ChildItem $odst -File | Where-Object { $_.Extension -ne ".import" -and $keep -notcontains $_.Name } | ForEach-Object {
        Remove-Item $_.FullName, "$($_.FullName).import" -Force -ErrorAction SilentlyContinue
    }
}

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
    $outfitStale = @($outfitNew | Where-Object { -not (Test-Path "$_.import") })
    if ($stale.Count -eq 0 -and $outfitStale.Count -eq 0) { break }
}

# 4. Report honestly.
if ($stale.Count -gt 0) {
    Write-Error "$($stale.Count) of $($names.Count) frames were NOT imported (first: $($stale[0])). The game would show old art."
    exit 1
}
if ($outfitStale.Count -gt 0) {
    Write-Error "$($outfitStale.Count) outfit frames were NOT imported (first: $($outfitStale[0]))."
    exit 1
}
"sprites updated in $out ($($names.Count) frames, all imported, $pass import pass(es)); $($outfitNames.Count) outfits in $outfitRoot ($($outfitNew.Count) frames new or changed)"
