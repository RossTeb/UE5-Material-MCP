"""Query tools: inspect materials, list expressions, get stats and parameters."""

from fastmcp import FastMCP

from ue5matmcp.unreal_connection import get_connection
from ue5matmcp import script_builder

mcp = FastMCP("UE5 Queries")


@mcp.tool()
async def list_expressions(asset_path: str) -> str:
    """List all expressions in a material with their class, desc, and name."""
    conn = get_connection()
    script = script_builder.list_expressions(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_expression_details(asset_path: str, desc: str) -> str:
    """Get detailed info about a specific expression node (class, position, properties)."""
    conn = get_connection()
    script = script_builder.get_expression_details(asset_path, desc)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_expression_inputs(asset_path: str, desc: str) -> str:
    """Get input connection info for an expression node."""
    conn = get_connection()
    script = script_builder.get_expression_inputs(asset_path, desc)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_material_stats(asset_path: str) -> str:
    """Get material statistics: expression count by type, blend mode, shading model."""
    conn = get_connection()
    script = script_builder.get_material_stats(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_used_textures(asset_path: str) -> str:
    """List all textures referenced by expressions in a material."""
    conn = get_connection()
    script = script_builder.get_used_textures(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_parameter_names(asset_path: str) -> str:
    """List all parameter expressions (scalar, vector, texture, static switch) and their names."""
    conn = get_connection()
    script = script_builder.get_parameter_names(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def get_material_info(asset_path: str) -> str:
    """Get general info about a material or material instance (class, blend mode, shading model, parent, expression count)."""
    conn = get_connection()
    script = script_builder.get_material_info(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def does_asset_exist(asset_path: str) -> str:
    """Check if an asset exists at the given path."""
    conn = get_connection()
    script = script_builder.does_asset_exist(asset_path)
    return await conn.execute_and_return(script)
