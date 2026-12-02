
import json
import base64
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

# Project settings
BASE_DIR = Path(__file__).resolve().parent.parent

IMAGE_PATH = BASE_DIR / "Shorts_Output" / "frames" / "frame_5s.jpg"

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen3-vl:2b-instruct"


def test_vision():

    # Check whether the screenshot exists
    if not IMAGE_PATH.is_file():
        print("\nERROR: Screenshot not found!")
        print("Expected location:", IMAGE_PATH)
        return

    print("\nScreenshot found:", IMAGE_PATH)
    print("Image size:", IMAGE_PATH.stat().st_size, "bytes")

    # Convert screenshot into Base64
    print("\nPreparing image for AI...")

    try:
        image_data = base64.b64encode(
            IMAGE_PATH.read_bytes()
        ).decode("utf-8")

    except Exception as error:
        print("Could not read image:", error)
        return

    # AI instruction
    prompt = """
You are an expert gaming video analyst.

Carefully inspect the attached gaming screenshot.

Describe only what is actually visible.

Answer these questions:

1. What is happening in the screenshot?
2. Which characters or objects are visible?
3. Are any weapons, vehicles or game interfaces visible?
4. Can you read any text on the screen?
5. What visual details could help create a YouTube Shorts caption?

Important rules:
- Do not guess the game name.
- Do not invent characters or events.
- If something is unclear, say that it is unclear.
- Keep your answer clear and concise.
"""

    # Prepare Ollama API request
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "images": [image_data],
        "stream": False,
        "options": {
            "num_predict": 1000,
            "temperature": 0.3
        }
    }

    request = Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        print("\nConnecting to Qwen3-VL...")
        print("Analysing your gaming screenshot...")
        print("Please wait...\n")

        with urlopen(request, timeout=300) as response:
            raw_data = response.read().decode("utf-8")

        result = json.loads(raw_data)

        # Display diagnostic information
        print("\n========== API DIAGNOSTICS ==========")

        print("\nAvailable response fields:")
        print(list(result.keys()))

        print("\nModel:", result.get("model"))
        print("Done reason:", result.get("done_reason"))
        print("Done:", result.get("done"))

        thinking = result.get("thinking", "")
        answer = result.get("response", "")

        print("\nThinking field:")
        print(repr(thinking)[:2000])

        print("\nResponse field:")
        print(repr(answer)[:3000])

        # Check for a nested message response
        message = result.get("message", {})

        if message:
            print("\nNested message fields:")
            print(list(message.keys()))

            print("\nMessage content:")
            print(repr(message.get("content", ""))[:3000])

        # Display whichever answer is available
        final_answer = answer.strip()

        if not final_answer and message:
            final_answer = message.get("content", "").strip()

        print("\n========== VISION AI RESULT ==========")

        if final_answer:
            print(final_answer)

        elif thinking:
            print("The model returned thinking but no final answer.")
            print(thinking)

        else:
            print("No text answer was returned.")
            print("\nComplete API response:")
            print(json.dumps(result, indent=2)[:10000])

        print("\n========== TEST FINISHED ==========")

    except HTTPError as error:
        print("\nOLLAMA HTTP ERROR:", error.code)
        print(error.read().decode("utf-8", errors="replace"))

    except URLError as error:
        print("\nCONNECTION ERROR:")
        print(error.reason)

    except TimeoutError:
        print("\nThe vision model took too long to respond.")

    except json.JSONDecodeError:
        print("\nCould not read Ollama's JSON response.")

    except Exception as error:
        print("\nUNEXPECTED ERROR:")
        print(type(error).__name__, error)


if __name__ == "__main__":
    test_vision()
