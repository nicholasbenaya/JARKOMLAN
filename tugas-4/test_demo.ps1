param(
    [string]$TargetHost = "localhost"
)

$ErrorActionPreference = "Stop"

function Assert-Match {
    param([string]$Label, [string]$Text, [string]$Pattern)
    if ($Text -notmatch $Pattern) {
        Write-Error "[FAIL] $Label (pattern '$Pattern' tidak ditemukan)"
    }
    Write-Host "[PASS] $Label" -ForegroundColor Green
}

Write-Host "Menguji Apache HTTP (80) & HTTPS (443) pada $TargetHost ..."

$httpGet = curl.exe -sS -i "http://${TargetHost}/"
Assert-Match "HTTP GET / (200 OK)" $httpGet "HTTP/1\.\d 200"

$httpsGet = curl.exe -skS -i "https://${TargetHost}/"
Assert-Match "HTTPS GET / (200 OK)" $httpsGet "HTTP/1\.\d 200"

$httpPost = curl.exe -sS -X POST -d "username=uji_http&password=rahasia80" "http://${TargetHost}/cgi-bin/login.sh"
Assert-Match "HTTP POST /cgi-bin/login.sh (Port 80)" $httpPost "Port: 80"
Assert-Match "HTTP POST payload diterima" $httpPost "username=uji_http&amp;password=rahasia80"

$httpsPost = curl.exe -skS -X POST -d "username=uji_https&password=rahasia443" "https://${TargetHost}/cgi-bin/login.sh"
Assert-Match "HTTPS POST /cgi-bin/login.sh (Port 443)" $httpsPost "Port: 443"
Assert-Match "HTTPS POST payload diterima" $httpsPost "username=uji_https&amp;password=rahasia443"

if ($TargetHost -eq "localhost" -or $TargetHost -eq "127.0.0.1") {
    $certInfo = docker exec jarkom-apache-https openssl x509 -in /usr/local/apache2/conf/server.crt -noout -subject -dates
    Assert-Match "Sertifikat OpenSSL aktif di container" ($certInfo -join "`n") "JARKOMLAN"
    Write-Host "`nDetail Sertifikat:`n$($certInfo -join "`n")" -ForegroundColor Cyan
}

Write-Host "`nSemua pengujian lulus. Siap untuk capture Wireshark & Nmap." -ForegroundColor Green
