import time
import socket
import threading
import json
import uuid
import logging
from datetime import datetime, timedelta
from collections import defaultdict
from opcua import Client, ua

SERVER_URL = "opc.tcp://10.10.14.104:4840"
NETWORK_PORT = 8888  # Port for receiving commands from inventory system
#Author:aryan Kanada, devisha sengupta, harshil vadalia
# Map uppercase commands to node names
STORE_TAGS = {f"{l}{n}S": f"{l}{n}S" for l in "ABCDE" for n in range(1, 8)}
RETRIEVE_TAGS = {f"{l}{n}": f"{l}{n}" for l in "ABCDE" for n in range(1, 8)}

# Session configuration
SESSION_TIMEOUT = 3600  # 1 hour
CLEANUP_INTERVAL = 600  # 10 minutes (reduced frequency)
MAX_CONCURRENT_SESSIONS = 50

class Session:
    """Represents a client session"""
    def __init__(self, session_id, client_address):
        self.session_id = session_id
        self.client_address = client_address
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        self.command_history = []
        self.authenticated = False
        self.auth_token = None
        self.connection_count = 0
        self.total_commands = 0
        self.failed_commands = 0
        
    def update_activity(self):
        """Update the last activity timestamp"""
        self.last_activity = datetime.now()
        
    def is_expired(self):
        """Check if session has expired"""
        return (datetime.now() - self.last_activity).total_seconds() > SESSION_TIMEOUT
        
    def add_command(self, command, success, response):
        """Add command to history"""
        self.command_history.append({
            'timestamp': datetime.now(),
            'command': command,
            'success': success,
            'response': response
        })
        self.total_commands += 1
        if not success:
            self.failed_commands += 1
        
        # Keep only last 100 commands
        if len(self.command_history) > 100:
            self.command_history.pop(0)
            
    def get_session_info(self):
        """Get session information"""
        return {
            'session_id': self.session_id,
            'client_address': self.client_address,
            'created_at': self.created_at.isoformat(),
            'last_activity': self.last_activity.isoformat(),
            'authenticated': self.authenticated,
            'connection_count': self.connection_count,
            'total_commands': self.total_commands,
            'failed_commands': self.failed_commands,
            'uptime_seconds': (datetime.now() - self.created_at).total_seconds()
        }

class SessionManager:
    """Manages client sessions"""
    def __init__(self):
        self.sessions = {}
        self.client_sessions = defaultdict(list)  # Map client IP to session IDs
        self.lock = threading.Lock()
        self.cleanup_thread = None
        self.start_cleanup_thread()
        
    def start_cleanup_thread(self):
        """Start the session cleanup thread"""
        def cleanup_loop():
            while True:
                time.sleep(CLEANUP_INTERVAL)
                self.cleanup_expired_sessions()
                
        self.cleanup_thread = threading.Thread(target=cleanup_loop, daemon=True)
        self.cleanup_thread.start()
        
    def create_session(self, client_address):
        """Create a new session"""
        with self.lock:
            # Check if we've reached max sessions
            if len(self.sessions) >= MAX_CONCURRENT_SESSIONS:
                # Remove oldest session
                oldest_session_id = min(self.sessions.keys(), 
                                      key=lambda x: self.sessions[x].created_at)
                self.remove_session(oldest_session_id)
            
            session_id = str(uuid.uuid4())
            session = Session(session_id, client_address)
            self.sessions[session_id] = session
            
            client_ip = client_address[0] if isinstance(client_address, tuple) else str(client_address)
            self.client_sessions[client_ip].append(session_id)
            
            # Only log to file, not console
            logging.getLogger(__name__).info(f"Created new session {session_id} for client {client_address}")
            return session
            
    def get_session(self, session_id):
        """Get a session by ID"""
        with self.lock:
            return self.sessions.get(session_id)
            
    def get_or_create_session(self, session_id, client_address):
        """Get existing session or create new one"""
        if session_id and session_id in self.sessions:
            session = self.sessions[session_id]
            if not session.is_expired():
                session.update_activity()
                session.connection_count += 1
                return session
            else:
                self.remove_session(session_id)
        
        return self.create_session(client_address)
        
    def remove_session(self, session_id):
        """Remove a session"""
        with self.lock:
            if session_id in self.sessions:
                session = self.sessions[session_id]
                client_ip = session.client_address[0] if isinstance(session.client_address, tuple) else str(session.client_address)
                
                # Remove from client sessions mapping
                if client_ip in self.client_sessions:
                    self.client_sessions[client_ip] = [
                        sid for sid in self.client_sessions[client_ip] if sid != session_id
                    ]
                    if not self.client_sessions[client_ip]:
                        del self.client_sessions[client_ip]
                
                del self.sessions[session_id]
                logging.info(f"Removed session {session_id}")
                
    def cleanup_expired_sessions(self):
        """Remove expired sessions"""
        with self.lock:
            expired_sessions = [
                session_id for session_id, session in self.sessions.items()
                if session.is_expired()
            ]
            
            for session_id in expired_sessions:
                self.remove_session(session_id)
                
            if expired_sessions:
                logging.info(f"Cleaned up {len(expired_sessions)} expired sessions")
                
    def get_all_sessions_info(self):
        """Get information about all active sessions"""
        with self.lock:
            return {
                'total_sessions': len(self.sessions),
                'sessions': [session.get_session_info() for session in self.sessions.values()]
            }

class ASRSController:
    def __init__(self):
        self.plc_client = None
        self.is_connected = False
        self.command_queue = []
        self.session_manager = SessionManager()
        self.setup_logging()
        
    def setup_logging(self):
        """Setup logging for the ASRS controller"""
        # Create file handler for detailed logging
        file_handler = logging.FileHandler('asrs_network_control.log', encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # Create console handler with minimal logging
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)  # Only show warnings and errors on console
        
        # Create formatter
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Configure root logger
        logging.basicConfig(
            level=logging.INFO,
            handlers=[file_handler, console_handler]
        )
        self.logger = logging.getLogger(__name__)
        
    def connect_plc(self, retry_count=3, retry_delay=5):
        """Connect to the PLC via OPC-UA with retry logic and session management"""
        for attempt in range(retry_count):
            try:
                # Clean up any existing connection first
                if self.plc_client:
                    try:
                        self.plc_client.disconnect()
                        time.sleep(1)  # Give server time to clean up session
                    except:
                        pass
                    self.plc_client = None
                
                self.plc_client = Client(SERVER_URL)
                
                # Set security parameters properly - remove the problematic line
                # self.plc_client.set_security_string("None")  # This was causing the error
                
                self.plc_client.connect()
                self.is_connected = True
                print("[SUCCESS] Connected to PLC")
                return True
                
            except Exception as e:
                error_str = str(e)
                self.is_connected = False
                
                # Handle specific "too many sessions" error
                if "BadTooManySessions" in error_str or "maximum number of sessions" in error_str:
                    if attempt < retry_count - 1:
                        time.sleep(retry_delay * 2)  # Wait longer for session cleanup
                        continue
                
                if attempt < retry_count - 1:
                    time.sleep(retry_delay)
                elif attempt == retry_count - 1:  # Only show error on final attempt
                    print(f"[ERROR] Failed to connect to PLC: {e}")
                    
        return False
    
    def disconnect_plc(self):
        """Disconnect from the PLC with proper cleanup"""
        if self.plc_client:
            try:
                if self.is_connected:
                    self.plc_client.disconnect()
                    # Only log to file
                    logging.getLogger(__name__).info("[SUCCESS] Disconnected from PLC")
                self.is_connected = False
                # Allow some time for the server to process the disconnect
                time.sleep(0.5)
            except Exception as e:
                # Only log errors to file
                logging.getLogger(__name__).error(f"Error disconnecting: {e}")
            finally:
                self.plc_client = None
                
    def ensure_plc_connection(self):
        """Ensure PLC connection is active, reconnect if necessary"""
        if not self.is_connected:
            self.logger.warning("PLC connection lost, attempting to reconnect...")
            return self.connect_plc()
        return True
    
    def pulse_node(self, tag_name, duration=0.1):
        """Send a pulse signal to the PLC node"""
        if not self.is_connected or not self.plc_client:
            raise Exception("PLC not connected")
            
        node = self.plc_client.get_node(f"ns=4;s={tag_name}")
        variant_true = ua.DataValue(ua.Variant(True, ua.VariantType.Boolean))
        variant_false = ua.DataValue(ua.Variant(False, ua.VariantType.Boolean))
        
        node.set_attribute(ua.AttributeIds.Value, variant_true)
        time.sleep(duration)
        node.set_attribute(ua.AttributeIds.Value, variant_false)
    
    def process_command(self, command, session=None):
        """Process a single AS/RS command with session tracking"""
        cmd = command.upper().strip()
        start_time = time.time()
        
        try:
            # Process store commands (with S suffix)
            if cmd in STORE_TAGS:
                tag = STORE_TAGS[cmd]
                action = "Store"
                location = tag[:-1]  # Remove 'S' suffix
                
            # Process retrieve commands (without S suffix)
            elif cmd in RETRIEVE_TAGS:
                tag = RETRIEVE_TAGS[cmd]
                action = "Retrieve"
                location = tag
                
            else:
                raise ValueError(f"Invalid command '{cmd}'. Use A1–E7 or A1S–E7S.")
            
            # Check if PLC is connected
            if not self.is_connected:
                # Offline mode - simulate the operation
                execution_time = time.time() - start_time
                
                result = {
                    "success": False,
                    "action": action,
                    "location": location,
                    "command": cmd,
                    "execution_time": execution_time,
                    "message": f"{action} operation failed - PLC not connected (offline mode)",
                    "offline_mode": True,
                    "timestamp": datetime.now().isoformat()
                }
            else:
                # Online mode - execute the command
                self.pulse_node(tag)
                
                execution_time = time.time() - start_time
                
                result = {
                    "success": True,
                    "action": action,
                    "location": location,
                    "command": cmd,
                    "execution_time": execution_time,
                    "message": f"{action} operation completed at location {location}",
                    "offline_mode": False,
                    "timestamp": datetime.now().isoformat()
                }
            
            # Track command in session if provided
            if session:
                session.add_command(cmd, result["success"], result)
                result["session_id"] = session.session_id
                
            return result
                
        except Exception as e:
            execution_time = time.time() - start_time
            
            result = {
                "success": False,
                "command": cmd,
                "error": str(e),
                "execution_time": execution_time,
                "message": f"Operation failed for command '{cmd}': {e}",
                "offline_mode": not self.is_connected,
                "timestamp": datetime.now().isoformat()
            }
            
            # Track failed command in session if provided
            if session:
                session.add_command(cmd, False, result)
                result["session_id"] = session.session_id
                
            return result
    
    def handle_network_command(self, client_socket, address):
        """Handle incoming network commands with session management"""
        session = None
        try:
            # Set socket timeout - reduced from 30 to 10 seconds for faster response
            client_socket.settimeout(10)
            
            # Receive data from client
            data = client_socket.recv(1024).decode('utf-8')
            if not data:
                return
                
            # Only log received data to file, not console
            logging.getLogger(__name__).info(f"[RECEIVED] Data from {address}: {data}")
            
            try:
                # Try to parse as JSON first
                request = json.loads(data)
                command = request.get('command', '').strip()
                session_id = request.get('session_id')
                auth_token = request.get('auth_token')
                
                # Handle special commands
                if command.lower() == 'session_info':
                    session = self.session_manager.get_session(session_id)
                    if session:
                        response = {
                            "success": True,
                            "session_info": session.get_session_info(),
                            "message": "Session information retrieved"
                        }
                    else:
                        response = {
                            "success": False,
                            "error": "Session not found",
                            "message": "Invalid session ID"
                        }
                    client_socket.send(json.dumps(response).encode('utf-8'))
                    return
                    
                elif command.lower() == 'all_sessions':
                    response = {
                        "success": True,
                        "sessions_info": self.session_manager.get_all_sessions_info(),
                        "message": "All sessions information retrieved"
                    }
                    client_socket.send(json.dumps(response).encode('utf-8'))
                    return
                    
            except json.JSONDecodeError:
                # If not JSON, treat as plain text command
                command = data.strip()
                session_id = None
                auth_token = None
            
            # Get or create session
            session = self.session_manager.get_or_create_session(session_id, address)
            
            # Process the command
            if command:
                result = self.process_command(command, session)
                
                # Add session info to response
                result.update({
                    "session_id": session.session_id,
                    "session_created": session.created_at.isoformat(),
                    "total_commands": session.total_commands
                })
            else:
                result = {
                    "success": False,
                    "error": "No command provided",
                    "message": "Command cannot be empty",
                    "session_id": session.session_id
                }
            
            # Send response back to client
            response = json.dumps(result)
            client_socket.send(response.encode('utf-8'))
            
        except socket.timeout:
            self.logger.warning(f"Client {address} connection timed out")
            error_response = {
                "success": False,
                "error": "Connection timeout",
                "message": "Client connection timed out"
            }
            try:
                client_socket.send(json.dumps(error_response).encode('utf-8'))
            except:
                pass
                
        except Exception as e:
            error_response = {
                "success": False,
                "error": str(e),
                "message": f"Error processing network command: {e}"
            }
            if session:
                error_response["session_id"] = session.session_id
                
            try:
                client_socket.send(json.dumps(error_response).encode('utf-8'))
            except:
                pass
            self.logger.error(f"[ERROR] Error handling network command from {address}: {e}")
        finally:
            try:
                client_socket.close()
            except:
                pass
    
    def start_network_server(self):
        """Start the network server to listen for commands with enhanced session management"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind(('localhost', NETWORK_PORT))
            server_socket.listen(10)  # Increased backlog
            print(f"[NETWORK] Server listening on port {NETWORK_PORT}")
            
            # Start session monitoring thread after a delay to improve startup performance
            def delayed_monitor_start():
                time.sleep(30)  # Wait 30 seconds before starting monitoring
                monitor_thread = threading.Thread(target=self.monitor_sessions, daemon=True)
                monitor_thread.start()
            
            threading.Thread(target=delayed_monitor_start, daemon=True).start()
            
            while True:
                try:
                    client_socket, address = server_socket.accept()
                    
                    # Handle each client in a separate thread
                    client_thread = threading.Thread(
                        target=self.handle_network_command,
                        args=(client_socket, address),
                        name=f"Client-{address[0]}:{address[1]}"
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except socket.error as e:
                    self.logger.error(f"Socket error: {e}")
                    break
                except Exception as e:
                    self.logger.error(f"Unexpected server error: {e}")
                    
        except Exception as e:
            self.logger.error(f"[ERROR] Network server error: {e}")
        finally:
            server_socket.close()
            self.logger.info("Network server stopped")
            
    def monitor_sessions(self):
        """Monitor active sessions and log statistics"""
        while True:
            time.sleep(300)  # Log every 5 minutes instead of every minute
            sessions_info = self.session_manager.get_all_sessions_info()
            
            # Only log to file, not console
            if sessions_info['total_sessions'] > 0:
                logging.getLogger(__name__).info(f"[STATS] Active sessions: {sessions_info['total_sessions']}")
                
                # Log session statistics only if there's significant activity
                total_commands = sum(s['total_commands'] for s in sessions_info['sessions'])
                total_failed = sum(s['failed_commands'] for s in sessions_info['sessions'])
                
                if total_commands > 0:
                    success_rate = ((total_commands - total_failed) / total_commands) * 100
                    logging.getLogger(__name__).info(f"[STATS] Total commands: {total_commands}, Success rate: {success_rate:.1f}%")
    
    def start_interactive_mode(self):
        """Start interactive command mode for manual testing with session tracking"""
        print("\n" + "="*40)
        print("INTERACTIVE MODE")
        print("Commands: A1-E7 (Retrieve) | A1S-E7S (Store)")
        print("Special: 'stats', 'help', 'reconnect', 'exit'")
        
        # Show PLC connection status
        if self.is_connected:
            print("Status: PLC CONNECTED")
        else:
            print("Status: PLC OFFLINE (Simulation)")
            
        print("="*40)
        
        # Create a local session for interactive mode
        interactive_session = self.session_manager.create_session(('localhost', 'interactive'))
        print(f"Session: {interactive_session.session_id[:8]}...")
        
        while True:
            try:
                cmd = input("\nEnter command: ").strip()
                
                # Exit conditions
                if cmd.lower() in ['exit', 'quit', 'q']:
                    print("Exiting interactive mode...")
                    break
                
                if not cmd:
                    continue
                
                # Handle special commands
                if cmd.lower() == 'sessions':
                    sessions_info = self.session_manager.get_all_sessions_info()
                    print(f"\nActive sessions: {sessions_info['total_sessions']}")
                    for session_info in sessions_info['sessions']:
                        print(f"  Session {session_info['session_id'][:8]}... - "
                              f"Commands: {session_info['total_commands']}, "
                              f"Failed: {session_info['failed_commands']}")
                    continue
                    
                elif cmd.lower() == 'session_info':
                    session_info = interactive_session.get_session_info()
                    print(f"\nCurrent session info:")
                    for key, value in session_info.items():
                        print(f"  {key}: {value}")
                    continue
                    
                elif cmd.lower() == 'stats':
                    print(f"\nSystem Statistics:")
                    print(f"  PLC Connected: {self.is_connected}")
                    print(f"  Total Sessions: {len(self.session_manager.sessions)}")
                    sessions_info = self.session_manager.get_all_sessions_info()
                    total_commands = sum(s['total_commands'] for s in sessions_info['sessions'])
                    total_failed = sum(s['failed_commands'] for s in sessions_info['sessions'])
                    if total_commands > 0:
                        success_rate = ((total_commands - total_failed) / total_commands) * 100
                        print(f"  Total Commands: {total_commands}")
                        print(f"  Success Rate: {success_rate:.1f}%")
                    continue
                    
                elif cmd.lower() == 'reconnect':
                    print("Attempting to reconnect to PLC...")
                    if self.connect_plc(retry_count=2, retry_delay=3):
                        print("[SUCCESS] PLC reconnected")
                    else:
                        print("[ERROR] Failed to reconnect to PLC")
                    continue
                    
                elif cmd.lower() == 'help':
                    print(f"\nAvailable Commands:")
                    print(f"  A1-E7: Retrieve operations")
                    print(f"  A1S-E7S: Store operations")
                    print(f"  sessions: Show all active sessions")
                    print(f"  session_info: Show current session details")
                    print(f"  stats: Show system statistics")
                    print(f"  reconnect: Attempt to reconnect to PLC")
                    print(f"  help: Show this help message")
                    print(f"  exit/quit: Exit interactive mode")
                    continue
                    
                # Process ASRS command
                result = self.process_command(cmd, interactive_session)
                
                # Display result
                if result['success']:
                    print(f"[SUCCESS] {result['message']} (Time: {result['execution_time']:.3f}s)")
                else:
                    status = "[OFFLINE]" if result.get('offline_mode', False) else "[ERROR]"
                    print(f"{status} {result['message']}")
                    
            except KeyboardInterrupt:
                print("\n\nStopping interactive mode...")
                break
            except EOFError:
                print("\n\nInput ended, stopping...")
                break
            except Exception as e:
                self.logger.error(f"Interactive mode error: {e}")
                print(f"Error: {e}")
                
        # Clean up interactive session
        self.session_manager.remove_session(interactive_session.session_id)
        print("Interactive session cleaned up.")

def main():
    print("[STARTUP] AS/RS Network Controller")
    
    controller = ASRSController()
    
    try:
        # Connect to PLC with retry logic
        plc_connected = controller.connect_plc(retry_count=3, retry_delay=5)
        
        if plc_connected:
            print("[STATUS] PLC Connected - Online Mode")
        else:
            print("[STATUS] PLC Offline - Simulation Mode")
        
        # Start network server in a separate thread (works in both online and offline mode)
        server_thread = threading.Thread(target=controller.start_network_server, name="NetworkServer")
        server_thread.daemon = True
        server_thread.start()
        
        # Start interactive mode in main thread
        controller.start_interactive_mode()
        
    except KeyboardInterrupt:
        print("\n[SHUTDOWN] Stopping...")
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        return 1
    finally:
        controller.disconnect_plc()
        
    return 0

if __name__ == "__main__":
    main()
