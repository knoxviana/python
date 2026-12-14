# Agenda o baixar-caixa.ps1 todo dia às 07:10 neste PC (rode uma vez, no PowerShell do usuário que tem a chave SSH).
param([string]$Hora = "07:10", [string]$Vps = $env:LEILOES_VPS)
if (-not $Vps) { Write-Error "defina LEILOES_VPS (ex.: root@IP)"; exit 2 }
[Environment]::SetEnvironmentVariable("LEILOES_VPS", $Vps, "User")
$script = Join-Path $PSScriptRoot "baixar-caixa.ps1"
$acao = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$script`""
$quando = New-ScheduledTaskTrigger -Daily -At $Hora
$cfg = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
Register-ScheduledTask -TaskName "Leiloes - lista da Caixa" -Action $acao -Trigger $quando -Settings $cfg -Force | Out-Null
Write-Output "Agendado: todo dia às $Hora. Log em $env:LOCALAPPDATA\leiloes-caixa\caixa.log"
