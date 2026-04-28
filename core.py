import ast
import hashlib
import re
import itertools


# ── 1. Parse ────────────────────────────────────────────────────────────────

def remove_comments(source: str) -> str:
    """Strip # comments and docstrings from Python source."""
    source = re.sub(r'#[^\n]*', '', source)
    source = re.sub(r'(""".*?"""|\'\'\'.*?\'\'\')', '', source, flags=re.DOTALL)
    return source


def parse_code(source: str) -> ast.AST:
    clean = remove_comments(source)
    return ast.parse(clean)


# ── 2. Normalize ─────────────────────────────────────────────────────────────

class Normalizer(ast.NodeTransformer):
    """Replace all user-defined names with generic placeholders."""

    def visit_Name(self, node):
        node.id = "VAR"
        return node

    def visit_arg(self, node):
        node.arg = "VAR"
        return node

    def visit_FunctionDef(self, node):
        node.name = "FUNC"
        self.generic_visit(node)
        return node

    def visit_AsyncFunctionDef(self, node):
        node.name = "FUNC"
        self.generic_visit(node)
        return node

    def visit_ClassDef(self, node):
        node.name = "CLASS"
        self.generic_visit(node)
        return node

    def visit_Constant(self, node):
        # Normalize all literals to a single placeholder by type
        if isinstance(node.value, str):
            node.value = "STR"
        elif isinstance(node.value, (int, float)):
            node.value = 0
        elif isinstance(node.value, bool):
            node.value = False
        return node

    def visit_Import(self, node):
        node.names = [ast.alias(name="MODULE", asname=None)]
        return node

    def visit_ImportFrom(self, node):
        node.module = "MODULE"
        node.names = [ast.alias(name="MODULE", asname=None)]
        return node


def normalize(tree: ast.AST) -> ast.AST:
    return Normalizer().visit(tree)


# ── 3. Subtree Hashing ───────────────────────────────────────────────────────

def hash_node(node_type: str, children_hashes: list) -> str:
    content = node_type + "".join(children_hashes)
    return hashlib.md5(content.encode()).hexdigest()


def hash_tree(node: ast.AST, freq: dict) -> str:
    """
    Postorder DFS: hash each subtree, accumulate frequencies.
    Returns the hash of the root.
    """
    if not isinstance(node, ast.AST):
        # Leaf value (string, int, etc.)
        h = hashlib.md5(str(node).encode()).hexdigest()
        freq[h] = freq.get(h, 0) + 1
        return h

    child_hashes = []
    for field, value in ast.iter_fields(node):
        if isinstance(value, list):
            for item in value:
                child_hashes.append(hash_tree(item, freq))
        elif isinstance(value, ast.AST):
            child_hashes.append(hash_tree(value, freq))
        else:
            h = hashlib.md5(str(value).encode()).hexdigest()
            child_hashes.append(h)

    node_hash = hash_node(type(node).__name__, child_hashes)
    freq[node_hash] = freq.get(node_hash, 0) + 1
    return node_hash


def get_hash_freq(tree: ast.AST) -> dict:
    freq = {}
    hash_tree(tree, freq)
    return freq


# ── 4. Similarity ────────────────────────────────────────────────────────────

def compute_similarity(freq_a: dict, freq_b: dict) -> float:
    """
    Dice-coefficient style:
    similarity = (2 * common) / (total_A + total_B) * 100
    """
    all_keys = set(freq_a) | set(freq_b)
    common = sum(min(freq_a.get(k, 0), freq_b.get(k, 0)) for k in all_keys)
    total = sum(freq_a.values()) + sum(freq_b.values())
    if total == 0:
        return 0.0
    return (2 * common / total) * 100


# ── 5. Classification ────────────────────────────────────────────────────────

def classify(score: float) -> dict:
    if score >= 80:
        return {"label": "Highly Similar — Plagiarism Likely", "level": "high"}
    elif score >= 60:
        return {"label": "Suspicious Similarity", "level": "medium"}
    else:
        return {"label": "Low Similarity", "level": "low"}


# ── 6. Compare Two Files ─────────────────────────────────────────────────────

def compare_files(source_a: str, source_b: str) -> dict:
    try:
        tree_a = normalize(parse_code(source_a))
        tree_b = normalize(parse_code(source_b))
    except SyntaxError as e:
        return {"error": str(e), "score": 0.0}

    freq_a = get_hash_freq(tree_a)
    freq_b = get_hash_freq(tree_b)
    score = compute_similarity(freq_a, freq_b)
    verdict = classify(score)

    return {
        "score": round(score, 2),
        "label": verdict["label"],
        "level": verdict["level"],
        "subtrees_a": len(freq_a),
        "subtrees_b": len(freq_b),
    }


# ── 7. Batch Compare ─────────────────────────────────────────────────────────

def batch_compare(files: dict) -> list:
    """
    files: {filename: source_code}
    Returns sorted list of pair results.
    """
    names = list(files.keys())
    results = []
    for a, b in itertools.combinations(names, 2):
        result = compare_files(files[a], files[b])
        results.append({
            "file_a": a,
            "file_b": b,
            **result,
        })
    results.sort(key=lambda x: x["score"], reverse=True)
    return results


# ── 8. AST Visualizer ────────────────────────────────────────────────────────

def ast_to_readable(node, indent: int = 0) -> str:
    """Convert normalized AST to an indented readable string."""
    prefix = "  " * indent
    connector = "├── " if indent > 0 else ""

    if not isinstance(node, ast.AST):
        return f"{prefix}{connector}{repr(node)}\n"

    lines = f"{prefix}{connector}{type(node).__name__}\n"
    children = list(ast.iter_fields(node))

    for i, (field, value) in enumerate(children):
        is_last = (i == len(children) - 1)
        child_prefix = "  " * (indent + 1)
        lines += f"{child_prefix}[{field}]\n"

        if isinstance(value, list):
            for item in value:
                lines += ast_to_readable(item, indent + 2)
        elif isinstance(value, ast.AST):
            lines += ast_to_readable(value, indent + 2)
        else:
            lines += f"{'  ' * (indent + 2)}└── {repr(value)}\n"

    return lines


def get_ast_display(source: str) -> str:
    try:
        tree = normalize(parse_code(source))
        return ast_to_readable(tree)
    except SyntaxError as e:
        return f"SyntaxError: {e}"