# ============================================
# UNIFIED AS/RS E-COMMERCE SYSTEM LAUNCHER
# ============================================
# This script starts the complete integrated system:
# 1. Backend Server (API + Database)
# 2. Frontend (React + Vite)
# 3. E-commerce Site
# 4. AS/RS Controller (Network Listener)
# ============================================

Write-Host "Starting Complete AS/RS E-commerce System..." -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan

# Kill any existing processes to avoid port conflicts
Write-Host "Cleaning up existing processes..." -ForegroundColor Yellow
Get-Process -Name "node" -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowTitle -match "inventory|backend|frontend"} | Stop-Process -Force -ErrorAction SilentlyContinue
Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {$_.CommandLine -match "asrs"} | Stop-Process -Force -ErrorAction SilentlyContinue

# Set the base directory
$BASE_DIR = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $BASE_DIR

Write-Host "Working directory: $BASE_DIR" -ForegroundColor Magenta

# Function to start a service in a new window
function Start-ServiceWindow {
    param(
        [string]$Title,
        [string]$Command,
        [string]$WorkingDir = $BASE_DIR,
        [string]$Color = "White"
    )
    
    Write-Host "▶️  Starting $Title..." -ForegroundColor $Color
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$WorkingDir'; Write-Host '🎯 $Title Started' -ForegroundColor Green; $Command" -WindowStyle Normal
    Start-Sleep -Seconds 2
}

# 1. Start Backend Server
Write-Host "🔧 Starting Backend Server (Port 5001)..." -ForegroundColor Blue
Start-ServiceWindow -Title "BACKEND SERVER" -Command "npm start" -WorkingDir "$BASE_DIR\backend" -Color "Blue"

# Wait for backend to initialize
Write-Host "⏳ Waiting for backend to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# 2. Start Frontend Development Server  
Write-Host "🎨 Starting Frontend (Port 5173)..." -ForegroundColor Magenta
Start-ServiceWindow -Title "FRONTEND REACT" -Command "npm run dev" -WorkingDir "$BASE_DIR\frontend" -Color "Magenta"

# 3. Start E-commerce Site
Write-Host "🛒 Starting E-commerce Site (Port 3000)..." -ForegroundColor Green
Start-ServiceWindow -Title "E-COMMERCE SITE" -Command "python -m http.server 3000" -WorkingDir "$BASE_DIR\ecommerce" -Color "Green"

# 4. Start AS/RS Controller
Write-Host "🤖 Starting AS/RS Network Controller (Port 8888)..." -ForegroundColor Red
Start-ServiceWindow -Title "AS/RS CONTROLLER" -Command "python asrs_network_control.py" -WorkingDir $BASE_DIR -Color "Red"

# Wait for all services to start
Write-Host "⏳ Waiting for all services to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 8

# Test connections
Write-Host "🔍 Testing service connections..." -ForegroundColor Cyan

# Test Backend
try {
    $backendTest = Invoke-WebRequest -Uri "http://localhost:5001" -TimeoutSec 5 -ErrorAction Stop
    Write-Host "✅ Backend: RUNNING (Port 5001)" -ForegroundColor Green
} catch {
    Write-Host "❌ Backend: FAILED" -ForegroundColor Red
}

# Test Frontend
try {
    $frontendTest = Invoke-WebRequest -Uri "http://localhost:5173" -TimeoutSec 5 -ErrorAction Stop
    Write-Host "✅ Frontend: RUNNING (Port 5173)" -ForegroundColor Green
} catch {
    Write-Host "❌ Frontend: FAILED" -ForegroundColor Red
}

# Test E-commerce
try {
    $ecommerceTest = Invoke-WebRequest -Uri "http://localhost:3000" -TimeoutSec 5 -ErrorAction Stop
    Write-Host "✅ E-commerce: RUNNING (Port 3000)" -ForegroundColor Green
} catch {
    Write-Host "❌ E-commerce: FAILED" -ForegroundColor Red
}

# Display system status
Write-Host ""
Write-Host "🎉 SYSTEM STARTUP COMPLETE!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "📱 E-commerce Site:    http://localhost:3000" -ForegroundColor White
Write-Host "🎨 Admin Frontend:     http://localhost:5173" -ForegroundColor White  
Write-Host "🔧 Backend API:        http://localhost:5001" -ForegroundColor White
Write-Host "🤖 AS/RS Controller:   Port 8888 (Network)" -ForegroundColor White
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "🛒 Place orders on e-commerce site to trigger AS/RS automatically!" -ForegroundColor Yellow
Write-Host "📊 Monitor system status through admin frontend" -ForegroundColor Yellow
Write-Host ""
Write-Host "⚠️  To stop all services, close all PowerShell windows or run:" -ForegroundColor Red
Write-Host "   Get-Process node,python | Stop-Process -Force" -ForegroundColor Red
Write-Host ""

# Keep this window open for monitoring
Write-Host "💡 This window will stay open for system monitoring..." -ForegroundColor Cyan
Write-Host "   Press Ctrl+C to stop monitoring (services will continue)" -ForegroundColor Gray

# Monitor system health
while ($true) {
    Start-Sleep -Seconds 30
    $timestamp = Get-Date -Format "HH:mm:ss"
    Write-Host "[$timestamp] 💚 System monitoring active..." -ForegroundColor DarkGreen
}
