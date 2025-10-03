# AS/RS Integration Documentation

## Overview

This integration connects your physical AS/RS storage system with the inventory management system. When transactions occur in the inventory system (storage, retrieval, orders), the appropriate commands are automatically sent to your AS/RS hardware.

## System Architecture

```
E-commerce Site/Frontend
       ↓ (Orders)
Backend Inventory System
       ↓ (AS/RS Commands)
AS/RS Network Controller (Python)
       ↓ (OPC-UA)
Physical AS/RS Hardware
```

## Command Format

### Storage Commands
- **Format**: `A1S`, `B2S`, `C3S`, etc.
- **Triggered by**: Adding items to inventory compartments
- **Example**: When item is stored in compartment A12, command `A1S` is sent

### Retrieval Commands  
- **Format**: `A1`, `B2`, `C3`, etc.
- **Triggered by**: 
  - Manual retrieval operations
  - Processing customer orders
  - Inventory transfers
- **Example**: When item is retrieved from compartment A12, command `A1` is sent

## Files Created/Modified

### New Files
1. **`asrs_network_control.py`** - Enhanced AS/RS controller with network interface
2. **`backend/services/asrsService.js`** - Service for communicating with AS/RS system
3. **`start_asrs_integration.ps1`** - PowerShell startup script
4. **`test_asrs_integration.ps1`** - Integration test script

### Modified Files
1. **`backend/models/order.js`** - Sends retrieval commands when orders are processed
2. **`backend/models/subCompartment.js`** - Sends commands for storage/retrieval operations
3. **`backend/controllers/subCompartmentController.js`** - Added AS/RS testing endpoint
4. **`backend/routes/subCompartmentRoutes.js`** - Added test route

## Setup Instructions

### Prerequisites
- Python 3.x with `opcua` library: `pip install opcua`
- Node.js and npm
- Your PLC accessible at `opc.tcp://10.10.14.104:4840`

### Starting the System

1. **Start AS/RS Controller** (in one terminal):
   ```bash
   python asrs_network_control.py
   ```

2. **Start Backend Server** (in another terminal):
   ```bash
   cd backend
   npm start
   ```

3. **Or use the automated startup script**:
   ```powershell
   .\start_asrs_integration.ps1
   ```

### Testing the Integration

Run the test script to verify everything is working:
```powershell
.\test_asrs_integration.ps1
```

## API Endpoints

### Test AS/RS Connection
```http
POST /api/subcompartments/test-asrs
Content-Type: application/json

{
  "command": "A1S"
}
```

### Add Product (Triggers Storage Command)
```http
POST /api/subcompartments/operations/add-product
Content-Type: application/json

{
  "boxId": "A1",
  "subId": "2",
  "itemId": "123"
}
```

### Retrieve Product (Triggers Retrieval Command)
```http
POST /api/subcompartments/operations/retrieve-product
Content-Type: application/json

{
  "itemId": "123",
  "quantity": 1
}
```

### Create Order (Triggers Retrieval Commands)
```http
POST /api/orders
Content-Type: application/json

{
  "customer_name": "John Doe",
  "customer_email": "john@example.com",
  "customer_phone": "123-456-7890",
  "shipping_address": "123 Main St",
  "items": [
    {
      "item_id": "123",
      "quantity": 2,
      "price": 10.00
    }
  ]
}
```

## Integration Flow Examples

### Example 1: Customer Places Order
1. Customer orders 2 items from the e-commerce site
2. Backend finds items in compartments A12, A13, B21
3. System extracts box IDs: A1, A1, B2
4. AS/RS commands sent: `A1`, `B2` (unique boxes only)
5. Physical AS/RS retrieves items from boxes A1 and B2
6. Order marked as processed

### Example 2: Restocking Inventory
1. Administrator adds new item to compartment C25
2. System extracts box ID: C2
3. AS/RS command sent: `C2S`
4. Physical AS/RS stores item in box C2
5. Inventory updated in database

## Box ID Extraction Logic

The system automatically extracts box IDs from subcompartment places:
- `A12` → Box `A1`
- `B34` → Box `B3`  
- `E67` → Box `E6`

This maps subcompartments to their parent boxes for AS/RS commands.

## Error Handling

### AS/RS System Offline
- Database transactions continue normally
- AS/RS commands fail gracefully
- Error logged but doesn't block inventory operations
- Manual AS/RS commands can be sent later

### Invalid Commands
- System validates command format (A1-E7, with/without S)
- Invalid commands are rejected with error messages
- Database rollback prevents inconsistent state

### Network Timeouts
- 5-second timeout for AS/RS communication
- Automatic retry logic for failed commands
- Status tracking for AS/RS operations

## Monitoring and Logs

### AS/RS Controller Logs
```
📨 Received command from ('127.0.0.1', 12345): A1S
✓ Store operation executed at location A1 (command: A1S)
```

### Backend Service Logs
```
🤖 Sending AS/RS storage command for box: A1S
✓ AS/RS storage successful for box A1
🤖 Sending AS/RS retrieval commands for boxes: A1, B2
```

## Configuration

### Network Settings
- **Port**: 8888 (configurable in `asrs_network_control.py`)
- **Host**: localhost (can be changed for remote AS/RS controllers)
- **Timeout**: 5 seconds (configurable in `asrsService.js`)

### PLC Connection
- **URL**: `opc.tcp://10.10.14.104:4840` (configurable in AS/RS controller)
- **Node Format**: `ns=4;s={tag_name}`
- **Pulse Duration**: 0.1 seconds

## Troubleshooting

### Common Issues

1. **AS/RS Controller Not Starting**
   - Check if port 8888 is available
   - Verify Python and opcua library are installed
   - Check PLC connection settings

2. **Backend Can't Connect to AS/RS**
   - Ensure AS/RS controller is running
   - Check firewall settings for port 8888
   - Verify localhost connectivity

3. **PLC Connection Failed**
   - Check PLC IP address (10.10.14.104)
   - Verify network connectivity to PLC
   - Ensure OPC-UA server is running on PLC

4. **Commands Not Being Sent**
   - Check if inventory operations complete successfully
   - Verify box ID extraction logic
   - Check AS/RS service logs for errors

### Debug Commands

Test individual components:

```powershell
# Test AS/RS controller directly
python -c "import socket; s=socket.socket(); s.connect(('localhost',8888)); s.send(b'{\"command\":\"A1\"}'); print(s.recv(1024)); s.close()"

# Test backend connectivity
Invoke-RestMethod -Uri "http://localhost:5000/api/subcompartments/test-asrs" -Method POST -Headers @{"Content-Type"="application/json"} -Body '{"command":"A1"}'
```

## Future Enhancements

1. **Queue Management**: Add command queuing for high-volume operations
2. **Status Feedback**: Real-time status updates from AS/RS hardware  
3. **Error Recovery**: Automatic retry mechanisms for failed commands
4. **Performance Monitoring**: Metrics and analytics for AS/RS operations
5. **Multiple AS/RS Systems**: Support for multiple AS/RS controllers

## Support

For issues or questions:
1. Check logs in AS/RS controller and backend service
2. Run the test script to verify component status
3. Review error messages for specific failure points
4. Ensure all prerequisites are properly installed
