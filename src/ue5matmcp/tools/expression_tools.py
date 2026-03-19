"""Expression tools: create, delete, and configure material expression nodes."""

from fastmcp import FastMCP

from ue5matmcp.unreal_connection import get_connection
from ue5matmcp import script_builder

mcp = FastMCP("UE5 Expressions")


@mcp.tool()
async def create_expression(asset_path: str, expression_class: str, desc: str, node_pos_x: int = 0, node_pos_y: int = 0) -> str:
    """Create a material expression node. expression_class is the UE class name (e.g., MaterialExpressionAdd, MaterialExpressionConstant3Vector). desc is a unique identifier for later referencing this node."""
    conn = get_connection()
    script = script_builder.create_expression(asset_path, expression_class, desc, node_pos_x, node_pos_y)
    return await conn.execute_and_return(script)


@mcp.tool()
async def delete_expression(asset_path: str, desc: str) -> str:
    """Delete a material expression identified by its desc label."""
    conn = get_connection()
    script = script_builder.delete_expression(asset_path, desc)
    return await conn.execute_and_return(script)


@mcp.tool()
async def delete_all_expressions(asset_path: str) -> str:
    """Delete all expressions from a material. Use with caution."""
    conn = get_connection()
    script = script_builder.delete_all_expressions(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_scalar_value(asset_path: str, desc: str, value: float) -> str:
    """Set the scalar value of a constant expression (e.g., MaterialExpressionConstant)."""
    conn = get_connection()
    script = script_builder.set_scalar_value(asset_path, desc, value)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_vector_value(asset_path: str, desc: str, r: float, g: float, b: float, a: float = 1.0) -> str:
    """Set the color/vector value of a vector expression (e.g., MaterialExpressionConstant3Vector)."""
    conn = get_connection()
    script = script_builder.set_vector_value(asset_path, desc, r, g, b, a)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_texture(asset_path: str, desc: str, texture_path: str) -> str:
    """Assign a texture asset to a texture sample expression."""
    conn = get_connection()
    script = script_builder.set_texture(asset_path, desc, texture_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_parameter_name(asset_path: str, desc: str, parameter_name: str) -> str:
    """Set the parameter name on a parameter expression (ScalarParameter, VectorParameter, etc.)."""
    conn = get_connection()
    script = script_builder.set_parameter_name(asset_path, desc, parameter_name)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_expression_property(asset_path: str, desc: str, property_name: str, property_value: str) -> str:
    """Set any editor property on an expression node. property_value is evaluated as Python (use 'unreal.X' for enums)."""
    conn = get_connection()
    script = script_builder.set_expression_property(asset_path, desc, property_name, property_value)
    return await conn.execute_and_return(script)


@mcp.tool()
async def create_texture_sample(asset_path: str, texture_path: str, desc: str, node_pos_x: int = 0, node_pos_y: int = 0) -> str:
    """Create a TextureSample expression and assign a texture in one step."""
    conn = get_connection()
    script = script_builder.create_texture_sample(asset_path, texture_path, desc, node_pos_x, node_pos_y)
    return await conn.execute_and_return(script)


@mcp.tool()
async def create_scalar_parameter(asset_path: str, parameter_name: str, default_value: float, desc: str, node_pos_x: int = 0, node_pos_y: int = 0) -> str:
    """Create a ScalarParameter expression with a name and default value."""
    conn = get_connection()
    script = script_builder.create_scalar_parameter(asset_path, parameter_name, default_value, desc, node_pos_x, node_pos_y)
    return await conn.execute_and_return(script)


@mcp.tool()
async def create_vector_parameter(asset_path: str, parameter_name: str, r: float, g: float, b: float, a: float, desc: str, node_pos_x: int = 0, node_pos_y: int = 0) -> str:
    """Create a VectorParameter expression with a name and default RGBA color."""
    conn = get_connection()
    script = script_builder.create_vector_parameter(asset_path, parameter_name, r, g, b, a, desc, node_pos_x, node_pos_y)
    return await conn.execute_and_return(script)
