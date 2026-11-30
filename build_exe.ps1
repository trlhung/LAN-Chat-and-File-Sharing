<#
.SYNOPSIS
    Đóng gói ứng dụng LAN Chat & File Sharing thành file thực thi Windows (.exe) chế độ --onedir
    và tùy chọn tạo Shortcut ra ngoài Desktop để khởi chạy nhiều instance nhanh chóng.

.EXAMPLE
    .\build_exe.ps1
    .\build_exe.ps1 -CreateShortcut
#>

param(
    [switch]$CreateShortcut
)

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    throw "Không tìm thấy môi trường ảo tại $VenvPython. Hãy khởi tạo .venv trước."
}

Write-Host "[1/4] Kiểm tra PyInstaller trong .venv..." -ForegroundColor Cyan
& $VenvPython -c "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('PyInstaller') else 1)"
if ($LASTEXITCODE -ne 0) {
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        Write-Host "  -> Cài đặt PyInstaller qua uv..." -ForegroundColor Yellow
        & uv pip install --python $VenvPython pyinstaller
    } else {
        Write-Host "  -> Cài đặt PyInstaller qua pip..." -ForegroundColor Yellow
        & $VenvPython -m pip install pyinstaller
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Không thể cài đặt PyInstaller vào .venv."
    }
}

Write-Host "[2/4] Sinh icon ứng dụng (assets/app_icon.ico)..." -ForegroundColor Cyan
& $VenvPython "scripts\generate_icon.py"
if ($LASTEXITCODE -ne 0) {
    throw "Sinh icon thất bại."
}

Write-Host "[3/4] Đóng gói LANChat.exe (PyInstaller --onedir --windowed)..." -ForegroundColor Cyan
& $VenvPython -m PyInstaller --noconfirm --clean "LANChat.spec"
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller đóng gói thất bại."
}

$ExePath = Join-Path $ProjectRoot "dist\LANChat\LANChat.exe"
if (-not (Test-Path $ExePath)) {
    throw "Đóng gói thất bại: Không tìm thấy $ExePath"
}

# Tạo sẵn thư mục downloads cạnh file .exe
$DistDownloads = Join-Path $ProjectRoot "dist\LANChat\downloads"
New-Item -ItemType Directory -Force -Path $DistDownloads | Out-Null

Write-Host "  -> Thành công! File thực thi: $ExePath" -ForegroundColor Green

if ($CreateShortcut) {
    Write-Host "[4/4] Tạo Shortcut trên Desktop..." -ForegroundColor Cyan
    $DesktopDir = [Environment]::GetFolderPath("Desktop")
    $ShortcutPath = Join-Path $DesktopDir "LAN Chat.lnk"
    $IconPath = Join-Path $ProjectRoot "assets\app_icon.ico"

    $WshShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut($ShortcutPath)
    $Shortcut.TargetPath = $ExePath
    $Shortcut.WorkingDirectory = Split-Path -Parent $ExePath
    $Shortcut.Description = "P2P LAN Chat & File Sharing (nhấp đúp nhiều lần để mở nhiều cửa sổ)"
    if (Test-Path $IconPath) {
        $Shortcut.IconLocation = "$IconPath,0"
    }
    $Shortcut.Save()
    Write-Host "  -> Đã tạo Shortcut: $ShortcutPath" -ForegroundColor Green
} else {
    Write-Host "[4/4] Bỏ qua tạo Shortcut (thêm cờ -CreateShortcut nếu muốn đặt icon ngoài Desktop)." -ForegroundColor DarkGray
}
