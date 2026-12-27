# PowerShell 7 • Read-only by default. All writes stay in this edition.
param([switch]$Rebuild,[switch]$RecastTree)
$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$here=$PSScriptRoot
$base=Split-Path -Parent $here
$wb = $env:VIDEO_WORKBENCH
# FFmpeg and FFprobe must be on PATH.

function Invoke-ChristmasPython {
    & python @args
    if ($LASTEXITCODE -ne 0) {throw "Python returned $LASTEXITCODE"}
}
function Confirm-ChristmasFiles([string]$Folder,[string]$List) {
    foreach ($row in (Get-Content -LiteralPath $List -Encoding UTF8)){
        if (!$row){continue}
        $ref,$name=$row -split '  ',2
        $p=Join-Path $Folder $name
        if ((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $ref){throw "校验失败 $p"}
    }
}
Push-Location -LiteralPath $here
try {
    Confirm-ChristmasFiles "$base\成片" "$base\review\oneline\delivery-sha256.txt"
    if (!$Rebuild -and !$RecastTree){
        Confirm-ChristmasFiles "$here\成片" "$here\review\reels\delivery-sha256.txt"
        Write-Output '原版与圣诞夜景版的视频、封面均通过校验。没有启动渲染。'
        return
    }
    if ($RecastTree){
        $blender='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
        & $blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 17 --python "$here\spruce.py" -- all
        if ($LASTEXITCODE -ne 0){throw '无法生成屋顶树图层。'}
    }
    if (!$Rebuild){return}
    Invoke-ChristmasPython "$here\plans.py"
    Invoke-ChristmasPython "$here\fixtures.py"
    Invoke-ChristmasPython "$here\compose.py"
    foreach ($tag in @('draft','reels')){
        Invoke-ChristmasPython $wb render-ffmpeg "$here\render-$tag.json"
        Invoke-ChristmasPython "$here\check.py" $tag
    }
    Invoke-ChristmasPython "$here\verify.py"
    Invoke-ChristmasPython "$here\comparison.py"
    Confirm-ChristmasFiles "$here\成片" "$here\review\reels\delivery-sha256.txt"
}
finally {Pop-Location}

