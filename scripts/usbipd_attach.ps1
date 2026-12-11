# -----------------------------------------------------------------------------
# usbipd_attach.ps1
# Shares a USB device (the USB-to-UART adapter wired to the STM32) from Windows
# into WSL so the micro-ROS agent can open it as /dev/ttyUSB0 (or /dev/ttyACM0).
#
# Run in PowerShell **as Administrator**:
#     powershell -ExecutionPolicy Bypass -File scripts\usbipd_attach.ps1
#     powershell -ExecutionPolicy Bypass -File scripts\usbipd_attach.ps1 -BusId 2-1
#
# First time only:  winget install usbipd   (then close and reopen PowerShell)
# Must be repeated: every time the adapter is unplugged or the PC restarts.
# -----------------------------------------------------------------------------
param(
    [string]$BusId = ""
)

if (-not (Get-Command usbipd -ErrorAction SilentlyContinue)) {
    Write-Host "usbipd is not installed. Install it with:  winget install usbipd" -ForegroundColor Red
    Write-Host "Then close and reopen PowerShell as Administrator."
    exit 1
}

Write-Host "Connected USB devices:" -ForegroundColor Cyan
usbipd list

if ($BusId -eq "") {
    Write-Host ""
    Write-Host "Look for your adapter (e.g. 'USB-SERIAL CH340', 'CP210x', 'FT232R', 'STM32 Virtual COM Port')."
    $BusId = Read-Host "Enter its BUSID (e.g. 2-1)"
}

# 'bind' shares the device (needed once per device, persists across reboots)
usbipd bind --busid $BusId
# 'attach' hands it to the running WSL distro (WSL must be open)
usbipd attach --wsl --busid $BusId

Write-Host ""
Write-Host "Attached. In WSL check with:  ls /dev/ttyUSB* /dev/ttyACM*" -ForegroundColor Green
Write-Host "To give it back to Windows:   usbipd detach --busid $BusId"
