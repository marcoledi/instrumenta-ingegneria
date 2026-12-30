# Copia nel sito i motori di calcolo dei programmi, senza modificarli,
# e controlla con SHA-256 che le copie siano identiche agli originali.
# Uso (dalla cartella Sito):  .\aggiorna_motori.ps1
$ErrorActionPreference = 'Stop'
$radice = Split-Path -Parent $PSScriptRoot
$motori = @(
  @{ Programma = 'VerificaTorsioneCA'; Destinazione = 'py\torsione'; File = @('calc_engine.py', 'campi.py') }
)
foreach ($m in $motori) {
  $dest = Join-Path $PSScriptRoot $m.Destinazione
  New-Item -ItemType Directory -Force $dest | Out-Null
  foreach ($f in $m.File) {
    $origine = Join-Path (Join-Path $radice $m.Programma) $f
    $copia = Join-Path $dest $f
    Copy-Item -LiteralPath $origine -Destination $copia -Force
    $h1 = (Get-FileHash -Algorithm SHA256 -LiteralPath $origine).Hash
    $h2 = (Get-FileHash -Algorithm SHA256 -LiteralPath $copia).Hash
    if ($h1 -ne $h2) { throw "Copia diversa dall'originale: $f" }
    Write-Output ("{0}\{1} -> {2}  SHA256 {3}" -f $m.Programma, $f, $m.Destinazione, $h1.Substring(0, 16))
  }
}

# Programmi con l'interfaccia originale: pacchetti, pagine e catalogo della home.
# Lo script controlla che ogni file nei pacchetti sia identico all'originale.
py -3 -B -X utf8 (Join-Path $PSScriptRoot 'strumenti\prepara.py')
if ($LASTEXITCODE -ne 0) { throw 'Preparazione dei programmi non riuscita' }
