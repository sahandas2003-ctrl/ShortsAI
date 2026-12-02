
import sys
import time
import subprocess

from pathlib import Path

# ==========================================
# PROJECT SETTINGS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

SCRIPTS_DIR = BASE_DIR / "scripts"
INBOX_DIR = BASE_DIR / "Shorts_Inbox"
OUTPUT_DIR = BASE_DIR / "Shorts_Output"

PROCESSOR = SCRIPTS_DIR / "process_inbox.py"

# Import the existing quality checker
sys.path.insert(0, str(SCRIPTS_DIR))

from quality_check import check_video


# ==========================================
# MAIN PIPELINE
# ==========================================

def main():

    print("\n" + "=" * 55)
    print("SHORTSAI - COMPLETE AI PIPELINE")
    print("=" * 55)

    videos = sorted(
        path for path in INBOX_DIR.iterdir()
        if path.is_file()
        and path.suffix.lower() == ".mp4"
    )

    if not videos:
        print("\nNo MP4 files found in Shorts_Inbox.")
        return

    print("\nVideos waiting for processing:", len(videos))

    # Record start time to avoid auditing stale results
    start_time = time.time()

    # --------------------------------------
    # STAGE 1: PROCESS VIDEOS
    # --------------------------------------

    print("\nSTAGE 1: VIDEO AND AI ANALYSIS")
    print("-" * 55)

    process_result = subprocess.run(
        [sys.executable, str(PROCESSOR)],
        cwd=str(BASE_DIR)
    )

    if process_result.returncode != 0:
        print("\nVideo processor exited with an error.")
        print("Quality checking will be skipped.")
        return

    # --------------------------------------
    # STAGE 2: QUALITY CONTROL
    # --------------------------------------

    print("\nSTAGE 2: AI QUALITY CONTROL")
    print("-" * 55)

    successful_audits = 0
    failed_audits = 0

    for video in videos:

        video_folder = OUTPUT_DIR / video.stem

        required_files = [
            video_folder / "transcript.txt",
            video_folder / "visual_analysis.txt",
            video_folder / "youtube_content.txt"
        ]

        # Only audit complete outputs created by this run
        if not all(path.is_file() for path in required_files):
            print(
                "\nSkipping incomplete output:",
                video.name
            )
            failed_audits += 1
            continue

        content_file = (
            video_folder / "youtube_content.txt"
        )

        if content_file.stat().st_mtime < start_time - 2:
            print(
                "\nSkipping old output:",
                video.name
            )
            failed_audits += 1
            continue

        print("\nAuditing:", video.name)

        try:
            check_video(video_folder)
            successful_audits += 1

        except Exception as error:
            print("Audit failed:", error)
            failed_audits += 1

    # --------------------------------------
    # FINAL SUMMARY
    # --------------------------------------

    print("\n" + "=" * 55)
    print("SHORTSAI PIPELINE FINISHED")
    print("=" * 55)

    print("Videos discovered:", len(videos))
    print("Successful audits:", successful_audits)
    print("Failed or skipped audits:", failed_audits)

    print("\nReview your generated content in:")
    print(OUTPUT_DIR)

    print("\nIMPORTANT:")
    print("All generated content requires human review.")
    print("Nothing has been published to YouTube.")


if __name__ == "__main__":
    main()
