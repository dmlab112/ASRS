import subprocess
import socket
from opcua import Client

def check_asrs_health():
    """Comprehensive health check for AS/RS system"""
    
    # 1. Network connectivity
    try:
        result = subprocess.run(['ping', '-n', '1', '10.10.14.104'], 
                              capture_output=True, timeout=5)
        if result.returncode != 0:
            return False, "PLC not reachable via ping"
    except:
        return False, "Network check failed"
    
    # 2. OPC-UA port check
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        result = sock.connect_ex(('10.10.14.104', 4840))
        sock.close()
        if result != 0:
            return False, "OPC-UA port 4840 not accessible"
    except:
        return False, "Port check failed"
    
    # 3. OPC-UA connection test
    try:
        client = Client("opc.tcp://10.10.14.104:4840")
        client.connect()
        client.disconnect()
        return True, "AS/RS system healthy"
    except Exception as e:
        return False, f"OPC-UA connection failed: {e}"

if __name__ == "__main__":
    healthy, message = check_asrs_health()
    print(f"Health Check: {'✅ PASS' if healthy else '❌ FAIL'} - {message}")