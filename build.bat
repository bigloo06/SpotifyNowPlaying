@echo off
rem Builds dist\SpotifyNowPlaying.exe (run this from the spotify_widget folder)

python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :fail

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name SpotifyNowPlaying ^
    --collect-all winrt ^
    main.py
if errorlevel 1 goto :fail

echo.
echo Done! Your app is at: dist\SpotifyNowPlaying.exe
pause
exit /b 0

:fail
echo.
echo Build failed - see the error above.
pause
exit /b 1