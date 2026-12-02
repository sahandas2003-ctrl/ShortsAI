
import os
from faster_whisper import WhisperModel

def transcribe_audio(audio_path):
    if not os.path.isfile(audio_path):
        print("ERROR: Audio file not found!")
        return

    print("\nLoading Whisper AI model...")
    print("First run may download the model. Please wait.")

    try:
        # Lightweight local model for CPU
        model = WhisperModel(
            "base",
            device="cpu",
            compute_type="int8"
        )

        print("\nTranscribing audio...")

        segments, info = model.transcribe(
             audio_path,
    language="hi",
    task="transcribe",
    beam_size=5,
    vad_filter=False,
    condition_on_previous_text=False,
    initial_prompt="This is Hindi-English mixed gaming commentary. Keep English words in English and Hindi words in Devanagari. Preserve gaming terms and streamer names."
        )

        transcript_lines = []

        for segment in segments:
            start = int(segment.start)
            end = int(segment.end)
            text = segment.text.strip()

            if text:
                line = f"[{start}s - {end}s] {text}"
                transcript_lines.append(line)
                print(line)

        os.makedirs("transcripts", exist_ok=True)

        filename = os.path.splitext(
            os.path.basename(audio_path)
        )[0] + ".txt"

        output_path = os.path.join("transcripts", filename)

        with open(output_path, "w", encoding="utf-8") as file:
            file.write("\n".join(transcript_lines))

        print("\n===== TRANSCRIPTION COMPLETE =====")
        print("Detected language:", info.language)
        print("Saved transcript:", output_path)

    except Exception as error:
        print("\nTranscription failed:", error)


if __name__ == "__main__":
    audio_path = input(
        "\nEnter the full path of your WAV audio: "
    ).strip().strip('"')

    transcribe_audio(audio_path)
