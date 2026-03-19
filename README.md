# UE5MatMCP

An [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) server that gives AI assistants the ability to programmatically build and manipulate **Unreal Engine 5 material graphs** through UE5's built-in Python Remote Execution plugin.

## What It Does

UE5MatMCP bridges AI assistants (Claude, GPT, etc.) and the Unreal Engine 5 Material Editor. Instead of manually placing nodes and wiring them in the editor, you describe what you want in natural language and the AI constructs the material graph for you — creating expressions, setting values, wiring connections, and configuring material properties.

**Example prompt:**
> "Create a material at /Game/Materials/M_Brick with a tiling brick texture on BaseColor, roughness set to 0.8, and normal map connected."

The AI will execute a sequence of MCP tool calls to build that material graph in your running UE5 editor.

## Prerequisites

- **Unreal Engine 5** (5.1+) with the editor running
- **Python Remote Execution plugin** enabled in UE5 (Edit > Plugins > search "Python" > enable "Python Editor Script Plugin" and "Remote Execution")
- **Python 3.10+** on your system
- **[uv](https://docs.astral.sh/uv/)** (recommended) or pip

## Installation

### With uv (recommended)

```bash
# Clone the repository
git clone https://github.com/RossTeb/UE5MatMCP.git
cd UE5MatMCP

# Install dependencies
uv sync
```

### With pip

```bash
git clone https://github.com/RossTeb/UE5MatMCP.git
cd UE5MatMCP
pip install -e .
```

## UE5 Setup

1. Open your UE5 project
2. Go to **Edit > Plugins**
3. Search for **"Python"** and enable:
   - **Python Editor Script Plugin**
4. Search for **"Remote"** and enable:
   - **Python Remote Execution** (under Scripting)
5. Restart the editor if prompted
6. Go to **Edit > Project Settings > Plugins > Python Remote Execution** and verify:
   - **Enable Remote Execution** is checked
   - **Multicast Group Endpoint** is `239.0.0.1:6766` (default)
   - **Multicast Bind Address** is `127.0.0.1` (default)

## Connecting to Your MCP Client

### Claude Desktop

Add to your Claude Desktop config (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "ue5matmcp": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/UE5MatMCP", "ue5matmcp"]
    }
  }
}
```

### Claude Code

Add the `.mcp.json` file to your project root (included in this repo):

```json
{
  "mcpServers": {
    "ue5matmcp": {
      "command": "uv",
      "args": ["run", "ue5matmcp"]
    }
  }
}
```

Or run directly:

```bash
uv run ue5matmcp
```

### Other MCP Clients

UE5MatMCP uses the standard **stdio** transport. Any MCP-compatible client can launch it as a subprocess with `uv run ue5matmcp`.

## Tool Reference

UE5MatMCP exposes **40+ tools** organized into 6 categories. Every expression node is identified by a `desc` label — a short, unique string you assign when creating it.

### Utility Tools

| Tool | Description |
|------|-------------|
| `test_connection` | Verify UE5 is reachable. Returns engine version and project name. **Always call this first.** |
| `list_expression_classes` | List all 50+ supported material expression class names |
| `list_material_properties` | List all connectable material property slots (BaseColor, Roughness, etc.) |
| `execute_python` | Run arbitrary Python in UE5's editor environment |

### Material Tools

| Tool | Description |
|------|-------------|
| `create_material(asset_path)` | Create a new empty material |
| `delete_material(asset_path)` | Delete a material asset |
| `duplicate_material(source, dest)` | Duplicate a material |
| `set_blend_mode(asset_path, mode)` | Set blend mode: `Opaque`, `Masked`, `Translucent`, `Additive`, `Modulate`, `AlphaComposite`, `AlphaHoldout` |
| `set_shading_model(asset_path, model)` | Set shading model: `DefaultLit`, `Unlit`, `Subsurface`, `ClearCoat`, `Hair`, `Cloth`, `Eye`, etc. |
| `set_two_sided(asset_path, bool)` | Enable/disable two-sided rendering |
| `set_material_usage(asset_path, flag, bool)` | Set usage flags (`bUsedWithSkeletalMesh`, `bUsedWithParticleSprites`, etc.) |
| `save_material(asset_path)` | Save material to disk |
| `recompile_material(asset_path)` | Recompile material to apply changes |
| `layout_expressions(asset_path)` | Auto-layout expression nodes in the graph |

### Expression Tools

| Tool | Description |
|------|-------------|
| `create_expression(asset_path, class, desc)` | Create any expression node by class name |
| `delete_expression(asset_path, desc)` | Delete an expression by its desc label |
| `delete_all_expressions(asset_path)` | Delete all expressions from a material |
| `set_scalar_value(asset_path, desc, value)` | Set a constant's scalar value |
| `set_vector_value(asset_path, desc, r, g, b, a)` | Set a constant's color/vector value |
| `set_texture(asset_path, desc, texture_path)` | Assign a texture to a texture sample |
| `set_parameter_name(asset_path, desc, name)` | Set the parameter name on a parameter node |
| `set_expression_property(asset_path, desc, prop, val)` | Set any editor property on a node |
| `create_texture_sample(asset_path, texture, desc)` | Create a TextureSample with texture in one step |
| `create_scalar_parameter(asset_path, name, default, desc)` | Create a ScalarParameter with defaults |
| `create_vector_parameter(asset_path, name, r, g, b, a, desc)` | Create a VectorParameter with defaults |

### Connection Tools

| Tool | Description |
|------|-------------|
| `connect_expressions(asset_path, from_desc, from_idx, to_desc, to_idx)` | Wire one expression's output to another's input |
| `connect_to_material_property(asset_path, desc, property)` | Connect an expression to a material output slot |
| `disconnect_expression_input(asset_path, desc, input_idx)` | Disconnect an input |

### Instance Tools

| Tool | Description |
|------|-------------|
| `create_instance(asset_path, parent_path)` | Create a material instance from a parent |
| `set_parent(asset_path, parent_path)` | Change an instance's parent material |
| `set_scalar_param(asset_path, name, value)` | Override a scalar parameter |
| `get_scalar_param(asset_path, name)` | Read a scalar parameter value |
| `set_vector_param(asset_path, name, r, g, b, a)` | Override a vector/color parameter |
| `get_vector_param(asset_path, name)` | Read a vector parameter value |
| `set_texture_param(asset_path, name, texture_path)` | Override a texture parameter |
| `get_texture_param(asset_path, name)` | Read a texture parameter value |
| `set_static_switch(asset_path, name, bool)` | Override a static switch parameter |
| `get_static_switch(asset_path, name)` | Read a static switch parameter value |

### Query Tools

| Tool | Description |
|------|-------------|
| `list_expressions(asset_path)` | List all expressions with class, desc, and name |
| `get_expression_details(asset_path, desc)` | Get detailed info about a specific node |
| `get_expression_inputs(asset_path, desc)` | Get input connection info for a node |
| `get_material_stats(asset_path)` | Get expression counts, blend mode, shading model |
| `get_used_textures(asset_path)` | List all referenced textures |
| `get_parameter_names(asset_path)` | List all parameter expressions and their names |
| `get_material_info(asset_path)` | Get general material/instance info |
| `does_asset_exist(asset_path)` | Check if an asset exists |

## How It Works

```
AI Assistant  <-->  MCP Protocol (stdio)  <-->  UE5MatMCP Server
                                                     |
                                                     | Python scripts generated
                                                     | by script_builder.py
                                                     v
                                              UDP Multicast (discovery)
                                              TCP (command execution)
                                                     |
                                                     v
                                              UE5 Editor (Python Remote Execution plugin)
```

1. The AI assistant sends MCP tool calls over stdio
2. UE5MatMCP generates self-contained Python scripts for each operation
3. Scripts are sent to UE5 via the Remote Execution protocol (UDP discovery + TCP commands)
4. UE5 executes the scripts in its editor Python environment
5. Results are returned as JSON back through the chain

All mutating operations are wrapped in `ScopedEditorTransaction` for full undo support.

## Expression Classes

The most commonly used expression classes:

| Category | Classes |
|----------|---------|
| **Constants** | `MaterialExpressionConstant`, `Constant2Vector`, `Constant3Vector`, `Constant4Vector` |
| **Math** | `Add`, `Subtract`, `Multiply`, `Divide`, `Power`, `Abs`, `Clamp`, `OneMinus`, `Saturate`, `Floor`, `Ceil`, `Frac`, `Sine`, `Cosine` |
| **Vector Ops** | `DotProduct`, `CrossProduct`, `Normalize`, `AppendVector`, `ComponentMask`, `Distance` |
| **Interpolation** | `LinearInterpolate`, `If` |
| **Parameters** | `ScalarParameter`, `VectorParameter`, `StaticSwitchParameter`, `StaticBoolParameter` |
| **Textures** | `TextureSample`, `TextureSampleParameter2D`, `TextureCoordinate` |
| **World Data** | `WorldPosition`, `CameraPositionWS`, `ObjectPositionWS`, `ActorPositionWS`, `VertexNormalWS`, `PixelDepth`, `ScreenPosition`, `Time` |
| **UV** | `Panner`, `Rotator` |
| **Effects** | `Fresnel`, `Desaturation`, `Noise`, `SphereMask` |
| **Particle** | `ParticleColor`, `ParticleSubUV` |
| **Material** | `BlendMaterialAttributes`, `BreakMaterialAttributes`, `MakeMaterialAttributes` |
| **Other** | `Custom` (custom HLSL), `Comment`, `VertexColor`, `TwoSidedSign`, `ObjectRadius` |

All class names are prefixed with `MaterialExpression` (e.g., `MaterialExpressionAdd`).

## Material Properties

Available material output slots for `connect_to_material_property`:

`BaseColor`, `Metallic`, `Specular`, `Roughness`, `Anisotropy`, `EmissiveColor`, `Opacity`, `OpacityMask`, `Normal`, `Tangent`, `WorldPositionOffset`, `SubsurfaceColor`, `AmbientOcclusion`, `Refraction`, `PixelDepthOffset`, `ShadingModel`

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `test_connection` fails | Ensure UE5 is running with the Python Remote Execution plugin enabled |
| Connection timeout | Check that multicast is on `239.0.0.1:6766` in UE5 project settings |
| "Material not found" | Verify the asset path starts with `/Game/` and the material exists |
| Expression not found | Each expression needs a unique `desc` label — check for typos |
| Changes not visible | Call `recompile_material` after making changes, then `save_material` |
| Port conflict | Another instance may be using port 6766 — close other UE5 editors or MCP servers |

## License

[MIT](LICENSE)
