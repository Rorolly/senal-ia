"""Línea base determinista en las primeras 10 filas de validación de HellaSwag."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

params = urlencode({
    "dataset": "Rowan/hellaswag",
    "config": "default",
    "split": "validation",
    "offset": 0,
    "length": 10,
})
endpoint = "https://datasets-server.huggingface.co/rows"
with urlopen(f"{endpoint}?{params}", timeout=20) as response:
    examples = json.load(response)["rows"]

assert [entry["row_idx"] for entry in examples] == list(range(10))
correct = sum(int(entry["row"]["label"]) == 0 for entry in examples)
print(f"Línea base «elegir la primera opción»: {correct}/{len(examples)} aciertos.")
