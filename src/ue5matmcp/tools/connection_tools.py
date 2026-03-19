"""Connection tools: wire expression nodes together and to material outputs."""

from fastmcp import FastMCP

from ue5matmcp.unreal_connection import get_connection
from ue5matmcp import script_builder

mcp = FastMCP("UE5 Connections")


@mcp.tool()
async def connect_expressions(asset_path: str, from_desc: str, from_output_index: int, to_desc: str, to_input_index: int) -> str:
    """Connect one expression's output to another expression's input. Expressions are identified by their desc labels."""
    conn = get_connection()
    script = script_builder.connect_expressions(asset_path, from_desc, from_output_index, to_desc, to_input_index)
    return await conn.execute_and_return(script)


@mcp.tool()
async def connect_to_material_property(asset_path: str, desc: str, material_property: str) -> str:
    """Connect an expression to a material property input (e.g., BaseColor, Roughness, Normal, Metallic, EmissiveColor, Opacity, etc.). Returns available properties on error."""
    conn = get_connection()
    script = script_builder.connect_to_material_property(asset_path, desc, material_property)
    return await conn.execute_and_return(script)


@mcp.tool()
async def disconnect_expression_input(asset_path: str, desc: str, input_index: int) -> str:
    """Disconnect a specific input on an expression node."""
    conn = get_connection()
    script = script_builder.disconnect_expression_input(asset_path, desc, input_index)
    return await conn.execute_and_return(script)
