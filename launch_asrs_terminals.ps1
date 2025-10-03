# ================================
# ASRS Launch Script (Clean + Reliable)
# ================================

Write-Host "✅ Node.js environment loaded - npm and node commands are ready!"

# --- 1. Launch Ecommerce (Python3 HTTP Server) in a new PowerShell window ---
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'C:\Users\rugnesh\Desktop\ASRSMain\inventory-system\ecommerce'; python3 -m http.server 8000"

# --- 2. Launch Frontend ---
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'C:\Users\rugnesh\Desktop\ASRSMain\inventory-system\frontend'; npm run dev"

# --- 3. Launch PLC Simulator ---
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'C:\Users\rugnesh\Desktop\ASRSMain\inventory-system\plc-simulator'; node server.js"

# --- 4. Launch Backend ---
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'C:\Users\rugnesh\Desktop\ASRSMain\inventory-system\backend'; npm run dev"

# --- 5. Launch asrs_network_control.py in a new terminal ---
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'C:\Users\rugnesh\Desktop\ASRSMain\inventory-system'; python asrs_network_control.py"

# --- 6. Wait a few seconds to let Ecommerce server start ---
Write-Host "⏳ Waiting 8 seconds for Ecommerce server to start..."
Start-Sleep -Seconds 8

# --- 7. Open Edge Browser for Ecommerce only ---
$edgePath = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (Test-Path $edgePath) {
    Start-Process $edgePath "http://localhost:8000/"
} else {
    Write-Host "⚠️ Edge not found, opening default browser..."
    Start-Process "http://localhost:8000/"
}

Write-Host "✅ All services launched. Edge opened at Ecommerce (8000). Other servers running in separate terminals."
