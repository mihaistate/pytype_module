import ast
from .lattice import *
def global_join_var_types(out_state):
    join_map = {}
    for bmap in out_state.values():
        for k,v in bmap.items():
            if k in join_map:
                join_map[k] = join_map[k].join(v)
            else:
                join_map[k] = v
    return join_map

def annotate_ast_with_types(func_node: ast.FunctionDef, out_state):
    join_map = global_join_var_types(out_state)
    class Annotator(ast.NodeTransformer):
        def visit_Assign(self, node: ast.Assign):
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                var = node.targets[0].id
                t = join_map.get(var, Unknown())
                ann_node = ast.copy_location(ast.AnnAssign(target=node.targets[0],
                                                          annotation=ast.Name(id=repr(t), ctx=ast.Load()),
                                                          value=node.value, simple=1), node)
                return ann_node
            return node
    return Annotator().visit(func_node)
