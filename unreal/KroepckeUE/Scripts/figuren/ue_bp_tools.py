# Lädt Epics Blueprint-DSL (EditorToolset) einzeln, ohne das Plugin/Paket zu initialisieren.
import sys, types, contextlib, importlib.util, unreal
_TR = r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\ToolsetRegistry\Content\Python"
_ET = r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\Toolsets\EditorToolset\Content\Python"
if not hasattr(sys.modules.get('editor_toolset.toolsets.blueprint'), 'BlueprintTools'):
    for k in [k for k in sys.modules if k.startswith(('editor_toolset', 'toolset_registry'))]: del sys.modules[k]
    unreal.ToolsetDefinition = object
    _uc = unreal.uclass
    unreal.uclass = lambda *a, **k: (lambda c: c)
    try:
        tr = types.ModuleType('toolset_registry'); tr.__path__ = [_TR + r"\toolset_registry"]
        tr.tool_call = lambda f: f; tr.tool_raising_exceptions = contextlib.nullcontext
        sys.modules['toolset_registry'] = tr
        for pk, pth in (('editor_toolset', _ET + r"\editor_toolset"), ('editor_toolset.toolsets', _ET + r"\editor_toolset\toolsets")):
            m = types.ModuleType(pk); m.__path__ = [pth]; sys.modules[pk] = m
        def _lade(name, f):
            sp = importlib.util.spec_from_file_location(name, f); mo = importlib.util.module_from_spec(sp)
            sys.modules[name] = mo; sp.loader.exec_module(mo); return mo
        _lade('toolset_registry.helpers', _TR + r"\toolset_registry\helpers.py")
        for n in ('blueprint_node', 'blueprint_dsl', 'blueprint_layout', 'blueprint'):
            import os; _lade("editor_toolset.toolsets." + n, os.path.join(_ET, "editor_toolset", "toolsets", n + ".py"))
    finally:
        unreal.uclass = _uc
BlueprintTools = sys.modules['editor_toolset.toolsets.blueprint'].BlueprintTools
# Deutscher Editor: englische Knoten-IDs der DSL über den letzten ID-Teil auf die lokalisierte ID abbilden
if not getattr(BlueprintTools, "_lokal_gepatcht", False):
    _orig_cn = BlueprintTools.create_node
    _cache = {}

    def _cn(graph, type_id, *a, **k):
        try:
            return _orig_cn(graph, _cache.get(type_id, type_id), *a, **k)
        except AssertionError:
            last = type_id.split("|")[-1]
            kand = [x for x in BlueprintTools.find_node_types(graph, last) if x.split("|")[-1] == last]
            kand.sort(key=lambda x: abs(x.count("|") - type_id.count("|")))
            for c in kand:
                try:
                    n = _orig_cn(graph, c, *a, **k)
                    _cache[type_id] = c
                    return n
                except AssertionError:
                    pass
            raise
    BlueprintTools.create_node = staticmethod(_cn)
    BlueprintTools._lokal_gepatcht = True
