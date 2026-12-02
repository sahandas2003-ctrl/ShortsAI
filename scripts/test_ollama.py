
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

payload = {
    "model": "qwen3:4b",
    "prompt": "Reply with exactly: SHORTS AI CONNECTION SUCCESS",
    "stream": False
}

request = Request(
    OLLAMA_URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    print("Connecting Python to local Ollama...")

    with urlopen(request, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))

    print("\nConnection successful!")
    print("\nAI RESPONSE:")
    print(result.get("response", "").strip())

except HTTPError as error:
    print(f"Ollama HTTP error: {error.code}")
    print(error.read().decode("utf-8", errors="replace"))

except URLError as error:
    print("Could not connect to Ollama.")
    print("Check whether Ollama is running.")
    print(error.reason)

except TimeoutError:
    print("The AI model took too long to respond.")
