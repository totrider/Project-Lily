# Regenerates every Lily sprite: pixel-art generator -> Godot assets -> Godot import, then checks the import.
# Run from anywhere:  powershell -File Art\Pipeline\make_sprites.ps1
# Quick, while working on clothes:  ... make_sprites.ps1 -Items black_mane,claw_arm   draws only those pieces (about a
# minute). Her own frames and every other piece are left as they are, so run it without -Items before committing a change
# to drawing code that other pieces share.
param([switch]$Force, [string]$Items)
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$godot = "C:\Godot\Godot_v4.7.2-stable_mono_win64_console.exe"
$tmp = "$root\Art\Work\drawn"
$out = "$root\assets\sprites\lily"
$imported = "$root\.godot\imported"
New-Item -ItemType Directory -Force $tmp, $out | Out-Null
$only = @($Items -split "[, ]+" | Where-Object { $_ })

if ($only.Count -gt 0) {
    python "$root\Art\Pipeline\lily_items_build.py" $only
    if ($LASTEXITCODE -ne 0) { Write-Error "Building the clothes layers failed."; exit 1 }
}
else {

# 1. Draw. Her own frames are only drawn again when something they are drawn from has changed (lily_cache.py; -Force draws
#    everything). The smaller generators are quick and always run, into the emptied work folder.
$own = "$root\Art\Work\drawn_own"
python -I "$root\Art\Pipeline\lily_cache.py" $own "$out\animations.json" $(if ($Force) { "--force" })
if ($LASTEXITCODE -ne 0) { Write-Error "The sprite generator failed; nothing was installed."; exit 1 }
Remove-Item "$tmp\*.png" -ErrorAction SilentlyContinue
foreach ($extra in "lily_presents", "lily_traps", "lily_birds", "lily_expedition", "lily_food", "lily_cooking", "lily_camp", "lily_pot", "lily_dragon_oven", "lily_fishing", "lily_waters", "lily_plants", "lily_plants_more", "lily_tiberium", "lily_cow", "lily_mandrake", "lily_sunflower", "lily_peashooter", "lily_beanstalk", "lily_piranha", "lily_dancing_flower", "lily_poppies", "lily_dandelion", "lily_bomb", "lily_meteor", "lily_egg_export", "lily_dino_export", "lily_junk_export", "lily_rootlings", "lily_salads", "lily_hunt", "lily_target", "lily_joke_finds", "lily_envelope") {
    python -I "$root\Art\Pipeline\$extra.py" $tmp | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Error "The generator $extra failed; nothing was installed."; exit 1 }
}

# 2. Install: only frames whose pixels changed are copied; frames that no longer exist are removed.
python -I "$root\Art\Pipeline\lily_install.py" $out $own $tmp
if ($LASTEXITCODE -ne 0) { Write-Error "Installing the frames failed."; exit 1 }

# 2b. Her clothes as layers (lily_items_build.py): the bare frames she is put together on (assets/sprites/lily_base) and what
#     each item changes (assets/sprites/items/<id>), one sheet each. Run it after her own frames are installed: it measures against them.
python "$root\Art\Pipeline\lily_items_build.py" $(if ($Force) { "--force" })
if ($LASTEXITCODE -ne 0) { Write-Error "Building the clothes layers failed."; exit 1 }

# 2c. The looks of her bow and its string (only pictures that changed are written).
python -I "$root\Art\Pipeline\lily_gear_export.py" "$root\assets\sprites\gear"
if ($LASTEXITCODE -ne 0) { Write-Error "Drawing the bows and strings failed."; exit 1 }

# 2d. The walking machine that visits her (draws only when one of its scripts has changed).
python -I "$root\Art\Pipeline\lily_chest_export.py" "$root\assets\sprites\walker" $(if ($Force) { "--force" })
if ($LASTEXITCODE -ne 0) { Write-Error "Drawing the walking machine failed."; exit 1 }
}

# 3. Import what is new: a picture with no imported texture at least as new as itself. Its old texture is deleted first, so it
#    is converted again. The import runs headless with the call operator (Start-Process split the project path at its space).
function Get-Stale {
    $done = @{}
    Get-ChildItem $imported -Filter "*.ctex" -ErrorAction SilentlyContinue | ForEach-Object {
        $key = $_.Name -replace '-[0-9a-f]+(\.\w+)?\.ctex$', ''
        if (-not $done[$key] -or $done[$key] -lt $_.LastWriteTime) { $done[$key] = $_.LastWriteTime }
    }
    Get-ChildItem "$out\*.png", "$root\assets\sprites\items\*.png", "$root\assets\sprites\items_silly\*.png", "$root\assets\sprites\items_climb\*.png", "$root\assets\sprites\items_dance\*.png", "$root\assets\sprites\gear\*.png", "$root\assets\sprites\walker\*.png", "$root\assets\sprites\lily_base.png", "$root\assets\sprites\items_small.png" |
        Where-Object { -not (Test-Path "$($_.FullName).import") -or -not $done[$_.Name] -or $done[$_.Name] -lt $_.LastWriteTime }
}
$stale = @(Get-Stale)
$new = $stale.Count
$pass = 0
while ($stale.Count -gt 0 -and $pass -lt 3) {
    $pass++
    foreach ($s in $stale) { Get-ChildItem $imported -Filter "$($s.Name)-*" -ErrorAction SilentlyContinue | Remove-Item -Force }
    & $godot --headless --path $root --import 2>&1 | Out-Null
    $stale = @(Get-Stale)
}

# 4. Report honestly.
if ($stale.Count -gt 0) {
    Write-Error "$($stale.Count) of $new pictures were NOT imported (first: $($stale[0].Name)). The game would show old art."
    exit 1
}
"sprites up to date ($new pictures imported, $pass import pass(es))"
