[CmdletBinding()]
param(
    [ValidateSet('86','89','120')][string]$Sm,
    [ValidateSet('cu128','cu134')][string]$Cuda,
    [switch]$Force,
    [string]$InstallDir = $PSScriptRoot
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$root = [IO.Path]::GetFullPath($InstallDir)
$repo = 'yolain/tela-slim-ci'
$tagPattern = '^(\d{4}-\d{2}-\d{2}(-\d{6})?|build-([0-9a-f]{7}|\d{8}-\d{6})|v\d+\.\d+\.\d+)$'
$manifest = $null
foreach ($url in @(
    "https://cdn.jsdelivr.net/gh/$repo@catalog/releases.json",
    "https://raw.githubusercontent.com/$repo/catalog/releases.json",
    "https://api.github.com/repos/$repo/releases/latest"
)) {
    try {
        $rows = Invoke-RestMethod -Uri $url -TimeoutSec 12 -Headers @{ 'Cache-Control'='no-cache' }
        if ($rows -is [string]) { $rows = ConvertFrom-Json $rows }
        $release = @($rows)[0]
        if ($release.tag_name -isnot [string] -or $release.tag_name -notmatch $tagPattern -or
            $release.draft -or $release.prerelease) { throw 'Unexpected release tag' }
        # Resolve downloads through the known repository, independent of CDN metadata.
        $base = "https://github.com/$repo/releases/download/$($release.tag_name)"
        $manifest = Invoke-RestMethod -Uri "$base/manifest.json" -TimeoutSec 30
        if ($manifest) { break }
    } catch {
        Write-Warning "Release lookup failed via $url"
    }
}
if (!$manifest) { throw 'No usable release manifest' }
if ($manifest -is [string]) { $manifest = ConvertFrom-Json $manifest }
if ($manifest.sha -notmatch '^[0-9a-f]{40}$') { throw 'Invalid manifest SHA' }
$label = $manifest.label
if (!$label) { $label = $manifest.sha.Substring(0,7) }
if ($release.tag_name -like 'v*') {
    if ($label -notmatch ('^' + [regex]::Escape($release.tag_name) + '-\d{8}-\d{6}$')) { throw 'Invalid version' }
} elseif ($release.tag_name -match '^\d{4}-') {
    $day = $release.tag_name.Substring(0,10).Replace('-','')
    if ($label -notmatch "^$day-\d{6}$") { throw 'Invalid date' }
} elseif ($release.tag_name -ne "build-$label") { throw 'Invalid snapshot' }
if ($manifest.tag -and $manifest.tag -ne $release.tag_name) { throw 'Tag mismatch' }

if (!$Sm) {
    $cards = @(& nvidia-smi --query-gpu=compute_cap --format=csv,noheader)
    if ($cards.Count -gt 1) { Write-Warning 'Using first GPU. Pass -Sm to override.' }
    $Sm = @{'8.6'='86'; '8.9'='89'; '12.0'='120'}["$($cards[0])".Trim()]
    if (!$Sm) { throw "Unknown GPU. Select -Sm manually. Packages: $($manifest.variants.filename -join ', ')" }
}
if (!$Cuda) {
    if ((& nvidia-smi | Out-String) -notmatch 'CUDA Version:\s*(\d+\.\d+)') { throw 'Specify -Cuda manually' }
    $driver = [version]$Matches[1]
    if ($driver -lt [version]'12.8') { throw 'Update NVIDIA driver to support CUDA 12.8 or later' }
    $Cuda = if ($driver -ge [version]'13.0') { 'cu134' } else { 'cu128' }
}
$pkg = @($manifest.variants | Where-Object { $_.sm -eq $Sm -and $_.cuda -eq $Cuda })
$ext = if ($release.tag_name -like 'build-*') { 'zip' } else { 'tar.xz' }
$file = "tela-slim-$label-$Cuda-sm$Sm.$ext"
if ($pkg.Count -ne 1 -or $pkg[0].filename -ne $file) { throw "Missing $file" }
$version = if ($Cuda -eq 'cu134') { '13.4' } else { '12.8' }
$major = $version.Split('.')[0]
$runtime = @("cublasLt64_$major.dll","cudart64_$major.dll")
$required = @('tela.exe','tela.dll') + $runtime
$missing = @($required | Where-Object { !(Test-Path -LiteralPath "$root/bin/$_" -PathType Leaf) })
if (!$Force -and !$missing.Count -and (Test-Path -LiteralPath "$root/BUILD_INFO.txt")) {
    $info = ConvertFrom-StringData (Get-Content -LiteralPath "$root/BUILD_INFO.txt" -Raw)
    if ($info.SHA -eq $manifest.sha -and $info.SM -eq $Sm -and $info.CUDA -eq $Cuda) {
        Write-Host "Already current: $file"
        return
    }
}

$temp = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$stage = "$temp/stage"
$backup = "$root/backup-$(Get-Date -Format yyyyMMdd-HHmmss-fff)"
$changed = @()
New-Item -ItemType Directory -Path $temp | Out-Null
try {
    Write-Host "Downloading $file"
    Invoke-WebRequest "$base/$file" -OutFile "$temp/$file" -UseBasicParsing
    if ((Get-FileHash "$temp/$file" -Algorithm SHA256).Hash -ne $pkg[0].sha256) { throw 'SHA256 mismatch' }
    if ($ext -eq 'zip') {
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [IO.Compression.ZipFile]::ExtractToDirectory("$temp/$file",$stage)
    } else {
        New-Item -ItemType Directory -Path $stage | Out-Null
        & tar.exe -xf "$temp/$file" -C $stage
        if ($LASTEXITCODE -ne 0) { throw 'tar.exe failed to extract tar.xz' }
    }
    $toolkit = "$env:ProgramFiles\NVIDIA GPU Computing Toolkit\CUDA\v$version\bin"
    if ($major -eq '13') { $toolkit += '\x64' }
    foreach ($dll in $runtime) {
        if (Test-Path -LiteralPath "$stage/bin/$dll") { throw "Unexpected bundled $dll" }
        if (Test-Path -LiteralPath "$root/bin/$dll") { continue }
        if (!(Test-Path -LiteralPath "$toolkit\$dll")) {
            throw "Copy $dll from the official $Cuda package or $toolkit\$dll into $root\bin"
        }
        Copy-Item -LiteralPath "$toolkit\$dll" -Destination "$stage/bin/"
    }
    foreach ($item in Get-ChildItem -LiteralPath $stage -Recurse -File) {
        $rel = $item.FullName.Substring(([IO.Path]::GetFullPath($stage)).Length + 1)
        $dest = Join-Path $root $rel
        $saved = Join-Path $backup $rel
        [IO.Directory]::CreateDirectory((Split-Path $dest)) | Out-Null
        if (Test-Path -LiteralPath $dest) {
            [IO.Directory]::CreateDirectory((Split-Path $saved)) | Out-Null
            [IO.File]::Copy($dest,$saved)
        }
        $changed += $rel
        [IO.File]::Copy($item.FullName,$dest,$true)
    }
    $result = & "$root/bin/tela.exe" doctor --json | Out-String
    $rc = $LASTEXITCODE
    $doc = $result | ConvertFrom-Json
    if ($rc -ne 0 -or !$doc.gpu.ok -or $doc.gpu.cc -ne $Sm -or $doc.build.cuda_toolkit -ne $version) {
        throw "doctor failed: $result"
    }
    Write-Host "Updated $file on $($doc.gpu.name)"
    if (Test-Path -LiteralPath $backup) { Write-Host "Backup: $backup" }
} catch {
    foreach ($rel in $changed) {
        $dest = Join-Path $root $rel
        $saved = Join-Path $backup $rel
        try {
            if (Test-Path -LiteralPath $saved) { [IO.File]::Copy($saved,$dest,$true) }
            else { [IO.File]::Delete($dest) }
        } catch { Write-Warning "Restore manually from $backup : $_" }
    }
    throw
} finally {
    Remove-Item -LiteralPath $temp -Recurse -Force
}
