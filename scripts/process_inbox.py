
import json
import base64
import subprocess
import gc

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

import cv2
from faster_whisper import WhisperModel


# ==========================================
# 1. PROJECT SETTINGS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

INBOX_DIR = BASE_DIR / "Shorts_Inbox"
OUTPUT_DIR = BASE_DIR / "Shorts_Output"

WHISPER_MODEL = "base"
VISION_MODEL = "qwen3-vl:2b-instruct"
TEXT_MODEL = "qwen3:4b-instruct"

OLLAMA_URL = "http://127.0.0.1:11434"

FRAME_INTERVAL = 5


# ==========================================
# 2. OLLAMA API CONNECTION
# ==========================================

def ollama_request(endpoint, payload):

    request = Request(
        OLLAMA_URL + endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:

        with urlopen(request, timeout=600) as response:

            return json.loads(
                response.read().decode("utf-8")
            )

    except HTTPError as error:

        details = error.read().decode(
            "utf-8",
            errors="replace"
        )

        raise RuntimeError(
            f"Ollama HTTP error {error.code}: {details}"
        )

    except URLError as error:

        raise RuntimeError(
            f"Could not connect to Ollama: {error.reason}"
        )


# ==========================================
# 3. EXTRACT VIDEO FRAMES
# ==========================================

def extract_frames(video_path, video_output):

    frames_dir = video_output / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    # Remove old frames to prevent stale images
    for old_frame in frames_dir.glob("frame_*s.jpg"):
        old_frame.unlink()

    video = cv2.VideoCapture(str(video_path))

    if not video.isOpened():
        raise RuntimeError("Could not open video.")

    fps = video.get(cv2.CAP_PROP_FPS)
    total_frames = video.get(cv2.CAP_PROP_FRAME_COUNT)

    duration = total_frames / fps if fps > 0 else 0

    print(f"Duration: {duration:.2f} seconds")
    print(f"FPS: {fps:.2f}")

    frame_paths = []

    try:

        for second in range(
            0,
            int(duration) + 1,
            FRAME_INTERVAL
        ):

            video.set(
                cv2.CAP_PROP_POS_MSEC,
                second * 1000
            )

            success, frame = video.read()

            if success:

                frame_path = (
                    frames_dir / f"frame_{second}s.jpg"
                )

                if cv2.imwrite(str(frame_path), frame):
                    frame_paths.append(frame_path)

                    print(f"Frame extracted: {second}s")

    finally:
        video.release()

    if not frame_paths:
        raise RuntimeError("No video frames extracted.")

    return frame_paths, duration


# ==========================================
# 4. EXTRACT AUDIO
# ==========================================

def extract_audio(video_path, video_output):

    audio_path = video_output / "audio.wav"

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(audio_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(
            "FFmpeg audio extraction failed:\n"
            + result.stderr[-2000:]
        )

    if not audio_path.exists():
        raise RuntimeError("Audio file was not created.")

    print("Audio extracted successfully.")

    return audio_path


# ==========================================
# 5. TRANSCRIBE AUDIO
# ==========================================

def transcribe_audio(audio_path, video_output):

    print("\nLoading Whisper Base model...")

    model = WhisperModel(
        WHISPER_MODEL,
        device="cpu",
        compute_type="int8"
    )

    print("Transcribing Hindi-English audio...\n")

    try:

        segments, info = model.transcribe(
            str(audio_path),
            language="hi",
            task="transcribe",
            beam_size=5,
            vad_filter=False,
            condition_on_previous_text=False,
            initial_prompt=(
                "Hindi and English mixed gaming commentary. "
                "Preserve English gaming terms, streamer reactions "
                "and common gaming expressions."
            )
        )

        transcript_lines = []

        for segment in segments:

            text = segment.text.strip()

            if text:

                line = (
                    f"[{segment.start:.1f}s - "
                    f"{segment.end:.1f}s] {text}"
                )

                transcript_lines.append(line)
                print(line)

    finally:

        del model
        gc.collect()

    transcript = "\n".join(transcript_lines)

    transcript_path = video_output / "transcript.txt"

    transcript_path.write_text(
        transcript,
        encoding="utf-8"
    )

    print("\nDetected language:", info.language)
    print("Transcript saved.")

    return transcript


# ==========================================
# 6. ANALYSE FRAMES ONE BY ONE
# ==========================================

def analyze_frames(frame_paths):

    print("\nConnecting to Qwen3-VL...")
    print("Analysing frames individually...")
    print("Only one image will be sent per request.\n")

    all_results = []

    for index, frame_path in enumerate(
        frame_paths,
        start=1
    ):

        print(
            f"\nAnalysing frame {index}/{len(frame_paths)}: "
            f"{frame_path.name}"
        )

        image_data = base64.b64encode(
            frame_path.read_bytes()
        ).decode("utf-8")

        timestamp = frame_path.stem.replace(
            "frame_", ""
        )

        prompt = f"""
You are analysing a gaming YouTube Short.

This image was extracted at {timestamp}.

Describe only what is actually visible.

1. What is happening in the screenshot?
2. What gameplay elements are visible?
3. What streamer reactions or text overlays are visible?
4. What details could help create a gaming caption?

ACCURACY RULES:

- Never invent game names or streamer identities.
- Never assume a kill or victory.
- Do not guess unclear objects.
- Distinguish streamer camera footage from gameplay.
- Do not treat text overlays as proof of an event.
- Mention uncertainty when necessary.
- Keep your answer concise.
"""

        payload = {
            "model": VISION_MODEL,
            "prompt": prompt,
            "images": [image_data],
            "stream": False,
            "think": False,
            "keep_alive": 0,
            "options": {
                "num_predict": 220,
                "temperature": 0.2
            }
        }

        try:

            result = ollama_request(
                "/api/generate",
                payload
            )

            description = result.get(
                "response", ""
            ).strip()

            if not description:
                description = "No visual description returned."

            frame_result = (
                f"\nFRAME: {frame_path.name}\n"
                f"{description}\n"
            )

            all_results.append(frame_result)

            print(description)

        except Exception as error:

            print("Frame analysis failed:", error)

            all_results.append(
                f"\nFRAME: {frame_path.name}\n"
                f"Analysis failed: {error}\n"
            )

        finally:
            # Release temporary image data
            del image_data
            gc.collect()

    analysis = "\n".join(all_results)

    if not analysis.strip():
        raise RuntimeError("No visual analysis generated.")

    print("\nVisual analysis completed.")

    return analysis


# ==========================================
# 7. GENERATE YOUTUBE CONTENT
# ==========================================

def generate_content(transcript, visual_analysis):

    print("\nConnecting to Qwen3 Instruct...")
    print("Combining speech and visual information...")

    system_prompt = """
You are a professional YouTube Shorts gaming content strategist.

You receive an automatic speech transcript and visual analysis.

Both sources may contain AI mistakes.

STRICT ACCURACY RULES:

- Never invent game names or streamer identities.
- Never invent kills, victories, glitches or outcomes.
- Never assume a game genre without evidence.
- Treat the transcript as potentially inaccurate.
- Treat visual AI descriptions as potentially inaccurate.
- Do not treat a text overlay as proof of an event.
- Do not convert a visual guess into a confirmed fact.
- Avoid misleading clickbait.
- When uncertain, describe the clip generally.
- Use natural, engaging English.

GENERATE EXACTLY SIX SECTIONS:

1. FIVE CLICKABLE TITLES
Provide five short and engaging titles.

2. BEST TITLE
Choose the strongest title.

3. VIDEO DESCRIPTION
Write an engaging and accurate description.

4. HASHTAGS
Provide 6 to 8 relevant hashtags.

5. PINNED COMMENT
Write one interesting question for viewers.

6. ON-SCREEN CAPTIONS
Provide three short caption hooks.

Complete every section.
Return only the final content.
"""

    user_prompt = f"""
Analyse this gaming YouTube Short using both sources.

===== SPEECH TRANSCRIPT =====

{transcript}

===== VISUAL FRAME ANALYSIS =====

{visual_analysis}

Use only reasonably supported details.

Do not invent missing context.
Avoid uncertain statements.

Create all six requested sections.

/no_think
"""

    payload = {
        "model": TEXT_MODEL,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        "think": False,
        "stream": False,
        "keep_alive": 0,
        "options": {
            "temperature": 0.3,
            "num_predict": 1200
        }
    }

    result = ollama_request(
        "/api/chat",
        payload
    )

    message = result.get("message", {})

    content = message.get(
        "content", ""
    ).strip()

    if "</think>" in content:
        content = content.rsplit(
            "</think>", 1
        )[-1].strip()

    if not content:
        raise RuntimeError(
            "Text AI returned an empty response."
        )

    return content


# ==========================================
# 8. PROCESS ONE VIDEO
# ==========================================

def process_video(video_path):

    print("\n" + "=" * 55)
    print("PROCESSING:", video_path.name)
    print("=" * 55)

    video_output = OUTPUT_DIR / video_path.stem

    video_output.mkdir(
        parents=True,
        exist_ok=True
    )

    # Step 1: Extract frames
    print("\n[1/5] Extracting video frames...")

    frame_paths, duration = extract_frames(
        video_path,
        video_output
    )

    # Step 2: Extract audio
    print("\n[2/5] Extracting audio...")

    audio_path = extract_audio(
        video_path,
        video_output
    )

    # Step 3: Transcribe speech
    print("\n[3/5] Transcribing audio...")

    transcript = transcribe_audio(
        audio_path,
        video_output
    )

    # Step 4: Analyse images sequentially
    print("\n[4/5] Understanding video frames...")

    visual_analysis = analyze_frames(
        frame_paths
    )

    visual_path = (
        video_output / "visual_analysis.txt"
    )

    visual_path.write_text(
        visual_analysis,
        encoding="utf-8"
    )

    # Step 5: Generate content
    print("\n[5/5] Generating YouTube content...")

    content = generate_content(
        transcript,
        visual_analysis
    )

    content_path = (
        video_output / "youtube_content.txt"
    )

    content_path.write_text(
        content,
        encoding="utf-8"
    )

    print("\n" + "=" * 55)
    print("VIDEO PROCESSING COMPLETED!")
    print("=" * 55)

    print("\nGENERATED YOUTUBE CONTENT:\n")
    print(content)

    print("\nAll files saved in:")
    print(video_output)


# ==========================================
# 9. MAIN PROGRAM
# ==========================================

def main():

    INBOX_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    videos = sorted(
        path
        for path in INBOX_DIR.iterdir()
        if (
            path.is_file()
            and path.suffix.lower() == ".mp4"
        )
    )

    if not videos:

        print("\nNo MP4 videos found in Shorts_Inbox.")
        print("Put a video in the inbox folder first.")
        return

    print("\nSHORTSAI - LOCAL AI PROCESSOR")
    print("Videos found:", len(videos))

    successful = 0
    failed = 0

    for video in videos:

        try:

            process_video(video)
            successful += 1

        except Exception as error:

            failed += 1

            print("\nPROCESSING FAILED:", video.name)
            print(type(error).__name__, error)

    print("\n" + "=" * 55)
    print("INBOX PROCESSING FINISHED")
    print("Successful videos:", successful)
    print("Failed videos:", failed)
    print("=" * 55)


if __name__ == "__main__":
    main()
