import ast
def parse_source_to_ast(source: str) -> ast.AST:
    return ast.parse(source)
def ast_to_str(node: ast.AST) -> str:
    return ast.dump(node, include_attributes=False, indent=2)
