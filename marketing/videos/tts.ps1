# Voix off : un fichier WAV par scène, avec une voix Windows (ex. « Microsoft Julie », française).
# Entrée : JSON [{ "id": "s01", "text": "..." }] ; sortie : <OutDir>\<id>.wav
param(
    [Parameter(Mandatory = $true)][string]$Json,
    [Parameter(Mandatory = $true)][string]$Voice,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [int]$Rate = 0
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$items = Get-Content -Raw -Encoding utf8 $Json | ConvertFrom-Json
New-Item -ItemType Directory -Force $OutDir | Out-Null
foreach ($it in $items) {
    $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
    try {
        $synth.SelectVoice($Voice)
        $synth.Rate = $Rate
        $synth.SetOutputToWaveFile((Join-Path (Resolve-Path $OutDir).Path ($it.id + '.wav')))
        $synth.Speak($it.text)
    }
    finally {
        $synth.Dispose()
    }
}
Write-Output "voix: $($items.Count) fichier(s)"
