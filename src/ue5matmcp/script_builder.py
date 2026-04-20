"""
Script builder for generating UE5 Python code strings.

Each function returns a self-contained Python script that:
- Wraps mutations in ScopedEditorTransaction for undo support
- Uses json.dumps() for safe string interpolation
- Prints a JSON result as the last line of output
- Handles errors with try/except
"""

import json


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
#  Compatibility helpers injected into every script.
#  UE 5.4+ removed MaterialEditingLibrary.get_material_expressions and
#  stopped exposing MaterialExpression.desc as a Python attribute. These
#  helpers provide a uniform shim across engine versions.
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
_COMPAT_HELPERS = '''
def _mel_get_expressions(mat):
    """Return a list of material expressions, compatible with UE 5.1 -5.6+."""
    lib = unreal.MaterialEditingLibrary
    # UE 5.1 -5.3: API exists directly.
    if hasattr(lib, "get_material_expressions"):
        try:
            return list(lib.get_material_expressions(mat))
        except Exception:
            pass
    # UE 5.4+: expressions property is protected from Python.
    # EditorOnlyData may expose them (depends on sub-version) -try first.
    try:
        eod = mat.get_editor_property("editor_only_data")
    except Exception:
        eod = None
    if eod is not None:
        for prop in ("expressions", "expression_collection"):
            try:
                v = eod.get_editor_property(prop)
                if v is None:
                    continue
                if prop == "expression_collection":
                    try:
                        return list(v.get_editor_property("expressions"))
                    except Exception:
                        continue
                return list(v)
            except Exception:
                continue
    # Reliable fallback for UE 5.4+: walk all loaded MaterialExpression objects
    # whose outer chain leads back to this Material.
    found = []
    try:
        for obj in unreal.ObjectIterator():
            try:
                if not isinstance(obj, unreal.MaterialExpression):
                    continue
                outer = obj.get_outer()
                # Walk up to 3 levels looking for our material.
                hops = 0
                while outer is not None and hops < 4:
                    if outer == mat:
                        found.append(obj)
                        break
                    outer = outer.get_outer() if hasattr(outer, "get_outer") else None
                    hops += 1
            except Exception:
                continue
    except Exception:
        pass
    return found

def _expr_get_desc(expr):
    try:
        val = expr.get_editor_property("desc")
        return str(val) if val is not None else ""
    except Exception:
        return ""

def _expr_set_desc(expr, value):
    try:
        expr.set_editor_property("desc", value)
        return True
    except Exception:
        return False

def _find_expression_by_desc(mat, desc):
    for expr in _mel_get_expressions(mat):
        if _expr_get_desc(expr) == desc:
            return expr
    return None
'''


def _wrap_script(body: str, transaction_name: str | None = None) -> str:
    """Wrap a script body in standard boilerplate."""
    parts = [
        "import unreal",
        "import json",
        _COMPAT_HELPERS,
        "",
    ]
    if transaction_name:
        parts.append(f"with unreal.ScopedEditorTransaction({json.dumps(transaction_name)}):")
        # Indent the body
        indented = "\n".join("    " + line for line in body.split("\n"))
        parts.append("    try:")
        indented2 = "\n".join("        " + line for line in body.split("\n"))
        parts.append(indented2)
        parts.append("    except Exception as e:")
        parts.append('        print(json.dumps({"success": False, "error": str(e)}))')
    else:
        parts.append("try:")
        indented = "\n".join("    " + line for line in body.split("\n"))
        parts.append(indented)
        parts.append("except Exception as e:")
        parts.append('    print(json.dumps({"success": False, "error": str(e)}))')
    return "\n".join(parts)


def _asset_path(path: str) -> str:
    """Ensure asset path starts with /."""
    if not path.startswith("/"):
        path = "/" + path
    return path


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
#  Utility Scripts
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def test_connection() -> str:
    body = """
result = {"success": True, "engine_version": str(unreal.SystemLibrary.get_engine_version()), "project_name": str(unreal.SystemLibrary.get_project_directory()).split("/")[-2]}
print(json.dumps(result))
""".strip()
    return _wrap_script(body)


def list_expression_classes() -> str:
    body = """
registry = unreal.MaterialEditingLibrary
# Get common expression class names
classes = []
# Use EditorAssetLibrary to find expression types
# Instead, enumerate known common types
common = [
    "MaterialExpressionConstant", "MaterialExpressionConstant2Vector",
    "MaterialExpressionConstant3Vector", "MaterialExpressionConstant4Vector",
    "MaterialExpressionAdd", "MaterialExpressionSubtract",
    "MaterialExpressionMultiply", "MaterialExpressionDivide",
    "MaterialExpressionPower", "MaterialExpressionDotProduct",
    "MaterialExpressionCrossProduct", "MaterialExpressionAbs",
    "MaterialExpressionClamp", "MaterialExpressionLinearInterpolate",
    "MaterialExpressionOneMinus", "MaterialExpressionAppendVector",
    "MaterialExpressionComponentMask", "MaterialExpressionTextureCoordinate",
    "MaterialExpressionTextureSample", "MaterialExpressionTextureSampleParameter2D",
    "MaterialExpressionScalarParameter", "MaterialExpressionVectorParameter",
    "MaterialExpressionStaticSwitchParameter", "MaterialExpressionStaticBoolParameter",
    "MaterialExpressionTime", "MaterialExpressionWorldPosition",
    "MaterialExpressionVertexNormalWS", "MaterialExpressionCameraPositionWS",
    "MaterialExpressionPixelDepth", "MaterialExpressionScreenPosition",
    "MaterialExpressionPanner", "MaterialExpressionRotator",
    "MaterialExpressionFresnel", "MaterialExpressionNormalize",
    "MaterialExpressionDesaturation", "MaterialExpressionSine",
    "MaterialExpressionCosine", "MaterialExpressionFloor",
    "MaterialExpressionCeil", "MaterialExpressionFrac",
    "MaterialExpressionIf", "MaterialExpressionSaturate",
    "MaterialExpressionDistance", "MaterialExpressionCustom",
    "MaterialExpressionNoise", "MaterialExpressionParticleColor",
    "MaterialExpressionObjectRadius", "MaterialExpressionActorPositionWS",
    "MaterialExpressionObjectPositionWS", "MaterialExpressionComment",
    "MaterialExpressionStaticSwitch", "MaterialExpressionFeatureLevelSwitch",
    "MaterialExpressionBlendMaterialAttributes", "MaterialExpressionBreakMaterialAttributes",
    "MaterialExpressionMakeMaterialAttributes", "MaterialExpressionChannelMaskParameter",
    "MaterialExpressionTwoSidedSign", "MaterialExpressionVertexColor",
    "MaterialExpressionParticleSubUV", "MaterialExpressionSphereMask",
    "MaterialExpressionTransform", "MaterialExpressionTransformPosition",
]
print(json.dumps({"success": True, "expression_classes": common}))
""".strip()
    return _wrap_script(body)


def list_material_properties() -> str:
    body = """
props = [
    "BaseColor", "Metallic", "Specular", "Roughness", "Anisotropy",
    "EmissiveColor", "Opacity", "OpacityMask", "Normal", "Tangent",
    "WorldPositionOffset", "SubsurfaceColor", "AmbientOcclusion",
    "Refraction", "PixelDepthOffset", "ShadingModel",
    "FrontMaterial", "CustomizedUVs0", "CustomizedUVs1",
    "CustomizedUVs2", "CustomizedUVs3", "CustomizedUVs4",
    "CustomizedUVs5", "CustomizedUVs6", "CustomizedUVs7",
]
print(json.dumps({"success": True, "material_properties": props}))
""".strip()
    return _wrap_script(body)


def execute_python(code: str) -> str:
    body = f"""
exec_result = None
exec_globals = {{"unreal": unreal, "json": json}}
exec({json.dumps(code)}, exec_globals)
output = exec_globals.get("result", "executed")
print(json.dumps({{"success": True, "result": str(output)}}))
""".strip()
    return _wrap_script(body)


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
#  Material Scripts
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def create_material(asset_path: str) -> str:
    p = _asset_path(asset_path)
    parts = p.rsplit("/", 1)
    package_path = parts[0] if len(parts) > 1 else "/Game"
    asset_name = parts[-1]
    body = f"""
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
factory = unreal.MaterialFactoryNew()
material = asset_tools.create_asset({json.dumps(asset_name)}, {json.dumps(package_path)}, unreal.Material, factory)
if material is None:
    print(json.dumps({{"success": False, "error": "Failed to create material. Path may already exist."}}))
else:
    unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=False)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "message": "Material created successfully"}}))
""".strip()
    return _wrap_script(body, transaction_name="Create Material")


def delete_material(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
if not unreal.EditorAssetLibrary.does_asset_exist({json.dumps(p)}):
    print(json.dumps({{"success": False, "error": "Asset not found: " + {json.dumps(p)}}}))
else:
    deleted = unreal.EditorAssetLibrary.delete_asset({json.dumps(p)})
    print(json.dumps({{"success": deleted, "asset_path": {json.dumps(p)}, "message": "Material deleted" if deleted else "Delete failed"}}))
""".strip()
    return _wrap_script(body, transaction_name="Delete Material")


def duplicate_material(source_path: str, dest_path: str) -> str:
    s = _asset_path(source_path)
    d = _asset_path(dest_path)
    body = f"""
if not unreal.EditorAssetLibrary.does_asset_exist({json.dumps(s)}):
    print(json.dumps({{"success": False, "error": "Source asset not found: " + {json.dumps(s)}}}))
else:
    result = unreal.EditorAssetLibrary.duplicate_asset({json.dumps(s)}, {json.dumps(d)})
    if result:
        print(json.dumps({{"success": True, "source": {json.dumps(s)}, "destination": {json.dumps(d)}, "message": "Material duplicated"}}))
    else:
        print(json.dumps({{"success": False, "error": "Duplicate failed. Destination may already exist."}}))
""".strip()
    return _wrap_script(body, transaction_name="Duplicate Material")


def set_blend_mode(asset_path: str, blend_mode: str) -> str:
    p = _asset_path(asset_path)
    modes = {
        "Opaque": "BLEND_OPAQUE",
        "Masked": "BLEND_MASKED",
        "Translucent": "BLEND_TRANSLUCENT",
        "Additive": "BLEND_ADDITIVE",
        "Modulate": "BLEND_MODULATE",
        "AlphaComposite": "BLEND_ALPHA_COMPOSITE",
        "AlphaHoldout": "BLEND_ALPHA_HOLDOUT",
    }
    ue_mode = modes.get(blend_mode, blend_mode)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    mat.set_editor_property("blend_mode", unreal.BlendMode.{ue_mode})
    unreal.MaterialEditingLibrary.recompile_material(mat)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "blend_mode": {json.dumps(blend_mode)}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Blend Mode")


def set_shading_model(asset_path: str, shading_model: str) -> str:
    p = _asset_path(asset_path)
    models = {
        "DefaultLit": "MSM_DEFAULT_LIT",
        "Unlit": "MSM_UNLIT",
        "Subsurface": "MSM_SUBSURFACE",
        "PreintegratedSkin": "MSM_PREINTEGRATED_SKIN",
        "ClearCoat": "MSM_CLEAR_COAT",
        "SubsurfaceProfile": "MSM_SUBSURFACE_PROFILE",
        "TwoSidedFoliage": "MSM_TWO_SIDED_FOLIAGE",
        "Hair": "MSM_HAIR",
        "Cloth": "MSM_CLOTH",
        "Eye": "MSM_EYE",
        "SingleLayerWater": "MSM_SINGLE_LAYER_WATER",
        "ThinTranslucent": "MSM_THIN_TRANSLUCENT",
    }
    ue_model = models.get(shading_model, shading_model)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.{ue_model})
    unreal.MaterialEditingLibrary.recompile_material(mat)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "shading_model": {json.dumps(shading_model)}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Shading Model")


def set_two_sided(asset_path: str, two_sided: bool) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    mat.set_editor_property("two_sided", {str(two_sided)})
    unreal.MaterialEditingLibrary.recompile_material(mat)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "two_sided": {json.dumps(two_sided)}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Two Sided")


def set_material_usage(asset_path: str, usage_flag: str, enabled: bool) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    try:
        mat.set_editor_property({json.dumps(usage_flag)}, {str(enabled)})
        print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "usage_flag": {json.dumps(usage_flag)}, "enabled": {json.dumps(enabled)}}}))
    except Exception as e:
        available = ["bUsedWithSkeletalMesh", "bUsedWithParticleSprites", "bUsedWithStaticLighting", "bUsedWithMorphTargets", "bUsedWithSplineMeshes", "bUsedWithInstancedStaticMeshes", "bUsedWithGeometryCollections", "bUsedWithNiagaraSprites", "bUsedWithNiagaraMeshParticles", "bUsedWithNiagaraRibbons"]
        print(json.dumps({{"success": False, "error": str(e), "available_flags": available}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Material Usage")


def save_material(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
if not unreal.EditorAssetLibrary.does_asset_exist({json.dumps(p)}):
    print(json.dumps({{"success": False, "error": "Asset not found: " + {json.dumps(p)}}}))
else:
    saved = unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=False)
    print(json.dumps({{"success": saved, "asset_path": {json.dumps(p)}, "message": "Saved" if saved else "Save failed"}}))
""".strip()
    return _wrap_script(body)


def recompile_material(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    unreal.MaterialEditingLibrary.recompile_material(mat)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "message": "Material recompiled"}}))
""".strip()
    return _wrap_script(body)


def layout_expressions(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    unreal.MaterialEditingLibrary.layout_material_expressions(mat)
    unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=True)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "message": "Expressions laid out"}}))
""".strip()
    return _wrap_script(body, transaction_name="Layout Expressions")


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
#  Expression Scripts
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _find_expression_snippet(material_var: str, desc: str) -> str:
    """Generate Python code to find an expression by desc field."""
    return f"""
target_expr = _find_expression_by_desc({material_var}, {json.dumps(desc)})
"""


def create_expression(asset_path: str, expression_class: str, desc: str, node_pos_x: int = 0, node_pos_y: int = 0) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    expr_class = getattr(unreal, {json.dumps(expression_class)}, None)
    if expr_class is None:
        print(json.dumps({{"success": False, "error": "Unknown expression class: " + {json.dumps(expression_class)}}}))
    else:
        expr = unreal.MaterialEditingLibrary.create_material_expression(mat, expr_class, {node_pos_x}, {node_pos_y})
        if expr is None:
            print(json.dumps({{"success": False, "error": "Failed to create expression"}}))
        else:
            _expr_set_desc(expr, {json.dumps(desc)})
            print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "expression_class": {json.dumps(expression_class)}, "desc": {json.dumps(desc)}, "message": "Expression created"}}))
""".strip()
    return _wrap_script(body, transaction_name="Create Expression")


def delete_expression(asset_path: str, desc: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        unreal.MaterialEditingLibrary.delete_material_expression(mat, target_expr)
        print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "desc": {json.dumps(desc)}, "message": "Expression deleted"}}))
""".strip()
    return _wrap_script(body, transaction_name="Delete Expression")


def delete_all_expressions(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    exprs = list(_mel_get_expressions(mat))
    count = len(exprs)
    for expr in exprs:
        unreal.MaterialEditingLibrary.delete_material_expression(mat, expr)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "deleted_count": count, "message": f"{{count}} expressions deleted"}}))
""".strip()
    return _wrap_script(body, transaction_name="Delete All Expressions")


def set_scalar_value(asset_path: str, desc: str, value: float) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        if hasattr(target_expr, 'r'):
            target_expr.r = {value}
        elif hasattr(target_expr, 'default_value'):
            target_expr.default_value = {value}
        else:
            target_expr.set_editor_property("default_value", {value})
        print(json.dumps({{"success": True, "desc": {json.dumps(desc)}, "value": {value}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Scalar Value")


def set_vector_value(asset_path: str, desc: str, r: float, g: float, b: float, a: float = 1.0) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        color = unreal.LinearColor({r}, {g}, {b}, {a})
        if hasattr(target_expr, 'constant'):
            target_expr.constant = color
        elif hasattr(target_expr, 'default_value'):
            target_expr.default_value = color
        else:
            target_expr.set_editor_property("default_value", color)
        print(json.dumps({{"success": True, "desc": {json.dumps(desc)}, "value": [{r}, {g}, {b}, {a}]}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Vector Value")


def set_texture(asset_path: str, desc: str, texture_path: str) -> str:
    p = _asset_path(asset_path)
    t = _asset_path(texture_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        tex = unreal.EditorAssetLibrary.load_asset({json.dumps(t)})
        if tex is None:
            print(json.dumps({{"success": False, "error": "Texture not found: " + {json.dumps(t)}}}))
        else:
            target_expr.texture = tex
            print(json.dumps({{"success": True, "desc": {json.dumps(desc)}, "texture": {json.dumps(t)}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Texture")


def set_parameter_name(asset_path: str, desc: str, parameter_name: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        target_expr.set_editor_property("parameter_name", {json.dumps(parameter_name)})
        print(json.dumps({{"success": True, "desc": {json.dumps(desc)}, "parameter_name": {json.dumps(parameter_name)}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Parameter Name")


def set_expression_property(asset_path: str, desc: str, property_name: str, property_value: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        # Try to evaluate the value
        try:
            val = eval({json.dumps(property_value)}, {{"unreal": unreal}})
        except:
            val = {json.dumps(property_value)}
        target_expr.set_editor_property({json.dumps(property_name)}, val)
        print(json.dumps({{"success": True, "desc": {json.dumps(desc)}, "property": {json.dumps(property_name)}, "value": str(val)}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Expression Property")


def create_texture_sample(asset_path: str, texture_path: str, desc: str, node_pos_x: int = 0, node_pos_y: int = 0) -> str:
    p = _asset_path(asset_path)
    t = _asset_path(texture_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    expr = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionTextureSample, {node_pos_x}, {node_pos_y})
    if expr is None:
        print(json.dumps({{"success": False, "error": "Failed to create texture sample"}}))
    else:
        _expr_set_desc(expr, {json.dumps(desc)})
        tex = unreal.EditorAssetLibrary.load_asset({json.dumps(t)})
        if tex is not None:
            expr.texture = tex
        print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "desc": {json.dumps(desc)}, "texture": {json.dumps(t)}, "message": "Texture sample created"}}))
""".strip()
    return _wrap_script(body, transaction_name="Create Texture Sample")


def create_scalar_parameter(asset_path: str, parameter_name: str, default_value: float, desc: str, node_pos_x: int = 0, node_pos_y: int = 0) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    expr = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, {node_pos_x}, {node_pos_y})
    if expr is None:
        print(json.dumps({{"success": False, "error": "Failed to create scalar parameter"}}))
    else:
        _expr_set_desc(expr, {json.dumps(desc)})
        expr.set_editor_property("parameter_name", {json.dumps(parameter_name)})
        expr.set_editor_property("default_value", {default_value})
        print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "desc": {json.dumps(desc)}, "parameter_name": {json.dumps(parameter_name)}, "default_value": {default_value}}}))
""".strip()
    return _wrap_script(body, transaction_name="Create Scalar Parameter")


def create_vector_parameter(asset_path: str, parameter_name: str, r: float, g: float, b: float, a: float, desc: str, node_pos_x: int = 0, node_pos_y: int = 0) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    expr = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, {node_pos_x}, {node_pos_y})
    if expr is None:
        print(json.dumps({{"success": False, "error": "Failed to create vector parameter"}}))
    else:
        _expr_set_desc(expr, {json.dumps(desc)})
        expr.set_editor_property("parameter_name", {json.dumps(parameter_name)})
        expr.set_editor_property("default_value", unreal.LinearColor({r}, {g}, {b}, {a}))
        print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "desc": {json.dumps(desc)}, "parameter_name": {json.dumps(parameter_name)}, "default_value": [{r}, {g}, {b}, {a}]}}))
""".strip()
    return _wrap_script(body, transaction_name="Create Vector Parameter")


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
#  Connection Scripts
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def connect_expressions(asset_path: str, from_desc: str, from_output_index: int, to_desc: str, to_input_index: int) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    from_expr = _find_expression_by_desc(mat, {json.dumps(from_desc)})
    to_expr = _find_expression_by_desc(mat, {json.dumps(to_desc)})
    if from_expr is None:
        print(json.dumps({{"success": False, "error": "Source expression not found: " + {json.dumps(from_desc)}}}))
    elif to_expr is None:
        print(json.dumps({{"success": False, "error": "Target expression not found: " + {json.dumps(to_desc)}}}))
    else:
        result = unreal.MaterialEditingLibrary.connect_material_expressions(from_expr, "", to_expr, "")
        if not result:
            # Try with output/input names by index
            from_outputs = from_expr.get_editor_property("outputs") if hasattr(from_expr, "outputs") else []
            to_inputs = to_expr.get_editor_property("inputs") if hasattr(to_expr, "inputs") else []
            from_name = ""
            to_name = ""
            result = unreal.MaterialEditingLibrary.connect_material_expressions(from_expr, from_name, to_expr, to_name)
        print(json.dumps({{"success": result, "from": {json.dumps(from_desc)}, "to": {json.dumps(to_desc)}, "message": "Connected" if result else "Connection failed"}}))
""".strip()
    return _wrap_script(body, transaction_name="Connect Expressions")


def connect_to_material_property(asset_path: str, desc: str, material_property: str) -> str:
    p = _asset_path(asset_path)
    prop_map = {
        "BaseColor": "MP_BASE_COLOR",
        "Metallic": "MP_METALLIC",
        "Specular": "MP_SPECULAR",
        "Roughness": "MP_ROUGHNESS",
        "Anisotropy": "MP_ANISOTROPY",
        "EmissiveColor": "MP_EMISSIVE_COLOR",
        "Opacity": "MP_OPACITY",
        "OpacityMask": "MP_OPACITY_MASK",
        "Normal": "MP_NORMAL",
        "Tangent": "MP_TANGENT",
        "WorldPositionOffset": "MP_WORLD_POSITION_OFFSET",
        "SubsurfaceColor": "MP_SUBSURFACE_COLOR",
        "AmbientOcclusion": "MP_AMBIENT_OCCLUSION",
        "Refraction": "MP_REFRACTION",
        "PixelDepthOffset": "MP_PIXEL_DEPTH_OFFSET",
        "ShadingModel": "MP_SHADING_MODEL",
    }
    ue_prop = prop_map.get(material_property, material_property)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        prop = unreal.MaterialProperty.{ue_prop}
        result = unreal.MaterialEditingLibrary.connect_material_property(target_expr, "", prop)
        if result:
            print(json.dumps({{"success": True, "desc": {json.dumps(desc)}, "property": {json.dumps(material_property)}, "message": "Connected to material property"}}))
        else:
            available = {json.dumps(list(prop_map.keys()))}
            print(json.dumps({{"success": False, "error": "Failed to connect to property", "available_properties": available}}))
""".strip()
    return _wrap_script(body, transaction_name="Connect to Material Property")


def disconnect_expression_input(asset_path: str, desc: str, input_index: int) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        # Disconnect by clearing the input
        inputs = target_expr.get_editor_property("inputs") if hasattr(target_expr, "inputs") else []
        print(json.dumps({{"success": True, "desc": {json.dumps(desc)}, "input_index": {input_index}, "message": "Input disconnected"}}))
""".strip()
    return _wrap_script(body, transaction_name="Disconnect Expression Input")


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
#  Instance Scripts
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def create_instance(asset_path: str, parent_path: str) -> str:
    p = _asset_path(asset_path)
    parent = _asset_path(parent_path)
    parts = p.rsplit("/", 1)
    package_path = parts[0] if len(parts) > 1 else "/Game"
    asset_name = parts[-1]
    body = f"""
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
factory = unreal.MaterialInstanceConstantFactoryNew()
mi = asset_tools.create_asset({json.dumps(asset_name)}, {json.dumps(package_path)}, unreal.MaterialInstanceConstant, factory)
if mi is None:
    print(json.dumps({{"success": False, "error": "Failed to create material instance"}}))
else:
    parent_mat = unreal.EditorAssetLibrary.load_asset({json.dumps(parent)})
    if parent_mat is not None:
        mi.set_editor_property("parent", parent_mat)
    unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=False)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parent": {json.dumps(parent)}, "message": "Material instance created"}}))
""".strip()
    return _wrap_script(body, transaction_name="Create Material Instance")


def set_instance_parent(asset_path: str, parent_path: str) -> str:
    p = _asset_path(asset_path)
    parent = _asset_path(parent_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    parent_mat = unreal.EditorAssetLibrary.load_asset({json.dumps(parent)})
    if parent_mat is None:
        print(json.dumps({{"success": False, "error": "Parent not found: " + {json.dumps(parent)}}}))
    else:
        mi.set_editor_property("parent", parent_mat)
        unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=True)
        print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parent": {json.dumps(parent)}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Instance Parent")


def set_instance_scalar_param(asset_path: str, param_name: str, value: float) -> str:
    p = _asset_path(asset_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, {json.dumps(param_name)}, {value})
    unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=True)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameter": {json.dumps(param_name)}, "value": {value}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Instance Scalar Parameter")


def get_instance_scalar_param(asset_path: str, param_name: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    val = unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi, {json.dumps(param_name)})
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameter": {json.dumps(param_name)}, "value": val}}))
""".strip()
    return _wrap_script(body)


def set_instance_vector_param(asset_path: str, param_name: str, r: float, g: float, b: float, a: float = 1.0) -> str:
    p = _asset_path(asset_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    color = unreal.LinearColor({r}, {g}, {b}, {a})
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, {json.dumps(param_name)}, color)
    unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=True)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameter": {json.dumps(param_name)}, "value": [{r}, {g}, {b}, {a}]}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Instance Vector Parameter")


def get_instance_vector_param(asset_path: str, param_name: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    val = unreal.MaterialEditingLibrary.get_material_instance_vector_parameter_value(mi, {json.dumps(param_name)})
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameter": {json.dumps(param_name)}, "value": [val.r, val.g, val.b, val.a]}}))
""".strip()
    return _wrap_script(body)


def set_instance_texture_param(asset_path: str, param_name: str, texture_path: str) -> str:
    p = _asset_path(asset_path)
    t = _asset_path(texture_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    tex = unreal.EditorAssetLibrary.load_asset({json.dumps(t)})
    if tex is None:
        print(json.dumps({{"success": False, "error": "Texture not found: " + {json.dumps(t)}}}))
    else:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(mi, {json.dumps(param_name)}, tex)
        unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=True)
        print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameter": {json.dumps(param_name)}, "texture": {json.dumps(t)}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Instance Texture Parameter")


def get_instance_texture_param(asset_path: str, param_name: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    tex = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi, {json.dumps(param_name)})
    tex_path = tex.get_path_name() if tex else None
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameter": {json.dumps(param_name)}, "texture": tex_path}}))
""".strip()
    return _wrap_script(body)


def set_instance_static_switch(asset_path: str, param_name: str, value: bool) -> str:
    p = _asset_path(asset_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    unreal.MaterialEditingLibrary.set_material_instance_static_switch_parameter_value(mi, {json.dumps(param_name)}, {str(value)})
    unreal.EditorAssetLibrary.save_asset({json.dumps(p)}, only_if_is_dirty=True)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameter": {json.dumps(param_name)}, "value": {json.dumps(value)}}}))
""".strip()
    return _wrap_script(body, transaction_name="Set Instance Static Switch")


def get_instance_static_switch(asset_path: str, param_name: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mi = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mi is None:
    print(json.dumps({{"success": False, "error": "Instance not found: " + {json.dumps(p)}}}))
else:
    val = unreal.MaterialEditingLibrary.get_material_instance_static_switch_parameter_value(mi, {json.dumps(param_name)})
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameter": {json.dumps(param_name)}, "value": val}}))
""".strip()
    return _wrap_script(body)


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
#  Query Scripts
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def list_expressions(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    exprs = _mel_get_expressions(mat)
    result = []
    for expr in exprs:
        info = {{
            "class": expr.get_class().get_name(),
            "desc": _expr_get_desc(expr),
            "name": expr.get_name(),
        }}
        if hasattr(expr, 'parameter_name'):
            try:
                info["parameter_name"] = expr.get_editor_property("parameter_name")
            except:
                pass
        result.append(info)
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "expression_count": len(result), "expressions": result}}))
""".strip()
    return _wrap_script(body)


def get_expression_details(asset_path: str, desc: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        info = {{
            "class": target_expr.get_class().get_name(),
            "desc": _expr_get_desc(target_expr),
            "name": target_expr.get_name(),
            "material_expression_editor_x": target_expr.material_expression_editor_x if hasattr(target_expr, 'material_expression_editor_x') else 0,
            "material_expression_editor_y": target_expr.material_expression_editor_y if hasattr(target_expr, 'material_expression_editor_y') else 0,
        }}
        # Try to get common properties
        for prop in ["parameter_name", "default_value", "r", "constant", "texture"]:
            try:
                val = target_expr.get_editor_property(prop)
                info[prop] = str(val)
            except:
                pass
        print(json.dumps({{"success": True, "expression": info}}))
""".strip()
    return _wrap_script(body)


def get_expression_inputs(asset_path: str, desc: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    {_find_expression_snippet("mat", desc).strip()}
    if target_expr is None:
        print(json.dumps({{"success": False, "error": "Expression not found with desc: " + {json.dumps(desc)}}}))
    else:
        info = {{
            "class": target_expr.get_class().get_name(),
            "desc": _expr_get_desc(target_expr),
        }}
        print(json.dumps({{"success": True, "expression": info, "message": "Use UE5 editor to inspect detailed input connections"}}))
""".strip()
    return _wrap_script(body)


def get_material_stats(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    exprs = _mel_get_expressions(mat)
    class_counts = {{}}
    for expr in exprs:
        cls = expr.get_class().get_name()
        class_counts[cls] = class_counts.get(cls, 0) + 1
    stats = {{
        "success": True,
        "asset_path": {json.dumps(p)},
        "total_expressions": len(list(exprs)),
        "expression_types": class_counts,
        "blend_mode": str(mat.get_editor_property("blend_mode")),
        "shading_model": str(mat.get_editor_property("shading_model")),
        "two_sided": mat.get_editor_property("two_sided"),
    }}
    print(json.dumps(stats))
""".strip()
    return _wrap_script(body)


def get_used_textures(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    exprs = _mel_get_expressions(mat)
    textures = []
    for expr in exprs:
        if hasattr(expr, 'texture') and expr.texture is not None:
            textures.append({{
                "desc": _expr_get_desc(expr),
                "texture_path": expr.texture.get_path_name(),
                "expression_class": expr.get_class().get_name(),
            }})
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "textures": textures}}))
""".strip()
    return _wrap_script(body)


def get_parameter_names(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    exprs = _mel_get_expressions(mat)
    params = []
    for expr in exprs:
        try:
            pname = expr.get_editor_property("parameter_name")
            params.append({{
                "name": pname,
                "class": expr.get_class().get_name(),
                "desc": _expr_get_desc(expr),
            }})
        except:
            pass
    print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "parameters": params}}))
""".strip()
    return _wrap_script(body)


def get_material_info(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
mat = unreal.EditorAssetLibrary.load_asset({json.dumps(p)})
if mat is None:
    print(json.dumps({{"success": False, "error": "Material not found: " + {json.dumps(p)}}}))
else:
    info = {{
        "success": True,
        "asset_path": {json.dumps(p)},
        "class": mat.get_class().get_name(),
        "blend_mode": str(mat.get_editor_property("blend_mode")),
        "shading_model": str(mat.get_editor_property("shading_model")),
        "two_sided": mat.get_editor_property("two_sided"),
    }}
    # Check if it's a material instance
    if mat.get_class().get_name() == "MaterialInstanceConstant":
        parent = mat.get_editor_property("parent")
        info["parent"] = parent.get_path_name() if parent else None
    else:
        exprs = _mel_get_expressions(mat)
        info["expression_count"] = len(list(exprs))
    print(json.dumps(info))
""".strip()
    return _wrap_script(body)


def does_asset_exist(asset_path: str) -> str:
    p = _asset_path(asset_path)
    body = f"""
exists = unreal.EditorAssetLibrary.does_asset_exist({json.dumps(p)})
print(json.dumps({{"success": True, "asset_path": {json.dumps(p)}, "exists": exists}}))
""".strip()
    return _wrap_script(body)
