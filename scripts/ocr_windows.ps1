$ImagePath = $env:CV_OCR_IMAGE
$Language = $env:CV_OCR_LANGUAGE
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime

$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and
        $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } |
    Select-Object -First 1

function Wait-WindowsOcrOperation($Operation, [Type]$ResultType) {
    $task = $asTask.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    return $task.GetAwaiter().GetResult()
}

$engineType = [Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType=WindowsRuntime]
$resultType = [Windows.Media.Ocr.OcrResult, Windows.Media.Ocr, ContentType=WindowsRuntime]
$decoderType = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$bitmapType = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$format = [Windows.Graphics.Imaging.BitmapPixelFormat, Windows.Graphics.Imaging, ContentType=WindowsRuntime]::Bgra8
$alpha = [Windows.Graphics.Imaging.BitmapAlphaMode, Windows.Graphics.Imaging, ContentType=WindowsRuntime]::Ignore
$recognizedLanguage = $engineType::AvailableRecognizerLanguages |
    Where-Object { $_.LanguageTag.Split('-')[0] -eq $Language } |
    Select-Object -First 1
if ($null -eq $recognizedLanguage) { exit 2 }

$engine = $engineType::TryCreateFromLanguage($recognizedLanguage)
if ($null -eq $engine) { exit 2 }
$stream = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]::new()
$writer = $null
$bitmap = $null
try {
    $writer = [Windows.Storage.Streams.DataWriter, Windows.Storage.Streams, ContentType=WindowsRuntime]::new($stream.GetOutputStreamAt(0))
    $writer.WriteBytes([IO.File]::ReadAllBytes($ImagePath))
    $null = Wait-WindowsOcrOperation ($writer.StoreAsync()) ([UInt32])
    $writer.DetachStream().Dispose()
    $stream.Seek(0)

    $decoder = Wait-WindowsOcrOperation ($decoderType::CreateAsync($stream)) $decoderType
    $bitmap = Wait-WindowsOcrOperation ($decoder.GetSoftwareBitmapAsync($format, $alpha)) $bitmapType
    $result = Wait-WindowsOcrOperation ($engine.RecognizeAsync($bitmap)) $resultType
    [ordered]@{
        idioma = $recognizedLanguage.LanguageTag
        texto = ($result.Lines | ForEach-Object Text) -join [Environment]::NewLine
    } | ConvertTo-Json -Compress
} finally {
    if ($null -ne $bitmap) { $bitmap.Dispose() }
    if ($null -ne $writer) { $writer.Dispose() }
    $stream.Dispose()
}
