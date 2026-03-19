"""Instance tools: create material instances and get/set parameter overrides."""

from fastmcp import FastMCP

from ue5matmcp.unreal_connection import get_connection
from ue5matmcp import script_builder

mcp = FastMCP("UE5 Instances")


@mcp.tool()
async def create_instance(asset_path: str, parent_path: str) -> str:
    """Create a material instance constant from a parent material. Example: create_instance('/Game/Materials/MI_Red', '/Game/Materials/M_Base')"""
    conn = get_connection()
    script = script_builder.create_instance(asset_path, parent_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_parent(asset_path: str, parent_path: str) -> str:
    """Change the parent of an existing material instance."""
    conn = get_connection()
    script = script_builder.set_instance_parent(asset_path, parent_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_scalar_param(asset_path: str, param_name: str, value: float) -> str:
    """Set a scalar parameter override on a material instance."""
    conn = get_connection()
    script = script_builder.set_instance_scalar_param(asset_path, param_name, value)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_scalar_param(asset_path: str, param_name: str) -> str:
    """Get the current scalar parameter value from a material instance."""
    conn = get_connection()
    script = script_builder.get_instance_scalar_param(asset_path, param_name)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_vector_param(asset_path: str, param_name: str, r: float, g: float, b: float, a: float = 1.0) -> str:
    """Set a vector/color parameter override on a material instance."""
    conn = get_connection()
    script = script_builder.set_instance_vector_param(asset_path, param_name, r, g, b, a)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_vector_param(asset_path: str, param_name: str) -> str:
    """Get the current vector parameter value from a material instance."""
    conn = get_connection()
    script = script_builder.get_instance_vector_param(asset_path, param_name)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_texture_param(asset_path: str, param_name: str, texture_path: str) -> str:
    """Set a texture parameter override on a material instance."""
    conn = get_connection()
    script = script_builder.set_instance_texture_param(asset_path, param_name, texture_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_texture_param(asset_path: str, param_name: str) -> str:
    """Get the current texture parameter value from a material instance."""
    conn = get_connection()
    script = script_builder.get_instance_texture_param(asset_path, param_name)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_static_switch(asset_path: str, param_name: str, value: bool) -> str:
    """Set a static switch parameter on a material instance."""
    conn = get_connection()
    script = script_builder.set_instance_static_switch(asset_path, param_name, value)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_static_switch(asset_path: str, param_name: str) -> str:
    """Get the current static switch parameter value from a material instance."""
    conn = get_connection()
    script = script_builder.get_instance_static_switch(asset_path, param_name)
    return await conn.execute_and_return(script)
