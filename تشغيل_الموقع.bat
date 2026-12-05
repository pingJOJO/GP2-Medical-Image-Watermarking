@echo off
chcp 65001 >nul
echo ========================================================================
echo   GP2 Secure Medical Image Watermarking - Interactive PACS Web App
echo   الجامعة الهاشمية - كلية الهندسة - قسم هندسة الحاسوب
echo   إشراف: د. سامر خصاونة
echo ========================================================================
echo.
echo Starting server on http://127.0.0.1:8000 ...
start "" "http://127.0.0.1:8000"
C:\Python314\python.exe "%~dp0webapp\server.py"
pause
