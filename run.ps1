param (
    [string]$command = $(throw "Command is required"),
    [string]$inputDir,
    [string]$outputDir,
    [string]$jsonlDir,
    [switch]$overwrite,
    [switch]$verify,
    [switch]$skipGs,
    [switch]$skipJsonl,
    [switch]$verbose
)

function Show-Usage {
    Write-Host @"
sb2gs Batch Processing Tool

USAGE:
  .\run.ps1 <command> [options]

COMMANDS:
  test              Run tests on sample .sb3 files
  batch             Batch process multiple .sb3 files
  convert-single    Convert a single .sb3 file to GobosScript
  gs-to-jsonl       Convert a GobosScript project to JSONL
  help              Show this help message

BATCH COMMAND OPTIONS:
  -inputDir <path>      Directory containing .sb3 files (required)
  -outputDir <path>     Output directory for GobosScript projects (default: inputDir)
  -jsonlDir <path>      Output directory for JSONL files (default: outputDir)
  -overwrite            Overwrite existing outputs
  -verify               Verify GobosScript output using goboscript
  -skipGs               Skip GobosScript conversion
  -skipJsonl            Skip JSONL conversion
  -verbose              Enable verbose logging

EXAMPLES:
  # Process all .sb3 files in a folder
  .\run.ps1 batch -inputDir "C:\my_projects"
  
  # Process with custom output directories
  .\run.ps1 batch -inputDir "C:\my_projects" -outputDir "C:\output\gs" -jsonlDir "C:\output\jsonl"
  
  # Process and verify/overwrite
  .\run.ps1 batch -inputDir "C:\my_projects" -overwrite -verify
  
  # Run tests
  .\run.ps1 test

"@
}

function Invoke-Batch {
    if (-not $inputDir) {
        Write-Host "Error: -inputDir is required for batch command" -ForegroundColor Red
        Show-Usage
        exit 1
    }
    
    if (-not (Test-Path $inputDir -PathType Container)) {
        Write-Host "Error: Input directory does not exist: $inputDir" -ForegroundColor Red
        exit 1
    }
    
    $args = @("batch_process.py", $inputDir)
    
    if ($outputDir) {
        $args += @("-o", $outputDir)
    }
    if ($jsonlDir) {
        $args += @("-j", $jsonlDir)
    }
    if ($overwrite) {
        $args += "--overwrite"
    }
    if ($verify) {
        $args += "--verify"
    }
    if ($skipGs) {
        $args += "--skip-gs"
    }
    if ($skipJsonl) {
        $args += "--skip-jsonl"
    }
    if ($verbose) {
        $args += "-v"
    }
    
    Write-Host "Starting batch processing..." -ForegroundColor Green
    Write-Host "Input: $inputDir" -ForegroundColor Cyan
    if ($outputDir) {
        Write-Host "Output (GobosScript): $outputDir" -ForegroundColor Cyan
    }
    if ($jsonlDir) {
        Write-Host "Output (JSONL): $jsonlDir" -ForegroundColor Cyan
    }
    
    & python @args
}

function Invoke-Test {
    Write-Host "Running tests..." -ForegroundColor Green
    foreach ($project in Get-ChildItem -Path tests/* -Include *.sb3 -ErrorAction SilentlyContinue) {
        Write-Host "Testing: $($project.Name)" -ForegroundColor Cyan
        & python -m sb2gs $project.FullName --overwrite --verify
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Test failed for $($project.Name)" -ForegroundColor Red
            exit 1
        }
    }
    Write-Host "All tests passed!" -ForegroundColor Green
}

function Invoke-ConvertSingle {
    if (-not $inputDir) {
        Write-Host "Error: -inputDir (sb3 file path) is required" -ForegroundColor Red
        Show-Usage
        exit 1
    }
    
    $sb3File = Get-Item $inputDir -ErrorAction SilentlyContinue
    if (-not $sb3File -or $sb3File.Extension -ne ".sb3") {
        Write-Host "Error: Invalid sb3 file: $inputDir" -ForegroundColor Red
        exit 1
    }
    
    $args = @("-m", "sb2gs", $sb3File.FullName)
    if ($outputDir) {
        $args += $outputDir
    }
    if ($overwrite) {
        $args += "--overwrite"
    }
    if ($verify) {
        $args += "--verify"
    }
    
    Write-Host "Converting $($sb3File.Name)..." -ForegroundColor Green
    & python @args
}

function Invoke-GsToJsonl {
    if (-not $inputDir) {
        Write-Host "Error: -inputDir (GobosScript project path) is required" -ForegroundColor Red
        Show-Usage
        exit 1
    }
    
    $gsDir = Get-Item $inputDir -ErrorAction SilentlyContinue
    if (-not $gsDir -or -not $gsDir.PSIsContainer) {
        Write-Host "Error: Invalid GobosScript project directory: $inputDir" -ForegroundColor Red
        exit 1
    }
    
    $args = @("gsToJsonl.py", $gsDir.FullName)
    if ($outputDir) {
        $args += @("-o", $outputDir)
    }
    
    Write-Host "Converting $($gsDir.Name) to JSONL..." -ForegroundColor Green
    & python @args
}

switch ($command.ToLower()) {
    "batch" {
        Invoke-Batch
    }
    "test" {
        Invoke-Test
    }
    "convert-single" {
        Invoke-ConvertSingle
    }
    "gs-to-jsonl" {
        Invoke-GsToJsonl
    }
    "help" {
        Show-Usage
    }
    default {
        Write-Host "Unknown command: $command" -ForegroundColor Red
        Show-Usage
        exit 1
    }
}
