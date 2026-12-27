# Run with PowerShell 7. Default mode checks the local sources without rendering or downloading.
param([switch]$Rebuild,[switch]$Resample)
$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$base=$PSScriptRoot
$root=Join-Path $base '..'
$project=Join-Path $root '动作_v02\三维工程'
$ed=Join-Path $base 'edit'
$wb = $env:VIDEO_WORKBENCH
# FFmpeg and FFprobe must be on PATH.

$blender='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
function Invoke-SnowPython {
    & python @args
    if ($LASTEXITCODE -ne 0) {throw "Python returned $LASTEXITCODE"}
}
function Confirm-SnowFile([string]$File,[string]$Digest) {
    if (!(Test-Path -LiteralPath $File -PathType Leaf)) {throw "缺少文件 $File"}
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $File).Hash -ne $Digest) {throw "文件已变化 $File"}
}
Push-Location -LiteralPath $base
try {
    $scans=Get-Content -Raw -Encoding UTF8 -LiteralPath "$base\source\source-report.json"|ConvertFrom-Json
    foreach($ix in @(1,2)){
        $entry=$scans.inputs[$ix]
        Confirm-SnowFile $entry.path $entry.sha256
    }
    $sounds=Get-Content -Raw -Encoding UTF8 -LiteralPath "$base\source\original-stems.json"|ConvertFrom-Json
    foreach($track in $sounds){Confirm-SnowFile (Join-Path $root $track.path) $track.sha256}
    $shots=@(
        @('A','六月雪.blend','0add9b0450452be0226d4a55c2eccfefd30c9ac26cfd0b0eeabc1400bd7ed867'),
        @('C','离塔.blend','b94c70d65b1509213dcfc785dc2d6257284d95d5bdd017aa26aaeb1dfb7239e9')
    )
    foreach($row in $shots){
        $scene=Join-Path $project $row[1]
        Confirm-SnowFile $scene $row[2]
        if ($Rebuild -or $Resample){
            if ($Resample -or !(Test-Path -LiteralPath "$base\work\volume_$($row[0]).npz")){
                & $blender --background --factory-startup --offline-mode --disable-autoexec $scene --python-exit-code 17 --python "$ed\sample.py" -- $row[0]
                if ($LASTEXITCODE -ne 0) {throw "Blender 未成功采样 $scene"}
            }
        }
    }
    Write-Output '镜头、场景与声音可以直接从本机读取。'
    if (!($Rebuild -or $Resample)) {
        $checks=Get-Content -Encoding UTF8 -LiteralPath "$base\review\SHA256SUMS.txt"
        foreach($line in $checks){
            $hash,$name=$line -split '  ',2
            Confirm-SnowFile (Join-Path "$base\成片" $name) $hash
        }
        Write-Output '成片及封面校验通过。本次没有渲染。'
        return
    }
    Invoke-SnowPython "$ed\mix.py"
    Invoke-SnowPython "$ed\titles.py" 5
    Invoke-SnowPython "$ed\graphs.py"
    Invoke-SnowPython "$ed\film.py" 1080
    foreach ($edition in @('reels','clean')) {
        Invoke-SnowPython $wb render-ffmpeg "$base\render-$edition.json"
    }
    Invoke-SnowPython "$ed\check.py" reels clean
    Invoke-SnowPython "$ed\deliver.py"
}
finally {Pop-Location}

