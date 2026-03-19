"""
UE5 Remote Execution protocol client.

Implements the UDP multicast discovery and TCP command execution protocol
used by UE5's built-in Python Remote Execution plugin.

Messages are plain JSON sent over UDP (multicast) and TCP (commands).
The client opens a TCP server and tells UE5 where to connect.
"""

import socket
import uuid
import json
import time

# Protocol constants
UE_MAGIC = "ue_py"
PROTOCOL_VERSION = 1

# Command modes
MODE_EXEC_FILE = "ExecuteFile"
MODE_EXEC_STATEMENT = "ExecuteStatement"
MODE_EVAL_STATEMENT = "EvaluateStatement"

# Default network settings
DEFAULT_MULTICAST_GROUP = "239.0.0.1"
DEFAULT_MULTICAST_PORT = 6766
DEFAULT_MULTICAST_BIND_ADDRESS = "127.0.0.1"
DEFAULT_MULTICAST_TTL = 0  # Local machine only

# Buffer size
BUFFER_SIZE = 2_097_152


class RemoteExecution:
    """Client for UE5's Python Remote Execution protocol."""

    def __init__(
        self,
        multicast_group: str = DEFAULT_MULTICAST_GROUP,
        multicast_port: int = DEFAULT_MULTICAST_PORT,
        multicast_bind_address: str = DEFAULT_MULTICAST_BIND_ADDRESS,
        multicast_ttl: int = DEFAULT_MULTICAST_TTL,
    ):
        self.multicast_group = multicast_group
        self.multicast_port = multicast_port
        self.multicast_bind_address = multicast_bind_address
        self.multicast_ttl = multicast_ttl

        self._node_id = str(uuid.uuid4())
        self._unreal_node_id: str | None = None
        self._cmd_socket: socket.socket | None = None
        self._cmd_connection: socket.socket | None = None
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    def _create_multicast_socket(self, timeout: float = 2.0) -> socket.socket:
        """Create a UDP multicast socket for discovery and signaling."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.settimeout(timeout)

        # Set multicast TTL
        sock.setsockopt(
            socket.IPPROTO_IP,
            socket.IP_MULTICAST_TTL,
            self.multicast_ttl,
        )

        # Bind to multicast port
        sock.bind((self.multicast_bind_address, self.multicast_port))

        # Join multicast group
        mreq = socket.inet_aton(self.multicast_group) + socket.inet_aton(self.multicast_bind_address)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

        return sock

    def _send_multicast(self, sock: socket.socket, msg: dict):
        """Send a JSON message via UDP multicast."""
        data = json.dumps(msg).encode("utf-8")
        sock.sendto(data, (self.multicast_group, self.multicast_port))

    def _recv_multicast(self, sock: socket.socket, ignore_type: str | None = None) -> dict | None:
        """Receive a JSON message from multicast, ignoring our own messages."""
        while True:
            try:
                data, addr = sock.recvfrom(BUFFER_SIZE)
                msg = json.loads(data.decode("utf-8"))
                # Skip our own messages
                if msg.get("source") == self._node_id:
                    continue
                if ignore_type and msg.get("type") == ignore_type:
                    continue
                return msg
            except socket.timeout:
                return None
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue

    def discover_nodes(self, timeout: float = 2.0) -> list[dict]:
        """Discover UE5 instances via UDP multicast ping."""
        nodes = []
        try:
            sock = self._create_multicast_socket(timeout=timeout)

            # Send ping
            ping_msg = {
                "version": PROTOCOL_VERSION,
                "magic": UE_MAGIC,
                "source": self._node_id,
                "type": "ping",
            }
            self._send_multicast(sock, ping_msg)

            # Collect pong responses
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                sock.settimeout(remaining)
                msg = self._recv_multicast(sock)
                if msg is None:
                    break
                if msg.get("type") == "pong":
                    nodes.append(msg)

            sock.close()
        except (socket.error, OSError):
            pass

        return nodes

    def open_connection(self, timeout: float = 5.0) -> bool:
        """
        Open a command connection to UE5.

        1. Ping to discover UE5 node
        2. Open a local TCP server
        3. Send open_connection via multicast telling UE5 our TCP address
        4. Wait for UE5 to connect to us
        """
        if self._connected:
            return True

        try:
            # Step 1: Discover UE5
            nodes = self.discover_nodes(timeout=timeout)
            if not nodes:
                return False

            node = nodes[0]
            self._unreal_node_id = node.get("source")

            # Step 2: Open local TCP server on a random port
            cmd_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            cmd_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            cmd_sock.bind(("127.0.0.1", 0))
            cmd_sock.listen(1)
            cmd_sock.settimeout(timeout)
            cmd_ip, cmd_port = cmd_sock.getsockname()

            # Step 3: Send open_connection via multicast
            mcast_sock = self._create_multicast_socket(timeout=timeout)
            open_msg = {
                "type": "open_connection",
                "version": PROTOCOL_VERSION,
                "magic": UE_MAGIC,
                "source": self._node_id,
                "dest": self._unreal_node_id,
                "data": {
                    "command_ip": cmd_ip,
                    "command_port": cmd_port,
                },
            }
            self._send_multicast(mcast_sock, open_msg)
            mcast_sock.close()

            # Step 4: Wait for UE5 to connect to our TCP server
            self._cmd_socket = cmd_sock
            self._cmd_connection, _ = cmd_sock.accept()
            self._cmd_connection.settimeout(0.5)
            self._connected = True
            return True

        except (socket.error, OSError):
            self._cleanup()
            return False

    def close_connection(self):
        """Close the command connection to UE5."""
        if self._connected and self._unreal_node_id:
            try:
                mcast_sock = self._create_multicast_socket(timeout=2.0)
                close_msg = {
                    "type": "close_connection",
                    "version": PROTOCOL_VERSION,
                    "magic": UE_MAGIC,
                    "dest": self._unreal_node_id,
                    "source": self._node_id,
                }
                self._send_multicast(mcast_sock, close_msg)
                mcast_sock.close()
            except (socket.error, OSError):
                pass

        self._cleanup()

    def _cleanup(self):
        """Clean up sockets."""
        if self._cmd_connection:
            try:
                self._cmd_connection.close()
            except (socket.error, OSError):
                pass
            self._cmd_connection = None
        if self._cmd_socket:
            try:
                self._cmd_socket.close()
            except (socket.error, OSError):
                pass
            self._cmd_socket = None
        self._connected = False
        self._unreal_node_id = None

    def run_command(
        self,
        command: str,
        mode: str = MODE_EXEC_STATEMENT,
        timeout: float = 30.0,
        unattended: bool = True,
    ) -> dict:
        """
        Execute a Python command in UE5.

        Returns:
            dict with 'success' (bool), 'output' (str), and 'result' (str) keys
        """
        if not self._connected or not self._cmd_connection:
            raise ConnectionError("Not connected to UE5. Call open_connection() first.")

        cmd_msg = {
            "type": "command",
            "version": PROTOCOL_VERSION,
            "magic": UE_MAGIC,
            "source": self._node_id,
            "dest": self._unreal_node_id,
            "data": {
                "command": command,
                "unattended": unattended,
                "exec_mode": mode,
            },
        }

        try:
            data = json.dumps(cmd_msg).encode("utf-8")
            self._cmd_connection.sendall(data)

            # Receive response
            self._cmd_connection.settimeout(timeout)
            response_data = b""
            while True:
                try:
                    chunk = self._cmd_connection.recv(BUFFER_SIZE)
                    if not chunk:
                        break
                    response_data += chunk
                    # Try to parse as JSON
                    try:
                        result = json.loads(response_data.decode("utf-8"))
                        # Successfully parsed
                        result_data = result.get("data", {})
                        return {
                            "success": result_data.get("success", False),
                            "output": result_data.get("output", ""),
                            "result": result_data.get("result", ""),
                        }
                    except json.JSONDecodeError:
                        # Need more data
                        continue
                except socket.timeout:
                    break

        except (socket.error, OSError) as e:
            self._connected = False
            raise ConnectionError(f"Connection lost: {e}")

        return {
            "success": False,
            "output": "",
            "result": "No response from UE5",
        }
