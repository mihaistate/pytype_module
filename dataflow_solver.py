import ast
from .lattice import *
from .cfg_builder import CFG, BasicBlock

FUNCTION_SUMMARIES = {}

def infer_type_from_expr(expr: ast.expr, env: dict = None):
    if env is None:
        env = {}
    if isinstance(expr, ast.Constant):
        v = expr.value
        if isinstance(v, bool):
            return BoolType()
        if isinstance(v, int):
            return IntType()
        if isinstance(v, float):
            return FloatType()
        if v is None:
            return NoneType()
        if isinstance(v, str):
            return StrType()
    if isinstance(expr, ast.Name):
        return env.get(expr.id, Unknown())
    if isinstance(expr, ast.List):
        t = Unknown()
        for e in expr.elts:
            t = t.join(infer_type_from_expr(e, env))
        return ListType(t)
    if isinstance(expr, ast.Tuple):
        elems = [infer_type_from_expr(e, env) for e in expr.elts]
        return TupleType(elems)
    if isinstance(expr, ast.Call):
        if isinstance(expr.func, ast.Name):
            fname = expr.func.id
            if fname == 'list':
                if expr.args:
                    argt = infer_type_from_expr(expr.args[0], env)
                    if isinstance(argt, ListType):
                        return argt
                    return ListType(Unknown())
                return ListType(Unknown())
            if fname == 'dict':
                return DictType(Unknown(), Unknown())
            if fname == 'len':
                return IntType()
            if fname == 'int':
                return IntType()
            if fname == 'float':
                return FloatType()
            if fname == 'str':
                return StrType()
            if fname in FUNCTION_SUMMARIES:
                _, param_ts, ret = FUNCTION_SUMMARIES[fname]
                if ret is not None:
                    return ret
                return Unknown()
        return Unknown()
    if isinstance(expr, ast.BinOp):
        lt = infer_type_from_expr(expr.left, env)
        rt = infer_type_from_expr(expr.right, env)
        return lt.join(rt)
    if isinstance(expr, ast.Attribute):
        return Unknown()
    if isinstance(expr, ast.Subscript):
        val_t = infer_type_from_expr(expr.value, env)
        if isinstance(val_t, ListType):
            return val_t.elem
        if isinstance(val_t, DictType):
            return val_t.val_t
        return Unknown()
    return Unknown()

def analyze_function(func: ast.FunctionDef):
    cfg = __import__('pytype_infer.cfg_builder', fromlist=['']).build_cfg_for_function(func)
    in_state = {b: {} for b in cfg.blocks}
    out_state = {b: {} for b in cfg.blocks}
    changed = True

    def join_maps(maps):
        out = {}
        for mp in maps:
            for k,v in mp.items():
                if k in out:
                    out[k] = out[k].join(v)
                else:
                    out[k] = v
        return out

    params = [a.arg for a in func.args.args]
    out_state[cfg.entry] = {p: Unknown() for p in params}

    iter_count = 0
    while changed and iter_count < 200:
        iter_count += 1
        changed = False
        for b in cfg.blocks:
            if not b.pred:
                in_map = out_state.get(b, {}).copy()
            else:
                preds_out = [out_state[p] for p in b.pred]
                in_map = join_maps(preds_out)
            in_state[b] = in_map
            cur = dict(in_map)
            for stmt in b.stmts:
                if isinstance(stmt, ast.Assign) or isinstance(stmt, ast.AnnAssign):
                    if isinstance(stmt, ast.Assign):
                        targets = stmt.targets
                        value = stmt.value
                    else:
                        targets = [stmt.target] if stmt.target is not None else []
                        value = stmt.value
                    if targets and isinstance(targets[0], ast.Name):
                        name = targets[0].id
                        t = infer_type_from_expr(value, cur)
                        if name in cur:
                            cur[name] = cur[name].join(t)
                        else:
                            cur[name] = t
                elif isinstance(stmt, ast.AugAssign):
                    if isinstance(stmt.target, ast.Name):
                        name = stmt.target.id
                        rt = infer_type_from_expr(stmt.value, cur)
                        existing = cur.get(name, Unknown())
                        cur[name] = existing.join(rt)
                elif isinstance(stmt, ast.Expr):
                    if isinstance(stmt.value, ast.Call) and isinstance(stmt.value.func, ast.Attribute):
                        attr = stmt.value.func
                        if isinstance(attr.value, ast.Name) and attr.attr == 'append':
                            list_name = attr.value.id
                            argt = infer_type_from_expr(stmt.value.args[0], cur) if stmt.value.args else Unknown()
                            existing = cur.get(list_name, Unknown())
                            if isinstance(existing, ListType):
                                existing = ListType(existing.elem.join(argt))
                            else:
                                existing = ListType(argt)
                            cur[list_name] = existing
                elif isinstance(stmt, ast.If):
                    guard = stmt.test
                    if isinstance(guard, ast.Call) and isinstance(guard.func, ast.Name) and guard.func.id == 'isinstance':
                        if len(guard.args) == 2 and isinstance(guard.args[0], ast.Name):
                            var = guard.args[0].id
                            cls = guard.args[1]
                            if isinstance(cls, ast.Name):
                                narrowed = cur.get(var, Unknown()).narrow_with_isinstance(cls.id)
                                cur[var] = narrowed
            old = out_state.get(b, {})
            if set(old.keys()) != set(cur.keys()) or any(repr(old.get(k)) != repr(cur.get(k)) for k in cur.keys()):
                out_state[b] = cur
                changed = True

    ret_type = None
    for b in cfg.blocks:
        for s in b.stmts:
            if isinstance(s, ast.Return) and s.value is not None:
                t = infer_type_from_expr(s.value, out_state[b])
                if ret_type is None:
                    ret_type = t
                else:
                    ret_type = ret_type.join(t)
    if func.name:
        FUNCTION_SUMMARIES[func.name] = (len(params), None, ret_type)
    return cfg, in_state, out_state
