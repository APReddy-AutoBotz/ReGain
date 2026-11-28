# Run in PowerShell on the intended Windows host. Avoid publishing private paths,
# account names, license state, environment values, process arguments or serials.
$ErrorActionPreference = 'Stop'
$os = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$cpu = Get-Item 'HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0'
"Windows: edition=$($os.EditionID) release=$($os.DisplayVersion) build=$($os.CurrentBuildNumber).$($os.UBR) arch=$([Runtime.InteropServices.RuntimeInformation]::OSArchitecture)"
"CPU: $($cpu.GetValue('ProcessorNameString').Trim()) logical_processors=$([Environment]::ProcessorCount)"
if (-not ('ReGainHostInventory' -as [type])) {
    Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
public static class ReGainHostInventory {
    [StructLayout(LayoutKind.Sequential)]
    public struct MemoryStatus {
        public uint length, load;
        public ulong totalPhysical, availablePhysical, totalPageFile, availablePageFile;
        public ulong totalVirtual, availableVirtual, availableExtendedVirtual;
    }
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool GlobalMemoryStatusEx(ref MemoryStatus info);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool GetPhysicallyInstalledSystemMemory(out ulong kib);
    [DllImport("kernel32.dll")]
    public static extern bool IsProcessorFeaturePresent(uint feature);
}
'@
}
$installedKib = [uint64]0
if ([ReGainHostInventory]::GetPhysicallyInstalledSystemMemory([ref]$installedKib)) {
    "installed_ram_KiB=$installedKib"
} else {
    "installed_ram_query_win32_error=$([Runtime.InteropServices.Marshal]::GetLastWin32Error())"
}
$memory = New-Object ReGainHostInventory+MemoryStatus
$memory.length = [Runtime.InteropServices.Marshal]::SizeOf($memory)
if ([ReGainHostInventory]::GlobalMemoryStatusEx([ref]$memory)) {
    "os_visible_physical_ram_bytes=$($memory.totalPhysical)"
}
"PF_VIRT_FIRMWARE_ENABLED=$([ReGainHostInventory]::IsProcessorFeaturePresent(21))"
foreach ($disk in [IO.DriveInfo]::GetDrives()) {
    if ($disk.DriveType -eq 'Fixed' -and $disk.IsReady) {
        "$($disk.Name) capacity_bytes=$($disk.TotalSize) free_bytes=$($disk.AvailableFreeSpace)"
    }
}
foreach ($tool in 'git','python','py','cmake','qcc','q++','mkqnximage','qnxsoftwarecenter','qemu-system-x86_64','VBoxManage','vmrun','wsl') {
    "$tool on_PATH=$([bool](Get-Command $tool -CommandType Application -ErrorAction SilentlyContinue))"
}
git --version
"git --version exit=$LASTEXITCODE"
py --version
"py --version exit=$LASTEXITCODE"
foreach ($key in 'QNX_HOST','QNX_TARGET') {
    "$key configured=$([bool][Environment]::GetEnvironmentVariable($key))"
}
$rootDirs = [IO.DriveInfo]::GetDrives() | Where-Object { $_.DriveType -eq 'Fixed' -and $_.IsReady } | ForEach-Object Name
$baseDirs = @($rootDirs) + @($env:USERPROFILE,$env:ProgramFiles,${env:ProgramFiles(x86)},$env:LOCALAPPDATA,(Join-Path $env:LOCALAPPDATA 'Programs'))
foreach ($base in $baseDirs) {
    if (-not (Test-Path -LiteralPath $base -PathType Container)) { continue }
    $label = $base.Replace($env:LOCALAPPDATA, '%LOCALAPPDATA%').Replace($env:USERPROFILE, '%USERPROFILE%')
    $matches = Get-ChildItem -LiteralPath $base -Directory | Where-Object Name -Match 'qnx|qemu|vmware|virtualbox'
    "$label direct QNX/QEMU/VMware/VirtualBox directories=$(@($matches).Count)"
}
$registryRoots = @(
    'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall',
    'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall',
    'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall'
)
foreach ($root in $registryRoots) {
    if (Test-Path -LiteralPath $root) {
        $products = Get-ChildItem -LiteralPath $root | Where-Object { $_.GetValue('DisplayName') -match 'QNX|QEMU|VMware Workstation|VirtualBox' }
        "$root matching product records=$(@($products).Count)"
    }
}
$vm = Get-Process | Where-Object ProcessName -Match '^qemu|^vmware-vmx|^VirtualBoxVM|^qnx'
"QNX/QEMU/VMware guest/VirtualBox guest processes=$(@($vm).Count)"
