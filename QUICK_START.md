# sb2gs Batch Processing Quick Start Guide

## 📋 Overview

sb2gs now supports **batch processing Scratch projects** with a complete workflow:

```
Multiple .sb3 files 
    ↓ (sb2gs conversion)
GobosScript projects 
    ↓ (gsToJsonl extraction)
JSONL fine-tuning datasets
    ↓ (for training)
Fine-tuned language models
```

## 🚀 Quick Start (5 minutes)

### Method 1: Interactive Wizard (Recommended for beginners)

```powershell
.\quick_start.ps1
```

This will guide you through:
- Selecting input folder (containing .sb3 files)
- Setting output directories
- Configuring conversion options
- Automatic processing

### Method 2: One-liner (Fast start)

```powershell
# Simplest usage - process all .sb3 files in current directory
.\run.ps1 batch -inputDir "C:\path\to\your\sb3_files"
```

## 📚 Common Examples

### Example 1: Basic Batch Conversion

```powershell
# Process all .sb3 files in a folder
# Outputs: GobosScript projects + JSONL data for fine-tuning
.\run.ps1 batch -inputDir "D:\MyProjects\ScratchFiles"
```

**Output structure:**
```
D:\MyProjects\ScratchFiles\
├── project1.sb3
├── project1/                    ← GobosScript project
│   ├── goboscript.toml
│   ├── stage.gs
│   ├── Sprite1.gs
│   └── assets/
├── project1.jsonl              ← JSONL for fine-tuning
├── project2.sb3
├── project2/
├── project2.jsonl
└── ...
```

### Example 2: Custom Output Directories

Separate source files, converted projects, and training data:

```powershell
.\run.ps1 batch `
    -inputDir "D:\Source\Scratch" `
    -outputDir "D:\Output\GobosScript" `
    -jsonlDir "D:\Output\TrainingData"
```

### Example 3: Skip JSONL Generation

Generate only GobosScript projects (for code inspection):

```powershell
.\run.ps1 batch -inputDir "D:\Projects" -skipJsonl
```

### Example 4: Skip GobosScript Conversion

Generate only JSONL from already-converted projects:

```powershell
.\run.ps1 batch -inputDir "D:\Output\GobosScript" -skipGs
```

### Example 5: Verify and Overwrite

Ensure correct conversion and overwrite old outputs:

```powershell
.\run.ps1 batch -inputDir "D:\Projects" -verify -overwrite
```

### Example 6: Convert Single File

Process a single .sb3 file:

```powershell
# Convert to GobosScript
.\run.ps1 convert-single -inputDir "D:\project.sb3"

# Specify output location
.\run.ps1 convert-single -inputDir "D:\project.sb3" -outputDir "D:\output"

# Verify output
.\run.ps1 convert-single -inputDir "D:\project.sb3" -verify
```

### Example 7: Manual GobosScript → JSONL Conversion

```powershell
.\run.ps1 gs-to-jsonl -inputDir "D:\ProjectName.gs" -outputDir "D:\ProjectName.jsonl"
```

## 🎯 Real-World Scenarios

### Scenario A: Process Entire Course

Converting a full course's Scratch projects to fine-tuning data:

```powershell
# 1. Prepare source directory
# D:\Courses\Python101\
#   ├── Lesson01.sb3
#   ├── Lesson02.sb3
#   ├── ...
#   └── Lesson20.sb3

# 2. Execute batch conversion
.\run.ps1 batch `
    -inputDir "D:\Courses\Python101" `
    -outputDir "D:\Converted\Python101\GobosScript" `
    -jsonlDir "D:\Converted\Python101\TrainingData" `
    -overwrite -verbose

# 3. Check results
Get-ChildItem "D:\Converted\Python101\TrainingData" -Filter "*.jsonl"

# Output: 20 JSONL files ready for fine-tuning
```

### Scenario B: Incremental Updates

Add more projects to your fine-tuning dataset over time:

```powershell
# First batch
.\run.ps1 batch -inputDir "D:\Batch1" -outputDir "D:\Output" -jsonlDir "D:\Data"

# Subsequent batches (append without overwriting)
.\run.ps1 batch -inputDir "D:\Batch2" -outputDir "D:\Output" -jsonlDir "D:\Data"

# Combine all JSONL files for training
cat D:\Data\*.jsonl > D:\Combined\all_training_data.jsonl
```

### Scenario C: Fix and Reprocess

Previous conversion had issues, need to reprocess:

```powershell
# Reprocess with verification and overwrite
.\run.ps1 batch -inputDir "D:\Projects" -overwrite -verify -verbose

# New JSONL files will replace old ones
```

## 🔧 Advanced Usage

### Direct Python API

For custom requirements, use Python directly:

```bash
# Batch processing
python batch_process.py "D:\projects" `
    -o "D:\output\gs" `
    -j "D:\output\jsonl" `
    --overwrite --verify -v

# Convert single project to JSONL
python gsToJsonl.py "D:\projects\MyProject.gs" `
    -o "D:\output\MyProject.jsonl"
```

### Enable Detailed Logging

```powershell
# See every step of the conversion
.\run.ps1 batch -inputDir "D:\Projects" -verbose
```

## 📊 Output File Specifications

### GobosScript Project Structure

```
ProjectName.gs/
├── goboscript.toml              # Project configuration
├── stage.gs                     # Stage code
├── Sprite1.gs                   # Sprite 1 code
├── Sprite2.gs                   # Sprite 2 code
└── assets/                      # Assets folder
    ├── image1.png               # Costume images
    ├── image2.svg
    ├── sound1.wav               # Sound files
    └── ...
```

### JSONL File Format (for fine-tuning)

```json
{"project_name": "MyProject", "file_type": "stage.gs", "code": "costumes \"assets/...\" as \"...\";\nvar score = 0;", "config": "bitmap_resolution = 2\n..."}
{"project_name": "MyProject", "file_type": "Sprite1.gs", "code": "script {\n  onflag {\n    goto 0, 0;\n  }\n}", "config": "bitmap_resolution = 2\n..."}
{"project_name": "MyProject", "file_type": "Sprite2.gs", "code": "script {\n  forever {\n    move 10 steps;\n  }\n}", "config": "bitmap_resolution = 2\n..."}
```

Each line is an independent JSON object containing:
- **project_name**: Project identifier
- **file_type**: File type (stage.gs or sprite name)
- **code**: GobosScript source code
- **config**: Configuration from goboscript.toml

## 💾 Using with LLM Fine-tuning

Use generated JSONL files for model fine-tuning:

### OpenAI Fine-tuning Example

```python
from openai import OpenAI

client = OpenAI()

# Upload JSONL file
file = client.files.create(
    file=open("training_data.jsonl", "rb"),
    purpose="fine-tune"
)

# Create fine-tuning job
response = client.fine_tuning.jobs.create(
    training_file=file.id,
    model="gpt-3.5-turbo"
)
```

### Combining Multiple JSONL Files

```powershell
# Merge all JSONL files into one large file
Get-Content "D:\Output\*.jsonl" | Out-File "D:\Output\combined_training_data.jsonl"
```

## ⚠️ FAQ

### Q1: How to handle large batches?

```powershell
# A: Batch processing automatically handles files sequentially
# Use -verbose to monitor real-time progress
.\run.ps1 batch -inputDir "D:\LargeDataset" -verbose
```

### Q2: What if conversion fails?

```powershell
# A: Enable detailed logging to identify issues
.\run.ps1 batch -inputDir "D:\Projects" -verbose

# Or save output to a log file
.\run.ps1 batch -inputDir "D:\Projects" 2>&1 | Tee-Object error.log
```

### Q3: Will original .sb3 files be preserved?

```powershell
# A: Yes! Conversion doesn't delete .sb3 files
# Only generates .gs projects and .jsonl files alongside them
```

### Q4: JSONL file too large?

```powershell
# A: Each line is independent JSON, can be split easily
# Get file size
(Get-Item "D:\training_data.jsonl").Length

# Split for fine-tuning if needed (platform-dependent)
```

### Q5: How to validate conversion quality?

```powershell
# A: Use -verify option for goboscript compiler checking
.\run.ps1 batch -inputDir "D:\Projects" -verify
```

## 📞 Getting Help

```powershell
# View all available commands
.\run.ps1 help

# View specific command help
.\run.ps1 batch -h
python gsToJsonl.py -h
python batch_process.py -h
```

## 🎓 Recommended Workflow

```powershell
# Complete workflow (recommended)
1. .\quick_start.ps1                  # Interactive setup
   or
   .\run.ps1 batch -inputDir "..." -outputDir "..." -jsonlDir "..."

2. # Wait for processing (progress displayed)

3. # Check generated JSONL files
   Get-ChildItem ".../*.jsonl" -Recurse

4. # Use JSONL files for model fine-tuning
   # Upload to OpenAI, Hugging Face, etc.
```

## 📝 Configuration

### Python Path (if needed)

For multiple Python installations:

```powershell
# Explicitly specify Python path
$env:PYTHON = "C:\Python313\python.exe"
.\run.ps1 batch -inputDir "D:\Projects"
```

## 🚨 Important Notes

1. **Disk Space**: Generated GobosScript projects may be larger than source .sb3 files
2. **Network Drives**: Local drives recommended for better performance
3. **Permissions**: Ensure write access to output directories
4. **Backup**: Consider backing up original .sb3 files before first use

## 📄 Complete Documentation

See [README_BATCH_PROCESSING.md](README_BATCH_PROCESSING.md) for comprehensive documentation.

## 🎉 Success Indicators

Successful conversion shows:

```
============================================================
BATCH PROCESSING SUMMARY
============================================================
Successful: 20
  ✓ project1.sb3
  ✓ project2.sb3
  ...
  ✓ project20.sb3

All files processed successfully!
```

---

**Ready to start?** 🚀

```powershell
.\quick_start.ps1
```

Or directly:

```powershell
.\run.ps1 batch -inputDir "C:\your\sb3\files"
```
