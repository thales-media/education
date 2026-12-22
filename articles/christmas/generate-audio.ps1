$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime

$synthType = [Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$streamType = [Windows.Media.SpeechSynthesis.SpeechSynthesisStream,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 } |
    Select-Object -First 1
$asStreamTask = $asTask.MakeGenericMethod($streamType)
$synth = New-Object $synthType.FullName
$clips = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'audio-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$audioDirectory = New-Item -ItemType Directory -Force (Join-Path $PSScriptRoot 'audio')

try {
    $synth.Voice = $synthType::AllVoices |
        Where-Object { $_.Language -eq 'en-US' -and $_.DisplayName -eq 'Microsoft Zira' } |
        Select-Object -First 1
    $synth.Options.SpeakingRate = 0.88
    foreach ($clip in $clips) {
        $phrases = $clip.lines | ForEach-Object { [System.Security.SecurityElement]::Escape($_) }
        $speech = $phrases -join '<break time="1100ms"/>'
        $ssml = '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">' + $speech + '</speak>'
        $task = $asStreamTask.Invoke($null, @($synth.SynthesizeSsmlToStreamAsync($ssml)))
        $voiceStream = $task.GetAwaiter().GetResult()
        try {
            $inputStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($voiceStream)
            try {
                $outputStream = [System.IO.File]::Create((Join-Path $audioDirectory.FullName $clip.file))
                try {
                    $inputStream.CopyTo($outputStream)
                } finally {
                    $outputStream.Dispose()
                }
            } finally {
                $inputStream.Dispose()
            }
        } finally {
            $voiceStream.Dispose()
        }
    }
} finally {
    $synth.Dispose()
}
Write-Output ('Generated {0} American English speech clips.' -f $clips.Count)
