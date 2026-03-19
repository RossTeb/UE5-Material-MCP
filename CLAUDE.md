# CLAUDE.md — AI Agent Instructions for UE5MatMCP

This file provides instructions for AI agents (Claude, GPT, etc.) that interact with UE5 materials through this MCP server.

## Overview

UE5MatMCP lets you build and modify Unreal Engine 5 material graphs programmatically. You send MCP tool calls; the server translates them into Python scripts executed inside a running UE5 editor via Remote Execution.

## First Steps — Always Do This

1. **Call `test_connection` first.** If UE5 isn't running or the plugin isn't enabled, nothing else will work. The response includes the engine version and project name.
2. **Use `does_asset_exist` before modifying materials** to avoid errors on nonexistent paths.
3. **Call `recompile_material` after making changes** to a material's expression graph so the changes take effect in the editor.
4. **Call `save_material` when you're done** to persist changes to disk.

## Core Concepts

### Asset Paths
All asset paths follow UE5 conventions: `/Game/FolderName/AssetName`. Always include the leading `/`.

### The `desc` Label
Every expression node you create gets a `desc` — a short, unique, human-readable label (e.g., `"base_color"`, `"roughness_mult"`, `"uv_scale"`). This is how you reference that node in all subsequent operations. Choose descriptive names.

### Expression Classes
Expression classes are UE5 C++ class names prefixed with `MaterialExpression`. For example:
- `MaterialExpressionConstant` — a single float value
- `MaterialExpressionConstant3Vector` — an RGB color
- `MaterialExpressionMultiply` — multiplies two inputs
- `MaterialExpressionTextureSample` — samples a texture
- `MaterialExpressionScalarParameter` — an exposed float parameter
- `MaterialExpressionVectorParameter` — an exposed color parameter
- `MaterialExpressionLinearInterpolate` — lerp between two inputs

Call `list_expression_classes` for the full list of 50+ supported types.

### Material Properties (Output Slots)
These are the final output pins on the material node that you connect expressions to:
- `BaseColor` — the surface color (expects RGB)
- `Metallic` — 0 = dielectric, 1 = metal (expects scalar)
- `Roughness` — 0 = mirror, 1 = rough (expects scalar)
- `Normal` — normal map input (expects RGB)
- `EmissiveColor` — glow/emission (expects RGB)
- `Opacity` — for translucent materials (expects scalar)
- `OpacityMask` — for masked materials (expects scalar)
- `Specular`, `Anisotropy`, `Tangent`, `WorldPositionOffset`, `SubsurfaceColor`, `AmbientOcclusion`, `Refraction`, `PixelDepthOffset`, `ShadingModel`

Call `list_material_properties` for the complete list.

### Connection Indices
When connecting expressions:
- `from_output_index`: which output pin on the source node (usually `0`)
- `to_input_index`: which input pin on the target node (usually `0` for A, `1` for B)

Most simple expressions (Constant, Constant3Vector) have a single output at index `0`.
Math nodes (Add, Multiply, Lerp) typically have input `0` = A and input `1` = B.

## Workflow Pattern

Here is the standard workflow for building a material:

```
1. test_connection                              # Verify UE5 is reachable
2. create_material("/Game/Materials/M_MyMat")   # Create the material
3. create_expression(... desc="base_color")     # Create nodes
4. create_expression(... desc="roughness")
5. set_vector_value(... desc="base_color", ...) # Configure values
6. set_scalar_value(... desc="roughness", ...)
7. connect_to_material_property(... "base_color", "BaseColor")  # Wire to outputs
8. connect_to_material_property(... "roughness", "Roughness")
9. recompile_material(...)                      # Apply changes
10. save_material(...)                          # Save to disk
```

## Convenience Tools

Use these instead of the multi-step equivalents when possible:
- `create_texture_sample` — creates a TextureSample AND assigns the texture in one call
- `create_scalar_parameter` — creates a ScalarParameter with name and default value
- `create_vector_parameter` — creates a VectorParameter with name and default RGBA

## Working with Material Instances

Material instances let you override parameters exposed by a parent material without duplicating the graph:

```
1. create_instance("/Game/Materials/MI_Red", "/Game/Materials/M_Base")
2. set_scalar_param("/Game/Materials/MI_Red", "Roughness", 0.3)
3. set_vector_param("/Game/Materials/MI_Red", "Color", 1.0, 0.0, 0.0, 1.0)
```

Use `get_material_info` on an instance to see its parent and available parameters.

## Querying Existing Materials

Before modifying an existing material, inspect it:
- `get_material_info` — blend mode, shading model, class, parent (for instances)
- `get_material_stats` — expression count by type
- `list_expressions` — all nodes with their desc labels and classes
- `get_expression_details` — deep-dive into a single node
- `get_parameter_names` — all exposed parameters
- `get_used_textures` — all texture references

## Blend Modes

Set with `set_blend_mode`. Valid values:
- `Opaque` — default, no transparency
- `Masked` — binary on/off via OpacityMask (needs OpacityMask connection)
- `Translucent` — full alpha transparency (needs Opacity connection)
- `Additive` — adds to the scene (good for particles, holograms)
- `Modulate` — multiplies with the scene
- `AlphaComposite` — pre-multiplied alpha
- `AlphaHoldout` — subtractive alpha

## Shading Models

Set with `set_shading_model`. Valid values:
- `DefaultLit` — standard PBR
- `Unlit` — no lighting, emissive only
- `Subsurface` — wax, skin-like scattering
- `PreintegratedSkin` — optimized skin shading
- `ClearCoat` — car paint, lacquer
- `SubsurfaceProfile` — advanced SSS with profile
- `TwoSidedFoliage` — leaves, grass
- `Hair` — hair strand shading
- `Cloth` — fabric shading
- `Eye` — realistic eye rendering
- `SingleLayerWater` — water surfaces
- `ThinTranslucent` — thin glass, colored shadows

## Error Handling

All tool responses are JSON with a `success` boolean:
- `{"success": true, ...}` — operation succeeded
- `{"success": false, "error": "..."}` — operation failed with reason

Common errors:
- `"Material not found"` — bad asset path or material doesn't exist yet
- `"Expression not found with desc: X"` — no expression has that desc label
- `"Unknown expression class"` — typo in expression class name
- `"Cannot connect to UE5"` — editor not running or plugin not enabled

## Raw Python Execution

For advanced operations not covered by the built-in tools, use `execute_python`:

```python
# Example: List all materials in a folder
execute_python("""
import unreal
assets = unreal.EditorAssetLibrary.list_assets('/Game/Materials')
result = [str(a) for a in assets]
""")
```

The code runs in UE5's Python environment with full access to the `unreal` module. Set a variable named `result` to return a value.

## Tips for Best Results

- **Use unique, descriptive `desc` labels.** This is how you reference nodes — "color_mult" is better than "node1".
- **Build bottom-up.** Create leaf nodes (constants, textures) first, then operations, then connect to material outputs.
- **Recompile after wiring changes.** The material won't update visually until you call `recompile_material`.
- **Check before creating.** Use `does_asset_exist` to avoid errors from duplicate paths.
- **Use parameters for tweakable values.** ScalarParameter and VectorParameter let users adjust values without editing the graph.
- **Layout at the end.** Call `layout_expressions` after building the full graph for a clean node layout.

## Architecture

```
src/ue5matmcp/
├── __init__.py            # Entry point
├── __main__.py            # CLI entry
├── server.py              # FastMCP server, mounts 6 tool sub-servers
├── remote_execution.py    # UDP/TCP protocol client for UE5
├── unreal_connection.py   # Async singleton connection manager
├── script_builder.py      # Generates Python scripts for UE5 execution
└── tools/
    ├── utility_tools.py   # test_connection, list classes, execute_python
    ├── material_tools.py  # create/delete/configure materials
    ├── expression_tools.py # create/delete/configure expression nodes
    ├── connection_tools.py # wire expressions together
    ├── instance_tools.py  # material instance management
    └── query_tools.py     # inspect and query materials
```
