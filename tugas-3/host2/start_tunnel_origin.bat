@echo off
TITLE Origin Web Server Online Tunnel (Port 8080 - Pinggy)
color 0A
cd /d "%~dp0"

echo ============================================================
echo   MEMBUKA TUNNEL ONLINE ORIGIN WEB SERVER (PORT 8080)
echo ============================================================
echo.
echo [*] Membuka Tunnel HTTPS publik untuk Origin Web Server...
echo     Biarkan jendela ini tetap TERBUKA selama sesi demo!
echo.

ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=15 -p 443 -R0:127.0.0.1:8080 free.pinggy.io
pause
