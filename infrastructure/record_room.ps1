param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-z][a-z0-9-]{1,14}$')][string]$Run,
    [switch]$Preview,
    [ValidateRange(1,240)][int]$Minutes=240
)
$ErrorActionPreference = 'Stop'
$base = Join-Path $PSScriptRoot ".local\runs\$Run"
if ((Get-Content -LiteralPath "$base\track.txt" -Raw).Trim() -ne 'exposure') { throw 'Expected an Exposure workspace' }
$binding = Get-Content -LiteralPath "$base\room.json" -Raw | ConvertFrom-Json
$title = "Dark Factory - Exposure $Run"
$rooms = @(band room list | Where-Object { $_ -match ('^'+[regex]::Escape($binding.room)+'\s+'+[regex]::Escape($title)+'\s*$') })
if ($rooms.Count -ne 1) { throw 'Unexpected room name or binding' }
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class RoomCapture {
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr wnd, IntPtr dc, uint flags);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr wnd);
    [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
}
'@
$null = [RoomCapture]::SetThreadDpiAwarenessContext([IntPtr](-4))
$windows = @(Get-Process -Name band-desktop | Where-Object { $_.MainWindowHandle -ne 0 })
if ($windows.Count -ne 1) { throw 'Expected a single BAND Desktop window' }
$handle = $windows[0].MainWindowHandle
$button = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Button)
function Find-ExposurePanel {
    if ([RoomCapture]::IsIconic($handle)) { return }
    $win = [System.Windows.Automation.AutomationElement]::FromHandle($handle)
    $rect = $win.Current.BoundingRectangle
    $buttons = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants,$button)
    $headers = @($buttons | Where-Object {
        $_.Current.Name -like "*$title*" -and -not $_.Current.IsOffscreen -and
        $_.Current.BoundingRectangle.Y -lt ($rect.Y+120) -and
        $_.Current.BoundingRectangle.X -gt ($rect.X+330)
    })
    if ($headers.Count -ne 1) { return }
    $walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
    $bar = $walker.GetParent($headers[0])
    if ($null -eq $bar) { return }
    $parent = $walker.GetParent($bar)
    if ($null -eq $parent) { return }
    $panel = $parent.Current.BoundingRectangle
    if ($bar.Current.BoundingRectangle.Height -gt 110 -or $panel.Width -lt 520 -or
        $panel.Height -lt 320 -or $panel.X -lt ($rect.X+185) -or
        $panel.Right -gt $rect.Right -or $panel.Bottom -gt $rect.Bottom) { return }
    [PSCustomObject]@{ Bounds=$rect; Crop=[Drawing.Rectangle]::new(
        [int]($panel.X-$rect.X), [int]($panel.Y-$rect.Y),
        [int]$panel.Width, [int]$panel.Height) }
}
function Get-ExposurePanel {
    # A redraw may detach a UI Automation element mid-query. Skip that frame.
    try { Find-ExposurePanel } catch { return }
}
$folder = Join-Path $base 'recording'
$null = New-Item -ItemType Directory -Path $folder -Force
$until = [DateTime]::UtcNow.AddMinutes($Minutes)
$last = $null
$hash = [Security.Cryptography.SHA256]::Create()
$count = 0
do {
    if (Test-Path -LiteralPath "$folder\STOP") { break }
    $before = Get-ExposurePanel
    if ($null -ne $before) {
        $image = [Drawing.Bitmap]::new([int]$before.Bounds.Width,[int]$before.Bounds.Height)
        try {
            $graphics = [Drawing.Graphics]::FromImage($image)
            $dc = $graphics.GetHdc()
            try { $ok = [RoomCapture]::PrintWindow($handle,$dc,2) }
            finally { $graphics.ReleaseHdc($dc); $graphics.Dispose() }
            $after = Get-ExposurePanel
            if ($ok -and $after -and $after.Crop.Equals($before.Crop) -and $after.Bounds.Equals($before.Bounds)) {
                $chat = $image.Clone($before.Crop,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
                $out = [IO.MemoryStream]::new()
                try {
                    $chat.Save($out,[Drawing.Imaging.ImageFormat]::Png)
                    $bytes = $out.ToArray()
                    $digest = [Convert]::ToBase64String($hash.ComputeHash($bytes))
                    if ($bytes.Length -gt 10000 -and $digest -ne $last) {
                        $name = [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssfffZ")
                        if ($Preview) { $name = "preview-$name" }
                        [IO.File]::WriteAllBytes("$folder\$name.png",$bytes)
                        $last = $digest
                        $count++
                        if ($count -eq 1) { Write-Output "First room frame $name.png" }
                    }
                } finally { $out.Dispose(); $chat.Dispose() }
            }
        } finally { $image.Dispose() }
    }
    if ($Preview) {
        if ($count -eq 0) { throw 'No confirmed Exposure panel frame. No image saved.' }
        break
    }
    Start-Sleep -Milliseconds 1500
} while ([DateTime]::UtcNow -lt $until)
$hash.Dispose()
Write-Output "Saved $count distinct room frames"
