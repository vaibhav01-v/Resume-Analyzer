<#
.SYNOPSIS
    Cross-platform automation script for Resume Screener on Windows PowerShell.
.EXAMPLE
    .\tasks.ps1 install
    .\tasks.ps1 test
    .\tasks.ps1 run-api
    .\tasks.ps1 run-ui
    .\tasks.ps1 docker-up
#>

param(
    [Parameter(Position=0, Mandatory=$true)]
    [ValidateSet("install", "test", "test-unit", "test-integration", "lint", "format", "run-api", "run-ui", "docker-up", "docker-down", "clean")]
    [string]$Task
)

$VenvPython = ".\.venv\Scripts\python.exe"
$VenvPip = ".\.venv\Scripts\pip.exe"
$VenvPytest = ".\.venv\Scripts\pytest.exe"
$VenvRuff = ".\.venv\Scripts\ruff.exe"
$VenvUvicorn = ".\.venv\Scripts\uvicorn.exe"
$VenvStreamlit = ".\.venv\Scripts\streamlit.exe"

switch ($Task) {
    "install" {
        Write-Host "Setting up Python virtual environment..." -ForegroundColor Cyan
        python -m venv .venv
        & $VenvPip install --upgrade pip
        & $VenvPip install -r requirements.txt
        & $VenvPip install -e .
        & $VenvPython -m spacy download en_core_web_sm
        Write-Host "Installation complete!" -ForegroundColor Green
    }
    "test" {
        Write-Host "Executing full test suite with coverage..." -ForegroundColor Cyan
        & $VenvPytest --cov=src --cov=api --cov=frontend --cov-report=term-missing
    }
    "test-unit" {
        Write-Host "Executing unit tests..." -ForegroundColor Cyan
        & $VenvPytest -m unit -v
    }
    "test-integration" {
        Write-Host "Executing integration tests..." -ForegroundColor Cyan
        & $VenvPytest -m integration -v
    }
    "lint" {
        Write-Host "Running ruff linter..." -ForegroundColor Cyan
        & $VenvRuff check .
    }
    "format" {
        Write-Host "Running ruff code formatter..." -ForegroundColor Cyan
        & $VenvRuff format .
    }
    "run-api" {
        Write-Host "Starting FastAPI backend on http://127.0.0.1:8000..." -ForegroundColor Cyan
        & $VenvUvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
    }
    "run-ui" {
        Write-Host "Starting Streamlit frontend on http://localhost:8501..." -ForegroundColor Cyan
        & $VenvStreamlit run frontend/app.py --server.port 8501
    }
    "docker-up" {
        Write-Host "Starting Docker Compose services..." -ForegroundColor Cyan
        docker compose up --build -d
    }
    "docker-down" {
        Write-Host "Stopping Docker Compose services..." -ForegroundColor Cyan
        docker compose down
    }
    "clean" {
        Write-Host "Cleaning cache artifacts..." -ForegroundColor Cyan
        Get-ChildItem -Path . -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force
        Get-ChildItem -Path . -Recurse -Filter "*.pyc" | Remove-Item -Force
        if (Test-Path ".pytest_cache") { Remove-Item -Recurse -Force ".pytest_cache" }
        if (Test-Path ".coverage") { Remove-Item -Force ".coverage" }
        Write-Host "Clean complete." -ForegroundColor Green
    }
}
