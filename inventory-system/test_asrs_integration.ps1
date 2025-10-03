# AS/RS Integration Test Script

Write-Host "🧪 AS/RS Integration Test Suite" -ForegroundColor Green
Write-Host "===============================" -ForegroundColor Green
Write-Host ""

$baseUrl = "http://localhost:5000/api"

function Test-ASRSCommand {
    param([string]$command, [string]$description)
    
    Write-Host "Testing: $description" -ForegroundColor Cyan
    Write-Host "Command: $command" -ForegroundColor Gray
    
    try {
        $testData = @{ command = $command } | ConvertTo-Json
        $response = Invoke-RestMethod -Uri "$baseUrl/subcompartments/test-asrs" `
                                    -Method POST `
                                    -Headers @{"Content-Type"="application/json"} `
                                    -Body $testData `
                                    -TimeoutSec 10
        
        if ($response.success) {
            Write-Host "✅ SUCCESS" -ForegroundColor Green
            Write-Host "Response: $($response.data.asrs_response.message)" -ForegroundColor White
        } else {
            Write-Host "❌ FAILED" -ForegroundColor Red
            Write-Host "Error: $($response.error)" -ForegroundColor Red
        }
    }
    catch {
        Write-Host "🔌 CONNECTION ERROR" -ForegroundColor Yellow
        Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Gray
        Write-Host "This is expected if AS/RS hardware is not connected" -ForegroundColor Yellow
    }
    
    Write-Host ""
}

function Test-InventoryOperations {
    Write-Host "🏪 Testing Inventory Operations with AS/RS Integration" -ForegroundColor Magenta
    Write-Host ""
    
    # Test adding product (storage)
    Write-Host "Testing: Add Product to Storage" -ForegroundColor Cyan
    try {
        $addData = @{
            boxId = "A1"
            subId = "1"
            itemId = "1"
        } | ConvertTo-Json
        
        $response = Invoke-RestMethod -Uri "$baseUrl/subcompartments/operations/add-product" `
                                    -Method POST `
                                    -Headers @{"Content-Type"="application/json"} `
                                    -Body $addData `
                                    -TimeoutSec 15
        
        if ($response.success) {
            Write-Host "✅ Storage operation completed" -ForegroundColor Green
            Write-Host "AS/RS Status: $($response.data.asrs_status)" -ForegroundColor White
            if ($response.data.asrs_message) {
                Write-Host "AS/RS Response: $($response.data.asrs_message)" -ForegroundColor White
            }
        } else {
            Write-Host "❌ Storage operation failed: $($response.error)" -ForegroundColor Red
        }
    }
    catch {
        Write-Host "🔌 Storage operation error: $($_.Exception.Message)" -ForegroundColor Yellow
    }
    
    Write-Host ""
    
    # Test retrieving product
    Write-Host "Testing: Retrieve Product from Storage" -ForegroundColor Cyan
    try {
        $retrieveData = @{
            itemId = "1"
            quantity = 1
        } | ConvertTo-Json
        
        $response = Invoke-RestMethod -Uri "$baseUrl/subcompartments/operations/retrieve-product" `
                                    -Method POST `
                                    -Headers @{"Content-Type"="application/json"} `
                                    -Body $retrieveData `
                                    -TimeoutSec 15
        
        if ($response.success) {
            Write-Host "✅ Retrieval operation completed" -ForegroundColor Green
            Write-Host "Locations retrieved: $($response.data.quantity)" -ForegroundColor White
            if ($response.data.asrs_results) {
                Write-Host "AS/RS Commands sent: $($response.data.asrs_results.Count)" -ForegroundColor White
            }
        } else {
            Write-Host "❌ Retrieval operation failed: $($response.error)" -ForegroundColor Red
        }
    }
    catch {
        Write-Host "🔌 Retrieval operation error: $($_.Exception.Message)" -ForegroundColor Yellow
    }
    
    Write-Host ""
}

# Run tests
Write-Host "🔍 Checking server availability..." -ForegroundColor Yellow
try {
    $healthCheck = Invoke-RestMethod -Uri "$baseUrl/subcompartments" -Method GET -TimeoutSec 5
    Write-Host "✅ Backend server is running" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "❌ Backend server is not available" -ForegroundColor Red
    Write-Host "Please start the backend server first using: npm start" -ForegroundColor Yellow
    exit 1
}

# Test basic AS/RS commands
Write-Host "🤖 Testing Basic AS/RS Commands" -ForegroundColor Magenta
Test-ASRSCommand "A1" "Retrieve from A1"
Test-ASRSCommand "A1S" "Store to A1"
Test-ASRSCommand "B2" "Retrieve from B2"
Test-ASRSCommand "C3S" "Store to C3"

# Test inventory operations
Test-InventoryOperations

Write-Host "🎯 Test Summary:" -ForegroundColor Green
Write-Host "   - AS/RS commands are being sent to the controller" -ForegroundColor White
Write-Host "   - Inventory operations integrate with AS/RS system" -ForegroundColor White
Write-Host "   - If you see connection errors, ensure:" -ForegroundColor Yellow
Write-Host "     1. AS/RS network controller is running (python asrs_network_control.py)" -ForegroundColor Gray
Write-Host "     2. PLC is connected and accessible" -ForegroundColor Gray
Write-Host "     3. Network port 8888 is available" -ForegroundColor Gray
Write-Host ""
