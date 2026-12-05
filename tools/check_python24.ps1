# Compile runtime Python with Civ IV's interpreter, without importing game code.
param(
    [string]$Path,
    [string]$PythonDll
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $Path) {
    $Path = Join-Path $root 'Awakened RFC\Assets\Python'
}
$Path = (Resolve-Path -LiteralPath $Path).Path
if (-not $PythonDll) {
    $settings = Join-Path $root 'Awakened RFC\CvGameCoreDLL\Makefile.settings'
    if (-not (Test-Path -LiteralPath $settings)) {
        throw 'Pass -PythonDll with the path to Civ IV Beyond the Sword\python24.dll.'
    }
    $setting = Select-String -LiteralPath $settings -Pattern '^\s*CIV4_MOD_INSTALL_PATH\s*=\s*(.+?)\s*$' |
        Select-Object -First 1
    if (-not $setting) {
        throw 'Set CIV4_MOD_INSTALL_PATH in Makefile.settings or pass -PythonDll.'
    }
    $mod = $setting.Matches[0].Groups[1].Value.Trim('"')
    $PythonDll = Join-Path (Split-Path -Parent (Split-Path -Parent $mod)) 'python24.dll'
}
$PythonDll = (Resolve-Path -LiteralPath $PythonDll).Path

if ([Environment]::Is64BitProcess) {
    $legacyHost = Join-Path $env:WINDIR 'SysWOW64\WindowsPowerShell\v1.0\powershell.exe'
    & $legacyHost -NoProfile -File $PSCommandPath -Path $Path -PythonDll $PythonDll
    exit $LASTEXITCODE
}

$files = @(Get-ChildItem -LiteralPath $Path -Recurse -File -Filter '*.py' | Sort-Object FullName)
if ($files.Count -eq 0) {
    throw "No Python sources found at $Path"
}

$signature = @"
using System;
using System.Runtime.InteropServices;
public static class ArfcPython24 {
    [DllImport(@"$PythonDll", CallingConvention = CallingConvention.Cdecl)]
    public static extern void Py_Initialize();
    [DllImport(@"$PythonDll", CallingConvention = CallingConvention.Cdecl)]
    public static extern int PyRun_SimpleString(string source);
}
"@
Add-Type -TypeDefinition $signature
$gameRoot = Split-Path -Parent (Split-Path -Parent $PythonDll)
$stdlib = Join-Path $gameRoot 'Warlords\Assets\Python\System'
if (-not (Test-Path -LiteralPath $stdlib -PathType Container)) {
    throw "Cannot find Civ IV's Python standard library at $stdlib"
}
$previousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = $stdlib
    [ArfcPython24]::Py_Initialize()
} finally {
    $env:PYTHONPATH = $previousPythonPath
}

# Encode paths so the Python source passed through the C API stays ASCII.
$paths = ($files | ForEach-Object {
    $escaped = ($_.FullName.ToCharArray() | ForEach-Object { '\u{0:x4}' -f [int]$_ }) -join ''
    "u'$escaped'"
}) -join ",`n"
$code = @"
import sys
assert sys.version_info[:2] == (2, 4), sys.version
paths = [
$paths
]
errors = 0
for path in paths:
    try:
        source = open(path, 'rU').read()
        if not source.endswith('\n'):
            source += '\n'
        compile(source, path.encode('ascii', 'backslashreplace'), 'exec')
    except (SyntaxError, IOError), error:
        print >> sys.stderr, error
        errors += 1
print 'Python %s checked %d files. Errors: %d.' % (sys.version.split()[0], len(paths), errors)
if errors:
    raise SystemExit(1)
"@
exit ([ArfcPython24]::PyRun_SimpleString($code))
