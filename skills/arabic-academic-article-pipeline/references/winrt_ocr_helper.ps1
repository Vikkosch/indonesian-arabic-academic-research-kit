<#
.SYNOPSIS
  Zero-Install Windows WinRT Native OCR Helper untuk halaman gambar PNG hasil render PDF pindaian.

.DESCRIPTION
  Membaca seluruh berkas PNG pada direktori masukan menggunakan Windows.Media.Ocr.OcrEngine
  bawaan Windows 10/11 (tanpa perlu instalasi Tesseract atau Poppler) lalu menggabungkan
  hasil teks berurutan ke berkas keluaran UTF-8.

.EXAMPLE
  # 1. Render halaman PDF scan ke PNG via Python PyMuPDF (150 DPI), lalu:
  powershell -ExecutionPolicy Bypass -File winrt_ocr_helper.ps1 -ImageDir "scratch/scan_png" -OutFile "scratch/buku_ocr.txt" -Lang "id"
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$ImageDir,

    [Parameter(Mandatory = $true)]
    [string]$OutFile,

    [string]$Lang = "id"
)

$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq "AsTask" -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq "IAsyncOperation`1"
})[0]

function Await-WinRT($WinRtTask, $ResultType) {
    $netTask = $asTaskGeneric.MakeGenericMethod($ResultType).Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}

$ocrLang = New-Object Windows.Globalization.Language($Lang)
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($ocrLang)
if ($null -eq $engine) {
    Write-Warning "Bahasa OCR '$Lang' belum terpasang di Windows; beralih ke bahasa profil pengguna."
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
}
if ($null -eq $engine) {
    throw "Windows WinRT OcrEngine tidak tersedia pada sistem ini."
}

$files = Get-ChildItem -Path $ImageDir -Filter "*.png" | Sort-Object Name
if ($files.Count -eq 0) {
    throw "Tidak ada berkas .png ditemukan di $ImageDir"
}

$sb = New-Object System.Text.StringBuilder
$idx = 0
foreach ($f in $files) {
    $idx++
    $storageFile = Await-WinRT ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
    $stream = Await-WinRT ($storageFile.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await-WinRT ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await-WinRT ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $ocrRes = Await-WinRT ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    [void]$sb.AppendLine("=== PAGE $idx ($($f.Name)) ===")
    [void]$sb.AppendLine($ocrRes.Text)
    [void]$sb.AppendLine("")
    $stream.Dispose()
}

$outParent = Split-Path -Parent $OutFile
if ($outParent -and -not (Test-Path $outParent)) {
    New-Item -ItemType Directory -Force -Path $outParent | Out-Null
}
[System.IO.File]::WriteAllText($OutFile, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
Write-Output "WinRT OCR selesai: $($files.Count) halaman -> $OutFile"
