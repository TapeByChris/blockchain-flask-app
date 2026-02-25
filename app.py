from flask import Flask, render_template, request, jsonify
import json

from prevblockchain import execute_code, chain_as_dict

app = Flask(__name__)


@app.route("/", methods=["GET"])
@app.route("/submit", methods=["GET", "POST"])
def submit():
    command = ""
    message = ""
    status = ""
    blockchain_json = json.dumps(chain_as_dict(), indent=2)
    if request.method == "POST":
        command = request.form.get("command", "")
        ok, result = execute_code(command, reset=False)
        if ok:
            blockchain_json = json.dumps(result, indent=2)
            status = "ok"
            message = "OK"
        else:
            blockchain_json = json.dumps(chain_as_dict(), indent=2)
            status = "error"
            message = result
    return render_template(
        "index.html",
        command=command,
        blockchain_json=blockchain_json,
        status=status,
        message=message,
    )


@app.route("/api/chain", methods=["GET"])
def api_chain():
    return jsonify(chain_as_dict())


if __name__ == "__main__":
    app.run(debug=True)
