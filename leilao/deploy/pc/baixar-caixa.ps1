# Baixa as listas da Caixa neste PC (download normal, sem disfarce) e importa no app da VPS.
# Se a Caixa recusar o download automático, só registra no log e para: não tenta contornar.
#
# Uso:   $env:LEILOES_VPS = "root@IP-DA-VPS"; powershell -ExecutionPolicy Bypass -File baixar-caixa.ps1
# Estados: todos por padrão (ou passe -Ufs SC,RJ,SP).
param(
    [string[]]$Ufs = @("AC","AL","AM","AP","BA","CE","DF","ES","GO","MA","MG","MS","MT","PA","PB","PE","PI","PR","RJ","RN","RO","RR","RS","SC","SE","SP","TO"),
    [string]$Vps = $env:LEILOES_VPS,
    [string]$Chave = "$HOME\.ssh\aura_vps_ed25519"
)
$ErrorActionPreference = "Stop"
$pasta = Join-Path $env:LOCALAPPDATA "leiloes-caixa"
New-Item -ItemType Directory -Force -Path $pasta | Out-Null
$log = Join-Path $pasta "caixa.log"
function Log($m) { $l = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m"; Write-Output $l; Add-Content -Path $log -Value $l -Encoding UTF8 }

# "-File ... -Ufs SC,RJ" chega como um texto só: separa por vírgula/espaço
$Ufs = @($Ufs | ForEach-Object { $_ -split '[,; ]+' } | Where-Object { $_ } | ForEach-Object { $_.Trim().ToUpper() })
if (-not $Vps) { Log "ERRO: defina a variável LEILOES_VPS (ex.: root@IP)"; exit 2 }

$baixados = @()
foreach ($uf in $Ufs) {
    if ($baixados.Count -or $uf -ne $Ufs[0]) { Start-Sleep -Seconds 5 }  # sem pressa: um download por vez
    $arq = Join-Path $pasta "Lista_imoveis_$uf.csv"
    $url = "https://venda-imoveis.caixa.gov.br/listaweb/Lista_imoveis_$uf.csv"
    try {
        Invoke-WebRequest -Uri $url -OutFile $arq -UseBasicParsing -TimeoutSec 120
    } catch {
        Log "$uf : a Caixa recusou o download ($($_.Exception.Message)). Nada importado."
        continue
    }
    $inicio = [System.IO.File]::ReadAllText($arq).TrimStart()
    if ($inicio.StartsWith("<") -or (Get-Item $arq).Length -lt 1000) {
        Log "$uf : a Caixa devolveu uma página em vez da planilha (antirrobô). Nada importado."
        continue
    }
    $baixados += $arq
    Log "$uf : baixado ($((Get-Item $arq).Length) bytes)"
}
if (-not $baixados) { Log "Nenhuma planilha baixada."; exit 1 }

$destino = "/tmp/caixa-import"
ssh -i $Chave -o BatchMode=yes $Vps "mkdir -p $destino"
scp -i $Chave -o BatchMode=yes @baixados "${Vps}:$destino/"
if ($LASTEXITCODE -ne 0) { Log "ERRO ao enviar para a VPS"; exit 1 }
$nomes = ($baixados | ForEach-Object { "$destino/" + (Split-Path $_ -Leaf) }) -join " "
$saida = ssh -i $Chave -o BatchMode=yes $Vps "cd /opt/leiloes/app && DADOS_DIR=/opt/leiloes/dados /opt/leiloes/venv/bin/python -m leilao importar $nomes; r=`$?; rm -f $nomes; exit `$r" 2>&1
Log "VPS: $($saida -join ' | ')"
exit $LASTEXITCODE
