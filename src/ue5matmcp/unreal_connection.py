"""
Async connection manager for UE5 Remote Execution.

Provides a singleton connection with auto-reconnect and
asyncio-safe command execution.
"""

import asyncio
import json
from functools import partial

from ue5matmcp.remote_execution import RemoteExecution, MODE_EXEC_FILE


class UnrealConnection:
    """Singleton async wrapper around RemoteExecution."""

    _instance: "UnrealConnection | None" = None
    _lock: asyncio.Lock | None = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._remote = RemoteExecution()
            cls._instance._initialized = False
        return cls._instance

    async def _ensure_lock(self):
        if self._lock is None:
            self._lock = asyncio.Lock()

    async def connect(self, timeout: float = 5.0) -> bool:
        """Connect to UE5, auto-reconnecting if needed."""
        await self._ensure_lock()
        async with self._lock:
            if self._remote.is_connected:
                return True
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None, partial(self._remote.open_connection, timeout=timeout)
            )

    async def disconnect(self):
        """Disconnect from UE5."""
        await self._ensure_lock()
        async with self._lock:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._remote.close_connection)

    async def execute(self, script: str, timeout: float = 30.0) -> dict:
        """
        Execute a Python script in UE5 and return the result.

        The script is expected to print a JSON object as its last output.
        Returns the parsed JSON dict, or an error dict on failure.
        """
        await self._ensure_lock()
        async with self._lock:
            # Auto-reconnect
            if not self._remote.is_connected:
                loop = asyncio.get_event_loop()
                connected = await loop.run_in_executor(
                    None, partial(self._remote.open_connection, timeout=5.0)
                )
                if not connected:
                    return {
                        "success": False,
                        "error": "Cannot connect to UE5. Ensure the editor is running with Python Remote Execution enabled.",
                    }

            loop = asyncio.get_event_loop()
            try:
                result = await loop.run_in_executor(
                    None,
                    partial(
                        self._remote.run_command,
                        command=script,
                        mode=MODE_EXEC_FILE,
                        timeout=timeout,
                    ),
                )
            except ConnectionError as e:
                return {"success": False, "error": str(e)}

        # Parse JSON from output
        output = result.get("output", "")
        if result.get("success", False):
            return _parse_output(output)
        else:
            return {
                "success": False,
                "error": output or result.get("result", "Unknown error"),
            }

    async def execute_and_return(self, script: str, timeout: float = 30.0) -> str:
        """Execute script and return formatted string result for MCP tool responses."""
        result = await self.execute(script, timeout=timeout)
        return json.dumps(result, indent=2)


def _parse_output(output) -> dict:
    """Extract the last JSON object from script output.

    Output may be a string or a list of dicts (UE5 format: [{"type": "Info", "output": "..."}]).
    """
    # If output is a list of dicts, extract the output strings
    if isinstance(output, list):
        text_lines = []
        for entry in output:
            if isinstance(entry, dict):
                text_lines.append(entry.get("output", "").strip())
            else:
                text_lines.append(str(entry).strip())
        output = "\n".join(text_lines)

    if not isinstance(output, str) or not output.strip():
        return {"success": True, "output": str(output)}

    lines = output.strip().split("\n")
    # Walk backwards to find the last JSON line
    for line in reversed(lines):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    # No JSON found — return raw output
    return {"success": True, "output": output}


def get_connection() -> UnrealConnection:
    """Get the singleton UnrealConnection instance."""
    return UnrealConnection()
