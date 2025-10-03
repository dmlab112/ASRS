# AS/RS Integration System Startup Script
# PowerShell version for Windows

Write-Host "🚀 Starting AS/RS Integration System" -ForegroundColor Green
Write-Host "====================================" -ForegroundColor Green

# Check prerequisites
$pythonExists = Get-Command python -ErrorAction SilentlyContinue
$nodeExists = Get-Command node -ErrorAction SilentlyContinue

if (-not $pythonExists) {
    Write-Host "❌ Python not found. Please install Python to run AS/RS controller." -ForegroundColor Red
    exit 1
}

if (-not $nodeExists) {
    Write-Host "❌ Node.js not found. Please install Node.js to run the backend server." -ForegroundColor Red
    exit 1
}

Write-Host "✅ Prerequisites check passed" -ForegroundColor Green
Write-Host ""

# Global variables for process management
$asrsProcess = $null
$backendProcess = $null

# Cleanup function
function Cleanup {
    Write-Host ""
    Write-Host "🛑 Shutting down services..." -ForegroundColor Yellow
    
    if ($asrsProcess -and !$asrsProcess.HasExited) {
        $asrsProcess.Kill()
        Write-Host "   AS/RS Controller stopped" -ForegroundColor Yellow
    }
    
    if ($backendProcess -and !$backendProcess.HasExited) {
        $backendProcess.Kill()
        Write-Host "   Backend server stopped" -ForegroundColor Yellow
    }
    
    Write-Host "👋 Goodbye!" -ForegroundColor Green
    exit 0
}

# Set up Ctrl+C handler
$null = Register-EngineEvent -SourceIdentifier "PowerShell.Exiting" -Action { Cleanup }

try {
    Write-Host "🐍 Starting AS/RS Network Controller..." -ForegroundColor Cyan
    $asrsProcess = Start-Process python -ArgumentList "asrs_network_control.py" -NoNewWindow -PassThru
    
    # Give AS/RS controller time to start
    Start-Sleep 2
    
    Write-Host "🟢 AS/RS Controller started (PID: $($asrsProcess.Id))" -ForegroundColor Green
    Write-Host ""
    
    Write-Host "🚀 Starting Backend Server..." -ForegroundColor Cyan
    Set-Location backend
    $backendProcess = Start-Process node -ArgumentList "server.js" -NoNewWindow -PassThru
    
    # Give backend time to start
    Start-Sleep 3
    
    Write-Host "🟢 Backend Server started (PID: $($backendProcess.Id))" -ForegroundColor Green
    Write-Host ""
    
    Write-Host "📋 System Status:" -ForegroundColor Cyan
    Write-Host "   AS/RS Controller: Running on port 8888" -ForegroundColor White
    Write-Host "   Backend Server: Running on port 5000" -ForegroundColor White
    Write-Host "   Frontend: Access via http://localhost:5173" -ForegroundColor White
    Write-Host ""
    
    Write-Host "🧪 Testing AS/RS Integration..." -ForegroundColor Cyan
    Write-Host ""
    
    # Test AS/RS connection
    Write-Host "Testing AS/RS connection..." -ForegroundColor Yellow
    Start-Sleep 2
    
    try {
        $testData = @{
            command = "A1"
        } | ConvertTo-Json
        
        $response = Invoke-RestMethod -Uri "http://localhost:5000/api/subcompartments/test-asrs" `
                                    -Method POST `
                                    -Headers @{"Content-Type"="application/json"} `
                                    -Body $testData
        
        Write-Host "✅ AS/RS Test Response:" -ForegroundColor Green
        $response | ConvertTo-Json -Depth 3 | Write-Host
    }
    catch {
        Write-Host "⚠️  AS/RS test failed (this is normal if AS/RS hardware is not connected): $($_.Exception.Message)" -ForegroundColor Yellow
    }
    
    Write-Host ""
    Write-Host "🎯 Integration system is running!" -ForegroundColor Green
    Write-Host ""
    Write-Host "📖 Usage Examples:" -ForegroundColor Cyan
    Write-Host "   Storage Command:" -ForegroundColor White
    Write-Host "     Invoke-RestMethod -Uri 'http://localhost:5000/api/subcompartments/test-asrs' -Method POST -Headers @{'Content-Type'='application/json'} -Body '{\"command\":\"A1S\"}'" -ForegroundColor Gray
    Write-Host ""
    Write-Host "   Retrieval Command:" -ForegroundColor White
    Write-Host "     Invoke-RestMethod -Uri 'http://localhost:5000/api/subcompartments/test-asrs' -Method POST -Headers @{'Content-Type'='application/json'} -Body '{\"command\":\"B2\"}'" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Press Ctrl+C to stop all services" -ForegroundColor Yellow
    
    # Wait for user interrupt
    while ($true) {
        Start-Sleep 1
        
        # Check if processes are still running
        if ($asrsProcess.HasExited) {
            Write-Host "⚠️  AS/RS Controller has stopped unexpectedly" -ForegroundColor Red
        }
        
        if ($backendProcess.HasExited) {
            Write-Host "⚠️  Backend Server has stopped unexpectedly" -ForegroundColor Red
        }
    }
}
catch {
    Write-Host "❌ Error: $($_.Exception.Message)" -ForegroundColor Red
}
finally {
    Cleanup
}
