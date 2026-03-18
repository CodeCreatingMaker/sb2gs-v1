# Interactive batch processing setup wizard
# Run with: .\quick_start.ps1

Write-Host @"
╔══════════════════════════════════════════════════════════════╗
║          sb2gs Batch Processing Setup Wizard                 ║
║     Scratch → GobosScript → JSONL (LLM Fine-tuning)         ║
╚══════════════════════════════════════════════════════════════╝
"@ -ForegroundColor Cyan

Write-Host ""
Write-Host "This wizard will help you set up batch processing of Scratch projects." -ForegroundColor Gray
Write-Host ""

# Step 1: Input directory
$inputDir = Read-Host "📁 Please enter the directory containing .sb3 files"
$inputDir = $inputDir.Trim('"')

if (-not (Test-Path $inputDir -PathType Container)) {
    Write-Host "❌ Error: Directory does not exist: $inputDir" -ForegroundColor Red
    exit 1
}

$sb3Count = (Get-ChildItem -Path $inputDir -Filter "*.sb3" -Recurse).Count
if ($sb3Count -eq 0) {
    Write-Host "⚠️  Warning: No .sb3 files found in $inputDir" -ForegroundColor Yellow
}
else {
    Write-Host "✓ Found $sb3Count .sb3 file(s)" -ForegroundColor Green
}

Write-Host ""

# Step 2: Output directory
$useDefaultOutput = Read-Host "Use same directory as input for GobosScript projects? (y/n, default: y)" -Default "y"
$outputDir = $null
if ($useDefaultOutput -ne "y" -and $useDefaultOutput -ne "") {
    $outputDir = Read-Host "📁 Enter output directory for GobosScript projects"
    $outputDir = $outputDir.Trim('"')
    New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
    Write-Host "✓ Output directory set to: $outputDir" -ForegroundColor Green
}

Write-Host ""

# Step 3: JSONL output
$useDefaultJsonl = Read-Host "Use same directory as GobosScript output for JSONL files? (y/n, default: y)" -Default "y"
$jsonlDir = $null
if ($useDefaultJsonl -ne "y" -and $useDefaultJsonl -ne "") {
    $jsonlDir = Read-Host "📁 Enter output directory for JSONL files"
    $jsonlDir = $jsonlDir.Trim('"')
    New-Item -ItemType Directory -Force -Path $jsonlDir | Out-Null
    Write-Host "✓ JSONL directory set to: $jsonlDir" -ForegroundColor Green
}

Write-Host ""

# Step 4: Options
$skipGs = Read-Host "Skip GobosScript conversion (process existing projects)? (y/n, default: n)" -Default "n"
$skipJsonl = Read-Host "Skip JSONL conversion (only create GobosScript)? (y/n, default: n)" -Default "n"
$overwrite = Read-Host "Overwrite existing outputs? (y/n, default: n)" -Default "n"
$verify = Read-Host "Verify GobosScript compilation? (y/n, default: n)" -Default "n"
$verbose = Read-Host "Enable verbose logging? (y/n, default: n)" -Default "n"

Write-Host ""

# Step 5: Confirm
Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "Configuration Summary:" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "Input Directory:          $inputDir" -ForegroundColor White
if ($outputDir) {
    Write-Host "GobosScript Output:       $outputDir" -ForegroundColor White
}
else {
    Write-Host "GobosScript Output:       Same as input" -ForegroundColor White
}
if ($jsonlDir) {
    Write-Host "JSONL Output:             $jsonlDir" -ForegroundColor White
}
else {
    Write-Host "JSONL Output:             Same as GobosScript output" -ForegroundColor White
}
Write-Host ""
Write-Host "Options:" -ForegroundColor White
Write-Host "  Skip GobosScript:        $($skipGs -eq 'y')" -ForegroundColor White
Write-Host "  Skip JSONL:              $($skipJsonl -eq 'y')" -ForegroundColor White
Write-Host "  Overwrite:               $($overwrite -eq 'y')" -ForegroundColor White
Write-Host "  Verify:                  $($verify -eq 'y')" -ForegroundColor White
Write-Host "  Verbose:                 $($verbose -eq 'y')" -ForegroundColor White
Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Cyan

$confirm = Read-Host "Continue with processing? (y/n, default: y)" -Default "y"
if ($confirm -ne "y" -and $confirm -ne "") {
    Write-Host "Cancelled." -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "🚀 Starting batch processing..." -ForegroundColor Green
Write-Host ""

# Build command
$args = @("batch", "-inputDir", $inputDir)

if ($outputDir) {
    $args += "-outputDir"
    $args += $outputDir
}

if ($jsonlDir) {
    $args += "-jsonlDir"
    $args += $jsonlDir
}

if ($skipGs -eq "y") {
    $args += "--skipGs"
}

if ($skipJsonl -eq "y") {
    $args += "--skipJsonl"
}

if ($overwrite -eq "y") {
    $args += "-overwrite"
}

if ($verify -eq "y") {
    $args += "-verify"
}

if ($verbose -eq "y") {
    $args += "-verbose"
}

# Run
& .\run.ps1 @args

# Success message
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✨ Batch processing completed successfully!" -ForegroundColor Green
    Write-Host ""
    
    if ($jsonlDir) {
        $outPath = $jsonlDir
    }
    elseif ($outputDir) {
        $outPath = $outputDir
    }
    else {
        $outPath = $inputDir
    }
    
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Check output files in: $outPath" -ForegroundColor Gray
    Write-Host "  2. Use JSONL files for LLM fine-tuning" -ForegroundColor Gray
    Write-Host "  3. See README_BATCH_PROCESSING.md for more details" -ForegroundColor Gray
}
else {
    Write-Host ""
    Write-Host "❌ Batch processing failed. Check the output above for details." -ForegroundColor Red
}
