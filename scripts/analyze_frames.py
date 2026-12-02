
import json
import base64
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE_DIR = Path(__file__).resolve().parent.parent

IMAGE_DIR = BASE_DIR / "Shorts_Output" / "frames"

OUTPUT_PATH = (
    BASE_DIR / "Shorts_Output" /
    "04_headshot-boy_visual_analysis.txt"
)

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

MODEL = "qwen3-vl:2b-instruct"


def analyze_frame(image_path):

    image_data = base64.b64encode(
        image_path.read_bytes()
    ).decode("utf-8")

    timestamp = image_path.stem.replace(
        "frame_", ""
    )

    prompt = f"""
You are analysing a gaming YouTube Short.

This screenshot was extracted at {timestamp}
from the original video.

Describe only what is visually present.

Tell me:
1. What is happening in this frame?
2. What gameplay elements are visible?
3. What visible text or reactions appear?
4. What detail could help create an engaging caption?

IMPORTANT:
- Do not invent game names or streamer identities.
- Do not guess actions that are not visible.
- Distinguish the streamer overlay from gameplay.
- Mention uncertainty when necessary.
- Keep your answer concise.
"""

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "images": [image_data],
        "stream": False,
        "options": {
            "num_predict": 250,
            "temperature": 0.2
        }
    }

    request = Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urlopen(request, timeout=300) as response:
        result = json.loads(
            response.read().decode("utf-8")
        )

    return result.get("response", "").strip()


def main():

    if not IMAGE_DIR.is_dir():
        print("ERROR: Frames folder not found!")
        return

    frames = sorted(
        IMAGE_DIR.glob("frame_*s.jpg"),
        key=lambda p: int(
            p.stem.replace("frame_", "").replace("s", "")
        )
    )

    if not frames:
        print("ERROR: No extracted frames found!")
        return

    all_results = []

    print("\nQWEN3-VL VIDEO ANALYSIS")
    print("=" * 45)

    for index, frame in enumerate(frames, start=1):

        print(
            f"\nAnalysing frame {index}/{len(frames)}: "
            f"{frame.name}"
        )

        try:
            description = analyze_frame(frame)

            if not description:
                description = "No visual description returned."

            result = f"""
FRAME: {frame.name}

{description}
"""
            all_results.append(result)

            print(description)

        except HTTPError as error:
            print("Ollama HTTP error:", error.code)
            all_results.append(
                f"FRAME: {frame.name}\nAnalysis failed: HTTP {error.code}"
            )

        except (URLError, TimeoutError) as error:
            print("Connection or timeout error:", error)
            all_results.append(
                f"FRAME: {frame.name}\nAnalysis failed: {error}"
            )

        except Exception as error:
            print("Unexpected error:", error)
            all_results.append(
                f"FRAME: {frame.name}\nAnalysis failed: {error}"
            )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_PATH.write_text(
        "\n".join(all_results),
        encoding="utf-8"
    )

    print("\n" + "=" * 45)
    print("VIDEO VISUAL ANALYSIS COMPLETED")
    print("Frames processed:", len(frames))
    print("Saved report:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
