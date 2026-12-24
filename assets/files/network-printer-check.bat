@echo off
rem ==========================================================
rem  network-printer-check.bat  (TechNote, tested 2026-12-24, Windows 11 24H2)
rem  Reads only: changes no settings, deletes nothing, prints nothing.
rem  Writes one text file to the Desktop (or to the folder given as %%1).
rem  Everything after the PS-START marker line is PowerShell. Save as UTF-8.
rem ==========================================================
title Network and printer check
if not "%~1"=="" set "TN_OUT=%~1"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "$s=Get-Content -LiteralPath '%~f0' -Encoding UTF8 -Raw; $i=$s.IndexOf('#'+'PS-START'); Invoke-Expression $s.Substring($i)"
pause
exit /b

#PS-START
$ErrorActionPreference = 'SilentlyContinue'
$outDir = $env:TN_OUT; $where = '지정한 폴더'
if (-not $outDir) { $outDir = [Environment]::GetFolderPath('Desktop'); $where = '바탕 화면' }
$fileName = '점검기록_' + (Get-Date -Format 'yyyyMMdd_HHmm') + '.txt'
$log = New-Object System.Collections.Generic.List[string]
function Say($t) { Write-Host $t; $log.Add($t) }
function Rec($title, $lines) { $log.Add(''); $log.Add('===== ' + $title + ' ====='); foreach ($l in $lines) { $log.Add([string]$l) } }

$log.Add('네트워크·프린터 점검 기록 ' + (Get-Date -Format 'yyyy-MM-dd HH:mm'))
$log.Add('읽기만 해서 만든 기록입니다. 설정은 바꾸지 않았습니다.')
Write-Host ''
Write-Host ' 네트워크·프린터 점검 (읽기만 합니다. 보통 20초, 끊긴 곳이 있으면 1분쯤)'
Write-Host (' ' + ('-' * 56))

# [1] 내 PC 주소
$cfg = Get-NetIPConfiguration | Where-Object IPv4DefaultGateway | Select-Object -First 1
$myIp = '없음'; $gwIp = ''
if ($cfg) { $myIp = $cfg.IPv4Address[0].IPAddress; $gwIp = $cfg.IPv4DefaultGateway.NextHop }
Say (' [1] 내 PC 주소 ' + $myIp + '  (169.254로 시작하면 주소를 못 받은 것)')
Rec 'ipconfig /all' (ipconfig /all)

# [2]~[4] ping: 손실 %나 종료 코드가 아니라 TTL= 이 있는 줄로 판정합니다
function PingCheck($label, $target) {
  if (-not $target) { Say (' ' + $label + ' : 확인할 주소 없음'); return }
  $r = @(ping -n 4 $target)
  $state = '응답 없음'
  if (@($r -match 'TTL=').Count -gt 0) { $state = '응답 있음' }
  Say (' ' + $label + ' ' + $target + ' : ' + $state)
  Rec ($label + ' ' + $target) $r
}
PingCheck '[2] 공유기' $gwIp
PingCheck '[3] 인터넷(숫자 주소)' '8.8.8.8'
PingCheck '[4] 이름 해석' 'google.com'

# [5] ping을 막는 곳도 있으니 웹 연결(443)을 따로 봅니다
function PortCheck($hostName, $port, $ms) {
  $c = New-Object Net.Sockets.TcpClient
  try { if ($c.ConnectAsync($hostName, $port).Wait($ms)) { return '열림' } else { return '응답 없음' } } catch { return '닫힘' } finally { $c.Close() }
}
$web = PortCheck 'www.google.com' 443 3000
Say (' [5] 웹 연결 www.google.com:443 : ' + $web)

# [6] 프린터: 네트워크 프린터는 IP·ping·인쇄 포트 9100, 모든 프린터는 대기 문서·기본 매수
Say ' [6] 프린터'
$portIp = @{}
Get-PrinterPort | ForEach-Object { if ($_.PrinterHostAddress) { $portIp[$_.Name] = $_.PrinterHostAddress } }
$perUser = Get-ItemProperty 'HKCU:\Printers\DevModePerUser'
$printers = @(Get-Printer)
foreach ($p in $printers) {
  $pIp = $portIp[$p.PortName]
  $copies = 1
  $dm = $perUser.($p.Name)
  if ($dm -is [byte[]] -and $dm.Length -gt 88) { $copies = [BitConverter]::ToInt16($dm, 86) }
  $jobs = @(Get-PrintJob -PrinterName $p.Name).Count
  $warn = ''
  if ($copies -gt 1) { $warn = '  ※ 한 번에 ' + $copies + '장' }
  if ($pIp) {
    $pg = '없음'
    if (@(ping -n 2 $pIp) -match 'TTL=') { $pg = '응답' }
    $raw = PortCheck $pIp 9100 2000
    Say ('      ' + $p.Name + ' : ' + $pIp + '  ping ' + $pg + ' / 9100 ' + $raw + ' / 대기 ' + $jobs + '건 / 기본 매수 ' + $copies + $warn)
  } elseif ($jobs -gt 0 -or $copies -gt 1) {
    Say ('      ' + $p.Name + ' : 대기 ' + $jobs + '건 / 기본 매수 ' + $copies + $warn)
  }
}
Rec '프린터 목록' ($printers | Select-Object Name, PortName, DriverName, PrinterStatus | Format-Table -AutoSize | Out-String -Width 200)

# [7] 기본 프린터와 'Windows가 기본 프린터 관리' 설정
$def = (Get-CimInstance Win32_Printer | Where-Object Default).Name
$mode = (Get-ItemProperty 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Windows').LegacyDefaultPrinterMode
$manage = '켜짐(마지막에 쓴 프린터가 기본이 됨)'
if ($mode -eq 1) { $manage = '꺼짐' }
Say (' [7] 기본 프린터 ' + $def + ' / Windows가 기본 프린터 관리: ' + $manage)

# [8] 프린터가 연결되지 않은 TCP/IP 포트(옛 프린터 주소가 남은 것)
$used = $printers.PortName
$left = @(Get-PrinterPort | Where-Object { $_.PrinterHostAddress -and ($used -notcontains $_.Name) })
if ($left.Count) { Say (' [8] 프린터 없이 남은 TCP/IP 포트 ' + $left.Count + '개: ' + (($left | ForEach-Object { $_.Name + ' (' + $_.PrinterHostAddress + ')' }) -join ', ')) }
else { Say ' [8] 프린터 없이 남은 TCP/IP 포트: 없음' }

# [9] 인쇄 스풀러
Say (' [9] 인쇄 스풀러 서비스: ' + (Get-Service Spooler).Status + '  (Running이 정상)')

$log | Out-File -LiteralPath (Join-Path $outDir $fileName) -Encoding UTF8
Write-Host (' ' + ('-' * 56))
Write-Host (' 기록 파일: ' + $fileName + '  (저장 위치: ' + $where + ')')
Write-Host ''
