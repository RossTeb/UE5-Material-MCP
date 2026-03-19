"""Material tools: create, delete, duplicate, set properties, save, recompile."""

from fastmcp import FastMCP

from ue5matmcp.unreal_connection import get_connection
from ue5matmcp import script_builder

mcp = FastMCP("UE5 Materials")


@mcp.tool()
async def create_material(asset_path: str) -> str:
    """Create a new empty material at the given asset path. Example: /Game/Materials/M_MyMaterial"""
    conn = get_connection()
    script = script_builder.create_material(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def delete_material(asset_path: str) -> str:
    """Delete a material asset at the given path."""
    conn = get_connection()
    script = script_builder.delete_material(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def duplicate_material(source_path: str, dest_path: str) -> str:
    """Duplicate a material from source_path to dest_path."""
    conn = get_connection()
    script = script_builder.duplicate_material(source_path, dest_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_blend_mode(asset_path: str, blend_mode: str) -> str:
    """Set the blend mode of a material. Valid modes: Opaque, Masked, Translucent, Additive, Modulate, AlphaComposite, AlphaHoldout."""
    conn = get_connection()
    script = script_builder.set_blend_mode(asset_path, blend_mode)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_shading_model(asset_path: str, shading_model: str) -> str:
    """Set the shading model. Valid models: DefaultLit, Unlit, Subsurface, PreintegratedSkin, ClearCoat, SubsurfaceProfile, TwoSidedFoliage, Hair, Cloth, Eye, SingleLayerWater, ThinTranslucent."""
    conn = get_connection()
    script = script_builder.set_shading_model(asset_path, shading_model)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_two_sided(asset_path: str, two_sided: bool) -> str:
    """Enable or disable two-sided rendering on a material."""
    conn = get_connection()
    script = script_builder.set_two_sided(asset_path, two_sided)
    return await conn.execute_and_return(script)


@mcp.tool()
async def set_material_usage(asset_path: str, usage_flag: str, enabled: bool) -> str:
    """Set a material usage flag (e.g., bUsedWithSkeletalMesh, bUsedWithParticleSprites). Returns available flags on error."""
    conn = get_connection()
    script = script_builder.set_material_usage(asset_path, usage_flag, enabled)
    return await conn.execute_and_return(script)


@mcp.tool()
async def save_material(asset_path: str) -> str:
    """Save a material asset to disk."""
    conn = get_connection()
    script = script_builder.save_material(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def recompile_material(asset_path: str) -> str:
    """Recompile a material to apply pending changes."""
    conn = get_connection()
    script = script_builder.recompile_material(asset_path)
    return await conn.execute_and_return(script)


@mcp.tool()
async def layout_expressions(asset_path: str) -> str:
    """Auto-layout all expression nodes in the material graph for better readability."""
    conn = get_connection()
    script = script_builder.layout_expressions(asset_path)
    return await conn.execute_and_return(script)
