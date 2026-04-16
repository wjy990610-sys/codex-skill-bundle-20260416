param(
    [string]$DestinationHome = $env:USERPROFILE
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Ensure-Directory {
    param([Parameter(Mandatory = $true)][string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
    }
}

function Copy-DirectoryContents {
    param(
        [Parameter(Mandatory = $true)][string]$Source,
        [Parameter(Mandatory = $true)][string]$Destination
    )

    Ensure-Directory -Path $Destination

    Get-ChildItem -LiteralPath $Source -Force | ForEach-Object {
        $targetPath = Join-Path $Destination $_.Name

        if ($_.PSIsContainer) {
            Copy-DirectoryContents -Source $_.FullName -Destination $targetPath
        }
        else {
            Copy-Item -LiteralPath $_.FullName -Destination $targetPath -Force
        }
    }
}

function Backup-ExistingItem {
    param(
        [Parameter(Mandatory = $true)][string]$ExistingPath,
        [Parameter(Mandatory = $true)][string]$BackupPath
    )

    Ensure-Directory -Path (Split-Path -Parent $BackupPath)

    if ((Get-Item -LiteralPath $ExistingPath).PSIsContainer) {
        Copy-DirectoryContents -Source $ExistingPath -Destination $BackupPath
    }
    else {
        Copy-Item -LiteralPath $ExistingPath -Destination $BackupPath -Force
    }
}

function Install-TopLevelChildren {
    param(
        [Parameter(Mandatory = $true)][string]$SourceRoot,
        [Parameter(Mandatory = $true)][string]$DestinationRoot,
        [Parameter(Mandatory = $true)][string]$BackupRoot
    )

    if (-not (Test-Path -LiteralPath $SourceRoot)) {
        return
    }

    Ensure-Directory -Path $DestinationRoot

    Get-ChildItem -LiteralPath $SourceRoot -Force | ForEach-Object {
        $destinationItem = Join-Path $DestinationRoot $_.Name
        $backupItem = Join-Path $BackupRoot $_.Name

        if (Test-Path -LiteralPath $destinationItem) {
            Backup-ExistingItem -ExistingPath $destinationItem -BackupPath $backupItem
        }

        if ($_.PSIsContainer) {
            Copy-DirectoryContents -Source $_.FullName -Destination $destinationItem
        }
        else {
            Ensure-Directory -Path (Split-Path -Parent $destinationItem)
            Copy-Item -LiteralPath $_.FullName -Destination $destinationItem -Force
        }
    }
}

$packageRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$payloadRoot = Join-Path $packageRoot 'payload'
$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupRoot = Join-Path $DestinationHome "codex-skill-bundle-backups\$timestamp"

Ensure-Directory -Path $backupRoot

$jobs = @(
    @{
        Source      = Join-Path $payloadRoot '.codex\skills'
        Destination = Join-Path $DestinationHome '.codex\skills'
        Backup      = Join-Path $backupRoot '.codex\skills'
        Label       = 'Codex skills'
    },
    @{
        Source      = Join-Path $payloadRoot '.agents\skills'
        Destination = Join-Path $DestinationHome '.agents\skills'
        Backup      = Join-Path $backupRoot '.agents\skills'
        Label       = 'Agents skills'
    },
    @{
        Source      = Join-Path $payloadRoot '.codex\plugins\cache\openai-curated'
        Destination = Join-Path $DestinationHome '.codex\plugins\cache\openai-curated'
        Backup      = Join-Path $backupRoot '.codex\plugins\cache\openai-curated'
        Label       = 'Plugin skill cache'
    }
)

foreach ($job in $jobs) {
    if (Test-Path -LiteralPath $job.Source) {
        Write-Host "Installing $($job.Label)..."
        Install-TopLevelChildren -SourceRoot $job.Source -DestinationRoot $job.Destination -BackupRoot $job.Backup
    }
}

Write-Host ''
Write-Host 'Installation finished.'
Write-Host "Backup directory: $backupRoot"
Write-Host 'Restart Codex and reconnect GitHub/Gmail/Notion/Slack if needed.'
