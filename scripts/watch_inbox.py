
import sys
import json
import time
import hashlib

from pathlib import Path
from datetime import datetime, timezone


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

SCRIPTS_DIR = BASE_DIR / "scripts"
INBOX_DIR = BASE_DIR / "Shorts_Inbox"
OUTPUT_DIR = BASE_DIR / "Shorts_Output"
CONFIG_DIR = BASE_DIR / "config"

STATE_FILE = CONFIG_DIR / "watch_state.json"

POLL_INTERVAL = 3
STABLE_CHECKS = 3

# Allow imports from our existing scripts
sys.path.insert(0, str(SCRIPTS_DIR))

from process_inbox import process_video
from quality_check import check_video


# ==========================================
# 2. REMEMBER PROCESSED VIDEOS
# ==========================================

def load_state():

    if not STATE_FILE.exists():
        return {
            "completed": {},
            "failed": {}
        }

    try:
        data = json.loads(
            STATE_FILE.read_text(encoding="utf-8")
        )

        data.setdefault("completed", {})
        data.setdefault("failed", {})

        return data

    except (json.JSONDecodeError, OSError):

        print("WARNING: Could not read watcher state.")
        print("Starting with an empty processing history.")

        return {
            "completed": {},
            "failed": {}
        }


def save_state(state):

    CONFIG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_file = STATE_FILE.with_suffix(".tmp")

    temporary_file.write_text(
        json.dumps(state, indent=2),
        encoding="utf-8"
    )

    temporary_file.replace(STATE_FILE)


# ==========================================
# 3. IDENTIFY EACH VIDEO
# ==========================================

def get_file_hash(video_path):

    digest = hashlib.sha256()

    with open(video_path, "rb") as file:

        while True:

            chunk = file.read(1024 * 1024)

            if not chunk:
                break

            digest.update(chunk)

    return digest.hexdigest()


def outputs_are_current(video_path):

    folder = OUTPUT_DIR / video_path.stem

    required_files = [
        folder / "transcript.txt",
        folder / "visual_analysis.txt",
        folder / "youtube_content.txt",
        folder / "quality_report.txt",
        folder / "review_status.txt"
    ]

    if not all(path.is_file() for path in required_files):
        return False

    source_time = video_path.stat().st_mtime

    return all(
        path.stat().st_mtime >= source_time - 2
        for path in required_files
    )


# ==========================================
# 4. PROCESS A NEW VIDEO
# ==========================================

def process_new_video(video_path, fingerprint, state):

    print("\n" + "=" * 55)
    print("NEW VIDEO DETECTED")
    print("=" * 55)

    print("Video:", video_path.name)

    try:

        # Stage 1: Video and AI processing
        process_video(video_path)

        output_folder = OUTPUT_DIR / video_path.stem

        # Verify that all expected files exist
        required_files = [
            output_folder / "transcript.txt",
            output_folder / "visual_analysis.txt",
            output_folder / "youtube_content.txt"
        ]

        if not all(path.is_file() for path in required_files):
            raise RuntimeError(
                "Video processing did not create all required files."
            )

        # Stage 2: Quality control
        print("\nStarting AI quality control...")

        check_video(output_folder)

        report = output_folder / "quality_report.txt"
        status = output_folder / "review_status.txt"

        if not report.is_file() or not status.is_file():
            raise RuntimeError(
                "Quality report or review status was not created."
            )

        # Remember successful processing
        state["completed"][fingerprint] = {
            "filename": video_path.name,
            "processed_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "REVIEW REQUIRED"
        }

        state["failed"].pop(fingerprint, None)

        save_state(state)

        print("\nVIDEO COMPLETELY PROCESSED!")
        print("Review status: REVIEW REQUIRED")
        print("Output:", output_folder)

    except Exception as error:

        state["failed"][fingerprint] = {
            "filename": video_path.name,
            "failed_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "error": str(error)
        }

        save_state(state)

        print("\nPROCESSING FAILED:", video_path.name)
        print(type(error).__name__, error)

        print(
            "\nThis file will not be retried automatically. "
            "Correct the problem and reset its failed entry "
            "in config/watch_state.json to retry."
        )


# ==========================================
# 5. WATCH THE INBOX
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

    CONFIG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    state = load_state()

    previous_sizes = {}
    stable_counts = {}

    # Register videos that already have current output reports.
    for video in INBOX_DIR.glob("*"):

        if not video.is_file():
            continue

        if video.suffix.lower() != ".mp4":
            continue

        try:

            if outputs_are_current(video):

                fingerprint = get_file_hash(video)

                if fingerprint not in state["completed"]:

                    state["completed"][fingerprint] = {
                        "filename": video.name,
                        "status": "REVIEW REQUIRED",
                        "registered_at": datetime.now(
                            timezone.utc
                        ).isoformat()
                    }

                    print(
                        "Already processed; registering:",
                        video.name
                    )

        except OSError as error:
            print("Could not inspect:", video.name, error)

    save_state(state)

    print("\n" + "=" * 55)
    print("SHORTSAI - AUTOMATIC FOLDER WATCHER")
    print("=" * 55)

    print("\nWatching folder:")
    print(INBOX_DIR)

    print("\nPoll interval:", POLL_INTERVAL, "seconds")
    print("Previously completed videos:", len(state["completed"]))

    print("\nDrop a new MP4 into Shorts_Inbox.")
    print("Processing will begin after the file finishes copying.")

    print("\nPress CTRL + C to stop monitoring.")
    print("=" * 55)

    try:

        while True:

            videos = sorted(
                path for path in INBOX_DIR.iterdir()
                if (
                    path.is_file()
                    and path.suffix.lower() == ".mp4"
                )
            )

            for video in videos:

                try:

                    key = str(video.resolve())

                    current_size = video.stat().st_size

                    if current_size == 0:
                        continue

                    # Wait until file size and modification time
                    # remain stable for several polling cycles.
                    marker = (
                        current_size,
                        video.stat().st_mtime_ns
                    )

                    if previous_sizes.get(key) == marker:

                        stable_counts[key] = (
                            stable_counts.get(key, 0) + 1
                        )

                    else:

                        previous_sizes[key] = marker
                        stable_counts[key] = 0

                        continue

                    if stable_counts[key] < STABLE_CHECKS:
                        continue

                    fingerprint = get_file_hash(video)

                    if fingerprint in state["completed"]:
                        continue

                    if fingerprint in state["failed"]:
                        continue

                    # If completed outputs already exist and
                    # are newer than the source video, skip it.
                    if outputs_are_current(video):

                        state["completed"][fingerprint] = {
                            "filename": video.name,
                            "status": "REVIEW REQUIRED",
                            "registered_at": datetime.now(
                                timezone.utc
                            ).isoformat()
                        }

                        save_state(state)

                        print(
                            "\nExisting output detected. Skipping:",
                            video.name
                        )

                        continue

                    # Process the newly detected video
                    process_new_video(
                        video,
                        fingerprint,
                        state
                    )

                except OSError as error:

                    print(
                        "\nCould not inspect video:",
                        video.name,
                        error
                    )

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:

        print("\n\nShortsAI folder watcher stopped.")

        print("Your processed files are safe.")


if __name__ == "__main__":
    main()
