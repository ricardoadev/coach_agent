from flask import Flask, request, jsonify
from agent import analyze_training

app = Flask(__name__)


@app.route("/analyze", methods=["POST"])
def analyze():
    """
    Exemplo de corpo esperado (JSON):
    {
        "training_type": "rodagem leve",
        "avg_hr": 160,
        "cadence": 160
    }
    """
    data = request.get_json(force=True, silent=False) or {}
    result = analyze_training(data)
    return jsonify(result)


if __name__ == "__main__":
    # host="0.0.0.0" para aceitar conexões externas se necessário
    app.run(host="127.0.0.1", port=5000, debug=True)

