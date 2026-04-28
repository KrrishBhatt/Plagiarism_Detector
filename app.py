from flask import Flask, render_template, request, jsonify
from core import compare_files, batch_compare, get_ast_display

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB limit


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/compare", methods=["POST"])
def compare():
    uploaded = request.files.getlist("files")

    if len(uploaded) < 2:
        return jsonify({"error": "Please upload at least 2 files."}), 400

    files = {}
    for f in uploaded:
        name = f.filename or f"file_{len(files)+1}.py"
        try:
            files[name] = f.read().decode("utf-8")
        except UnicodeDecodeError:
            return jsonify({"error": f"Could not read {name} — ensure it's a UTF-8 text file."}), 400

    # Pairwise batch results
    pairs = batch_compare(files)

    # AST display for each file (truncated for readability)
    ast_views = {}
    for name, source in files.items():
        raw = get_ast_display(source)
        lines = raw.splitlines()
        if len(lines) > 80:
            raw = "\n".join(lines[:80]) + f"\n... ({len(lines) - 80} more lines)"
        ast_views[name] = raw

    return jsonify({
        "pairs": pairs,
        "ast_views": ast_views,
        "file_count": len(files),
    })


if __name__ == "__main__":
    app.run(debug=True)