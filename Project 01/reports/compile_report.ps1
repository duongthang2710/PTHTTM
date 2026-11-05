$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    for ($pass = 1; $pass -le 3; $pass++) {
        & xelatex -interaction=nonstopmode -halt-on-error Project01_CT_03_ThangDT.752.tex
        if ($LASTEXITCODE -ne 0) { throw "XeLaTeX failed on pass $pass. See the log in reports." }
    }
} finally { Pop-Location }
