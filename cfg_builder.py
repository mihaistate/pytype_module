import ast
class BasicBlock:
    def __init__(self, name):
        self.name = name
        self.stmts = []
        self.succ = []
        self.pred = []
    def __repr__(self):
        return f"BB({self.name})"

class CFG:
    def __init__(self):
        self.blocks = []
        self.entry = None
        self.exit = None

def build_cfg_for_function(func: ast.FunctionDef) -> CFG:
    cfg = CFG()
    entry = BasicBlock("entry")
    cfg.entry = entry
    cfg.blocks.append(entry)
    cur = entry

    loop_exit_stack = []
    loop_continue_stack = []

    def process_stmt(stmt, cur_block):
        import ast
        if isinstance(stmt, ast.If):
            then_block = BasicBlock("then")
            else_block = BasicBlock("else")
            after = BasicBlock("after_if")
            cfg.blocks.extend([then_block, else_block, after])
            cur_block.succ.extend([then_block, else_block])
            then_block.pred.append(cur_block)
            else_block.pred.append(cur_block)
            b_then = then_block
            for s in stmt.body:
                b_then = process_stmt(s, b_then)
            b_then.succ.append(after)
            after.pred.append(b_then)
            b_else = else_block
            for s in stmt.orelse:
                b_else = process_stmt(s, b_else)
            b_else.succ.append(after)
            after.pred.append(b_else)
            return after
        elif isinstance(stmt, ast.While):
            cond_block = BasicBlock("while_cond")
            body_block = BasicBlock("while_body")
            after = BasicBlock("while_after")
            cfg.blocks.extend([cond_block, body_block, after])
            cur_block.succ.append(cond_block)
            cond_block.pred.append(cur_block)
            cond_block.succ.extend([body_block, after])
            body_block.pred.append(cond_block)
            after.pred.append(cond_block)
            loop_exit_stack.append(after)
            loop_continue_stack.append(cond_block)
            b = body_block
            for s in stmt.body:
                b = process_stmt(s, b)
            b.succ.append(cond_block)
            cond_block.pred.append(b)
            loop_exit_stack.pop()
            loop_continue_stack.pop()
            return after
        elif isinstance(stmt, ast.For):
            cond_block = BasicBlock("for_iter")
            body_block = BasicBlock("for_body")
            after = BasicBlock("for_after")
            cfg.blocks.extend([cond_block, body_block, after])
            cur_block.succ.append(cond_block)
            cond_block.pred.append(cur_block)
            cond_block.succ.extend([body_block, after])
            body_block.pred.append(cond_block)
            after.pred.append(cond_block)
            loop_exit_stack.append(after)
            loop_continue_stack.append(cond_block)
            b = body_block
            for s in stmt.body:
                b = process_stmt(s, b)
            b.succ.append(cond_block)
            cond_block.pred.append(b)
            loop_exit_stack.pop()
            loop_continue_stack.pop()
            return after
        elif isinstance(stmt, ast.Return):
            ret_block = BasicBlock("return")
            cfg.blocks.append(ret_block)
            cur_block.succ.append(ret_block)
            ret_block.pred.append(cur_block)
            return ret_block
        elif isinstance(stmt, ast.Break):
            if loop_exit_stack:
                exit_block = loop_exit_stack[-1]
                cur_block.succ.append(exit_block)
                exit_block.pred.append(cur_block)
                newb = BasicBlock("after_break")
                cfg.blocks.append(newb)
                return newb
            else:
                cur_block.stmts.append(stmt)
                return cur_block
        elif isinstance(stmt, ast.Continue):
            if loop_continue_stack:
                cont = loop_continue_stack[-1]
                cur_block.succ.append(cont)
                cont.pred.append(cur_block)
                newb = BasicBlock("after_continue")
                cfg.blocks.append(newb)
                return newb
            else:
                cur_block.stmts.append(stmt)
                return cur_block
        else:
            cur_block.stmts.append(stmt)
            return cur_block

    cur = entry
    for s in func.body:
        cur = process_stmt(s, cur)

    cfg.exit = cur
    return cfg
