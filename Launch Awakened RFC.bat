@echo off
setlocal
set "STEAM_DIR=%ProgramFiles(x86)%\Steam"
if not exist "%STEAM_DIR%\steam.exe" (
    echo Steam was not found in "%STEAM_DIR%".
    pause
    exit /b 1
)
set "CIV4_DIR=%STEAM_DIR%\steamapps\common\Sid Meier's Civilization IV Beyond the Sword\Beyond the Sword"
if not exist "%CIV4_DIR%\Civ4BeyondSword.exe" (
    echo Civilization IV Beyond the Sword was not found in "%CIV4_DIR%".
    pause
    exit /b 1
)
if not exist "%CIV4_DIR%\Mods\Awakened RFC\Assets\CvGameCoreDLL.dll" (
    echo Awakened RFC was not found in "%CIV4_DIR%\Mods\Awakened RFC".
    pause
    exit /b 1
)
rem Wait for this Steam session to finish starting. A Steam relaunch of Civ4
rem puts quotes around the whole mod argument, which Civ4 misreads.
powershell.exe -NoProfile -Command ^
    "$session = (Get-Process -Id $PID).SessionId;" ^
    "$log = Join-Path $env:STEAM_DIR 'logs\console_log.txt';" ^
    "$steam = Get-Process -Name steam -ErrorAction SilentlyContinue | Where-Object SessionId -eq $session;" ^
    "if (!$steam) { Start-Process -FilePath (Join-Path $env:STEAM_DIR 'steam.exe') -ArgumentList '-silent' -ErrorAction Stop; }" ^
    "$wait = [Diagnostics.Stopwatch]::StartNew();" ^
    "while ($wait.Elapsed.TotalSeconds -lt 120) {" ^
    "    $steam = Get-Process -Name steam -ErrorAction SilentlyContinue | Where-Object SessionId -eq $session | Sort-Object StartTime -Descending | Select-Object -First 1;" ^
    "    if ($steam) {" ^
    "        $started = Select-String -LiteralPath $log -Pattern '^\[(.{19})\] System startup time:' -ErrorAction SilentlyContinue | Select-Object -Last 1;" ^
    "        if ($started -and [datetime]::ParseExact($started.Matches[0].Groups[1].Value, 'yyyy-MM-dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture) -ge $steam.StartTime.AddSeconds(-1)) { exit 0; }" ^
    "    }" ^
    "    Start-Sleep -Seconds 1;" ^
    "}" ^
    "exit 1"
if errorlevel 1 (
    echo Steam startup could not be confirmed. Check Steam, then run this launcher again.
    pause
    exit /b 1
)
rem Keep the quotes around the mod path, as required by Civ4's argument parser.
start "" /D "%CIV4_DIR%" "%CIV4_DIR%\Civ4BeyondSword.exe" mod="Mods\Awakened RFC"
