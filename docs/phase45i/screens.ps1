# Local Windows OCR. Save counts and relative paths only.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$engine=[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]::TryCreateFromUserProfileLanguages()
$taskMethod=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1} | Select-Object -First 1
function Read-OcrOperation($op,$type) {
    $task=$taskMethod.MakeGenericMethod($type).Invoke($null,@($op))
    $task.GetAwaiter().GetResult()
}
$hits=@()
$fail=@()
$n=0
foreach ($file in (git ls-files --cached --others --exclude-standard -- '*.png')) {
    $stream=$bitmap=$null
    try {
        $path=(Resolve-Path -LiteralPath $file).Path
        $source=Read-OcrOperation ([Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
        $stream=Read-OcrOperation ($source.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType,Windows.Storage.Streams,ContentType=WindowsRuntime])
        $decoder=Read-OcrOperation ([Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap=Read-OcrOperation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
        $result=Read-OcrOperation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
        $n++
        if ($result.Text -match 'gsk[_ ]\w{12}|eyJ[\w-]{18}|postgres(?:ql)?://|BEGIN PRIVATE KEY|Bearer [\w.-]{16}|[\w.+-]+@(?!example\.|test\.)[\w.-]+\.\w+') {$hits+=$file}
    } catch {
        $fail+=$file
        if ($fail.Count -eq 3 -and !$n) {throw $_.Exception.GetType().Name}
    } finally {
        if ($stream) {$stream.Dispose()}
        if ($bitmap) {$bitmap.Dispose()}
    }
}
[ordered]@{scanned=$n;review=$hits;failed=$fail} | ConvertTo-Json | Set-Content "$PSScriptRoot/screens.json" -Encoding utf8
Write-Output "$n scanned, $($hits.Count) flagged, $($fail.Count) unreadable"
