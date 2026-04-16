param(
    [string]$SourceHome = $env:USERPROFILE,
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot)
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

function Get-FrontMatterMap {
    param([Parameter(Mandatory = $true)][string]$SkillFile)

    $content = [System.IO.File]::ReadAllText($SkillFile, [System.Text.Encoding]::UTF8)
    $lines = [System.Text.RegularExpressions.Regex]::Split($content, "`r?`n")
    if ($lines.Count -lt 3 -or $lines[0].Trim() -ne '---') {
        return @{}
    }

    $endIndex = $null
    for ($i = 1; $i -lt $lines.Count; $i++) {
        if ($lines[$i].Trim() -eq '---') {
            $endIndex = $i
            break
        }
    }

    if ($null -eq $endIndex) {
        return @{}
    }

    $map = @{}
    for ($i = 1; $i -lt $endIndex; $i++) {
        $line = $lines[$i]
        if ($line -match '^\s*([A-Za-z0-9_.-]+)\s*:\s*(.*)\s*$') {
            $key = $matches[1]
            $value = $matches[2].Trim()

            if (-not $value) {
                $multilineValue = [System.Collections.Generic.List[string]]::new()
                $nextIndex = $i + 1

                while ($nextIndex -lt $endIndex -and $lines[$nextIndex] -match '^\s+(.+?)\s*$') {
                    $multilineValue.Add($matches[1])
                    $nextIndex++
                }

                if ($multilineValue.Count -gt 0) {
                    $value = ($multilineValue -join ' ').Trim()
                    $i = $nextIndex - 1
                }
            }

            if (
                ($value.StartsWith('"') -and $value.EndsWith('"')) -or
                ($value.StartsWith("'") -and $value.EndsWith("'"))
            ) {
                $value = $value.Substring(1, $value.Length - 2)
            }

            if (-not $map.ContainsKey($key)) {
                $map[$key] = $value
            }
        }
    }

    return $map
}

function Normalize-Separators {
    param([Parameter(Mandatory = $true)][string]$PathValue)

    return $PathValue.Replace('/', '\')
}

function Get-RelativeDirectoryPath {
    param(
        [Parameter(Mandatory = $true)][string]$BaseDirectory,
        [Parameter(Mandatory = $true)][string]$TargetDirectory
    )

    $resolvedBase = (Resolve-Path -LiteralPath $BaseDirectory).Path.TrimEnd('\') + '\'
    $resolvedTarget = (Resolve-Path -LiteralPath $TargetDirectory).Path
    $baseUri = [System.Uri]$resolvedBase
    $targetUri = [System.Uri]$resolvedTarget
    $relativeUri = $baseUri.MakeRelativeUri($targetUri)

    return [System.Uri]::UnescapeDataString($relativeUri.ToString()).Replace('/', '\')
}

function Add-SkillRecord {
    param(
        [Parameter(Mandatory = $true)]$Records,
        [Parameter(Mandatory = $true)][string]$SkillFile,
        [Parameter(Mandatory = $true)][string]$RelativeSkillPath,
        [Parameter(Mandatory = $true)][string]$QualifiedName,
        [Parameter(Mandatory = $true)][string]$GroupName,
        [Parameter(Mandatory = $true)][string]$InstallRoot,
        [Parameter(Mandatory = $true)][string]$SourceKind,
        [string]$PluginName = '',
        [string]$PluginVersion = ''
    )

    $frontMatter = Get-FrontMatterMap -SkillFile $SkillFile
    $skillDir = Split-Path -Parent $SkillFile
    $relativeDir = Normalize-Separators -PathValue $RelativeSkillPath
    $installPath = Normalize-Separators -PathValue (Join-Path $InstallRoot $relativeDir)
    $skillName = if ($frontMatter.ContainsKey('name') -and $frontMatter['name']) {
        $frontMatter['name']
    }
    else {
        Split-Path -Leaf $skillDir
    }
    $description = if ($frontMatter.ContainsKey('description') -and $frontMatter['description']) {
        $frontMatter['description']
    }
    else {
        '(description not found in front matter)'
    }

    $Records.Add([pscustomobject][ordered]@{
            name              = $skillName
            qualifiedName     = $QualifiedName
            description       = $description
            group             = $GroupName
            sourceKind        = $SourceKind
            sourcePath        = $skillDir
            installPath       = $installPath
            relativeSkillPath = $relativeDir
            plugin            = $PluginName
            pluginVersion     = $PluginVersion
        })
}

$payloadRoot = Join-Path $BundleRoot 'payload'
$catalogPath = Join-Path $BundleRoot 'SKILL_CATALOG.md'
$manifestPath = Join-Path $BundleRoot 'manifest.json'

Ensure-Directory -Path $payloadRoot
Ensure-Directory -Path (Join-Path $payloadRoot '.codex')
Ensure-Directory -Path (Join-Path $payloadRoot '.agents')
Ensure-Directory -Path (Join-Path $payloadRoot '.codex\plugins\cache')

$copyJobs = @(
    @{
        Name        = 'Codex skills'
        Source      = Join-Path $SourceHome '.codex\skills'
        Destination = Join-Path $payloadRoot '.codex\skills'
    },
    @{
        Name        = 'Agents skills'
        Source      = Join-Path $SourceHome '.agents\skills'
        Destination = Join-Path $payloadRoot '.agents\skills'
    },
    @{
        Name        = 'Plugin skill cache'
        Source      = Join-Path $SourceHome '.codex\plugins\cache\openai-curated'
        Destination = Join-Path $payloadRoot '.codex\plugins\cache\openai-curated'
    }
)

foreach ($job in $copyJobs) {
    if (Test-Path -LiteralPath $job.Source) {
        Copy-DirectoryContents -Source $job.Source -Destination $job.Destination
    }
}

$records = [System.Collections.Generic.List[object]]::new()

$codexSkillsRoot = Join-Path $SourceHome '.codex\skills'
if (Test-Path -LiteralPath $codexSkillsRoot) {
    Get-ChildItem -LiteralPath $codexSkillsRoot -Recurse -Filter 'SKILL.md' -File | ForEach-Object {
        $relativeDir = Get-RelativeDirectoryPath -BaseDirectory $codexSkillsRoot -TargetDirectory (Split-Path -Parent $_.FullName)
        $normalizedRelativeDir = Normalize-Separators -PathValue $relativeDir
        $isSystemSkill = $normalizedRelativeDir -like '.system*'
        $prefix = if ($isSystemSkill) { 'system' } else { 'local' }
        $groupName = if ($isSystemSkill) { 'Codex .system skills' } else { 'Codex local skills' }
        $frontMatter = Get-FrontMatterMap -SkillFile $_.FullName
        $skillBaseName = if ($frontMatter.ContainsKey('name') -and $frontMatter['name']) {
            $frontMatter['name']
        }
        else {
            Split-Path -Leaf (Split-Path -Parent $_.FullName)
        }

        Add-SkillRecord `
            -Records $records `
            -SkillFile $_.FullName `
            -RelativeSkillPath $normalizedRelativeDir `
            -QualifiedName "$prefix`:$skillBaseName" `
            -GroupName $groupName `
            -InstallRoot '%USERPROFILE%\.codex\skills' `
            -SourceKind 'codex'
    }
}

$agentsSkillsRoot = Join-Path $SourceHome '.agents\skills'
if (Test-Path -LiteralPath $agentsSkillsRoot) {
    Get-ChildItem -LiteralPath $agentsSkillsRoot -Recurse -Filter 'SKILL.md' -File | ForEach-Object {
        $relativeDir = Get-RelativeDirectoryPath -BaseDirectory $agentsSkillsRoot -TargetDirectory (Split-Path -Parent $_.FullName)
        $normalizedRelativeDir = Normalize-Separators -PathValue $relativeDir
        $frontMatter = Get-FrontMatterMap -SkillFile $_.FullName
        $skillBaseName = if ($frontMatter.ContainsKey('name') -and $frontMatter['name']) {
            $frontMatter['name']
        }
        else {
            Split-Path -Leaf (Split-Path -Parent $_.FullName)
        }

        Add-SkillRecord `
            -Records $records `
            -SkillFile $_.FullName `
            -RelativeSkillPath $normalizedRelativeDir `
            -QualifiedName "agents`:$skillBaseName" `
            -GroupName 'Agents superpowers skills' `
            -InstallRoot '%USERPROFILE%\.agents\skills' `
            -SourceKind 'agents'
    }
}

$pluginCacheRoot = Join-Path $SourceHome '.codex\plugins\cache\openai-curated'
if (Test-Path -LiteralPath $pluginCacheRoot) {
    Get-ChildItem -LiteralPath $pluginCacheRoot -Directory | ForEach-Object {
        $pluginName = $_.Name
        Get-ChildItem -LiteralPath $_.FullName -Directory | ForEach-Object {
            $pluginVersion = $_.Name
            $skillsRoot = Join-Path $_.FullName 'skills'
            if (-not (Test-Path -LiteralPath $skillsRoot)) {
                return
            }

            Get-ChildItem -LiteralPath $skillsRoot -Directory | ForEach-Object {
                $skillFile = Join-Path $_.FullName 'SKILL.md'
                if (-not (Test-Path -LiteralPath $skillFile)) {
                    return
                }

                $relativeDir = Normalize-Separators -PathValue "$pluginName\$pluginVersion\skills\$($_.Name)"
                $frontMatter = Get-FrontMatterMap -SkillFile $skillFile
                $skillBaseName = if ($frontMatter.ContainsKey('name') -and $frontMatter['name']) {
                    $frontMatter['name']
                }
                else {
                    $_.Name
                }

                Add-SkillRecord `
                    -Records $records `
                    -SkillFile $skillFile `
                    -RelativeSkillPath $relativeDir `
                    -QualifiedName "$pluginName`:$skillBaseName" `
                    -GroupName "Plugin skills - $pluginName" `
                    -InstallRoot '%USERPROFILE%\.codex\plugins\cache\openai-curated' `
                    -SourceKind 'plugin' `
                    -PluginName $pluginName `
                    -PluginVersion $pluginVersion
            }
        }
    }
}

$orderedRecords = $records | Sort-Object group, qualifiedName, installPath
$groupSummaries = $orderedRecords |
Group-Object group |
Sort-Object Name |
ForEach-Object {
    [ordered]@{
        group = $_.Name
        count = $_.Count
    }
}

$manifest = [ordered]@{
    bundleName     = Split-Path -Leaf $BundleRoot
    generatedAt    = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK')
    sourceHome     = $SourceHome
    totalSkills    = $orderedRecords.Count
    groupSummaries = $groupSummaries
    skills         = $orderedRecords
}

$manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $manifestPath -Encoding utf8

$catalogLines = [System.Collections.Generic.List[string]]::new()
$catalogLines.Add('# Codex Skill Bundle Catalog')
$catalogLines.Add('')
$catalogLines.Add("Generated at: $($manifest.generatedAt)")
$catalogLines.Add("Total skills: $($manifest.totalSkills)")
$catalogLines.Add('')
$catalogLines.Add('This catalog is grouped by final install target, so it can be shared directly with other Codex users.')
$catalogLines.Add('')
$catalogLines.Add('Notes:')
$catalogLines.Add('- GitHub, Gmail, Notion, and Slack plugin skills are included in this bundle, but account connections and login state are not copied.')
$catalogLines.Add('- After installing, each user still needs to connect their own accounts inside Codex.')
$catalogLines.Add('- Restart Codex after installation.')
$catalogLines.Add('')

foreach ($summary in $groupSummaries) {
    $catalogLines.Add("## $($summary.group) ($($summary.count))")
    $catalogLines.Add('')
    $catalogLines.Add('| Skill | Description | Install path |')
    $catalogLines.Add('| --- | --- | --- |')

    $orderedRecords |
    Where-Object { $_.group -eq $summary.group } |
    ForEach-Object {
        $description = $_.description.Replace('|', '\|')
        $installPath = $_.installPath.Replace('|', '\|')
        $catalogLines.Add("| $($_.qualifiedName) | $description | $installPath |")
    }

    $catalogLines.Add('')
}

$catalogLines | Set-Content -LiteralPath $catalogPath -Encoding utf8

Write-Host "Bundle root: $BundleRoot"
Write-Host "Manifest: $manifestPath"
Write-Host "Catalog: $catalogPath"
Write-Host "Total skills: $($manifest.totalSkills)"
