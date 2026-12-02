
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "Shorts_Output"

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen3:4b-instruct"


def read_file(path, limit):

    if not path.is_file():
        raise FileNotFoundError(f"Missing file: {path}")

    content = path.read_text(encoding="utf-8").strip()

    if not content:
        raise ValueError(f"Empty file: {path}")

    if len(content) > limit:
        content = content[:limit] + "\n[Content shortened]"

    return content


def ask_ai(transcript, visual, content):

    system_prompt = """
You are ShortsAI's evidence-based quality auditor.

Your task is to check generated YouTube Shorts content
against the supplied transcript and visual analysis.

IMPORTANT LIMITATIONS:

1. You cannot watch the original video.
2. The transcript may contain speech recognition errors.
3. The visual analysis may contain AI-generated mistakes.
4. Two AI reports agreeing does NOT prove a fact.
5. A text overlay does not prove that an event happened.
6. Never assume a game, location, identity, kill, victory,
   successful shot, or gameplay outcome without evidence.
7. Do not treat missing evidence as proof that something
   did not happen.
8. Do not contradict details explicitly mentioned in the
   supplied visual analysis.
9. If reports conflict, explain the conflict.
10. Keep creative wording unless it makes a misleading
    factual claim.

EVIDENCE RULES:

- Every factual issue must include an evidence_reference.
- Use a frame timestamp or transcript reference when possible.
- Include a short evidence_excerpt copied from the reports.
- If no supporting evidence exists, write:
  "No supporting evidence found in supplied reports."
- Do not invent timestamps, quotations, or frame numbers.
- Visual analysis is AI-reported evidence, not verified truth.
- Clearly distinguish supported, unsupported and uncertain claims.

SAFER ALTERNATIVES:

- Never replace an unsupported claim with another guess.
- Prefer neutral wording.
- Example:
  "A streamer reacts during an intense gaming moment."
- If a safe replacement cannot be suggested, write:
  "Remove this claim."

Return valid JSON only, using this exact structure:

{
  "issues": [
    {
      "section": "Description",
      "claim": "Claim being checked",
      "reason": "Why the claim is unsupported or misleading",
      "evidence_reference": "Frame 10s or transcript",
      "evidence_excerpt": "Short exact excerpt from supplied reports",
      "safer_alternative": "Neutral replacement",
      "severity": "high"
    }
  ],
  "manual_checks": [
    "Something a human must verify in the original video"
  ],
  "supported_details": [
    {
      "detail": "A detail mentioned in the generated content",
      "evidence_reference": "Frame 5s",
      "evidence_excerpt": "Short excerpt from supplied reports"
    }
  ],
  "contradictions": [
    {
      "claim": "Claim being checked",
      "conflict": "What the supplied reports say differently",
      "evidence_reference": "Relevant frame or transcript reference"
    }
  ],
  "summary": "Brief quality assessment"
}

RULES:

- Maximum four items in each list.
- Keep explanations concise.
- Use severity: high, medium or low.
- Do not invent evidence.
- If a section has no findings, return an empty list.
- Return JSON only. No Markdown fences.
"""

    user_prompt = f"""
AUDIT THIS YOUTUBE SHORTS PACKAGE.

TRANSCRIPT:
{transcript}

TIMESTAMPED VISUAL ANALYSIS:
{visual}

GENERATED YOUTUBE CONTENT:
{content}

Check every factual claim in the generated content.

Pay special attention to:
- Game names
- Streamer names
- Gameplay events
- Kills and victories
- Locations and vehicles
- Reactions and dialogue
- Titles and descriptions
- Hashtags that imply factual information

IMPORTANT:
If the visual report mentions a parking lot, vehicle,
red X, or another object at a timestamp, do not claim
that the visual report contains no such evidence.

However, remember that the visual report itself may
be inaccurate. A human must verify it against the
original video.

Return the required JSON.

/no_think
"""

    payload = {
        "model": MODEL,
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
        "format": "json",
        "options": {
            "temperature": 0.1,
            "num_ctx": 4096,
            "num_predict": 900
        }
    }

    request = Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=300) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        return result.get(
            "message", {}
        ).get("content", "").strip()

    except HTTPError as error:
        details = error.read().decode(
            "utf-8",
            errors="replace"
        )

        raise RuntimeError(
            f"Ollama error {error.code}: {details}"
        )

    except URLError as error:
        raise RuntimeError(
            f"Ollama connection failed: {error.reason}"
        )


def parse_audit(raw_result):

    if not raw_result:
        raise ValueError("AI returned an empty audit.")

    start = raw_result.find("{")
    end = raw_result.rfind("}")

    if start == -1 or end <= start:
        raise ValueError("JSON object not found.")

    audit = json.loads(raw_result[start:end + 1])

    required_lists = [
        "issues",
        "manual_checks",
        "supported_details",
        "contradictions"
    ]

    for key in required_lists:
        if not isinstance(audit.get(key), list):
            raise ValueError(
                f"Invalid or missing JSON section: {key}"
            )

    if not isinstance(audit.get("summary"), str):
        raise ValueError("Invalid audit summary.")

    return audit


def check_video(folder):

    print("\n" + "=" * 50)
    print("QUALITY CHECK:", folder.name)
    print("=" * 50)

    transcript = read_file(
        folder / "transcript.txt", 3000
    )

    visual = read_file(
        folder / "visual_analysis.txt", 6000
    )

    content = read_file(
        folder / "youtube_content.txt", 4000
    )

    print("\nAuditing generated content...")
    print("Checking evidence references and contradictions...")

    raw_result = ask_ai(
        transcript,
        visual,
        content
    )

    raw_path = folder / "quality_report_raw.txt"

    raw_path.write_text(
        raw_result,
        encoding="utf-8"
    )

    try:
        audit = parse_audit(raw_result)

        formatted = json.dumps(
            audit,
            indent=2,
            ensure_ascii=False
        )

        issue_count = len(audit["issues"])
        contradiction_count = len(audit["contradictions"])

        parse_status = "JSON parsed successfully."

    except (ValueError, json.JSONDecodeError) as error:

        formatted = (
            "AUDIT COULD NOT BE VALIDATED.\n\n"
            + raw_result
        )

        issue_count = "Unknown"
        contradiction_count = "Unknown"

        parse_status = (
            f"JSON validation failed: {error}"
        )

    # AI auditing is advisory. Never automatically approve.
    status = "REVIEW REQUIRED"

    report = f"""
SHORTSAI - EVIDENCE-BASED QUALITY REPORT

VIDEO: {folder.name}

FINAL STATUS: {status}

POTENTIAL ISSUES: {issue_count}

POTENTIAL CONTRADICTIONS: {contradiction_count}

PARSING STATUS: {parse_status}

IMPORTANT LIMITATIONS:

1. This report is generated by AI.
2. The auditor cannot independently watch the original video.
3. The transcript may contain recognition errors.
4. The visual analysis may contain hallucinations.
5. Evidence references point to AI-generated reports,
   not independently verified facts.
6. Human review is mandatory before publishing.

========================================
AUDIT RESULTS
========================================

{formatted}

========================================
HUMAN REVIEW CHECKLIST
========================================

[ ] Watch the complete original video.
[ ] Verify the game and streamer identity.
[ ] Verify important gameplay events.
[ ] Check the transcript and captions.
[ ] Check title, description and hashtags.
[ ] Approve manually before publishing.

FINAL DECISION: HUMAN REVIEW REQUIRED
"""

    report_path = folder / "quality_report.txt"
    status_path = folder / "review_status.txt"

    report_path.write_text(
        report,
        encoding="utf-8"
    )

    status_path.write_text(
        status,
        encoding="utf-8"
    )

    print("\n" + report)

    print("\nSaved quality report:")
    print(report_path)

    print("\nReview status:")
    print(status_path)


def main():

    if not OUTPUT_DIR.is_dir():
        print("Shorts_Output folder not found.")
        return

    folders = [
        p for p in OUTPUT_DIR.iterdir()
        if (
            p.is_dir()
            and (p / "transcript.txt").is_file()
            and (p / "visual_analysis.txt").is_file()
            and (p / "youtube_content.txt").is_file()
        )
    ]

    if not folders:
        print("No completed videos found.")
        return

    print("\nSHORTSAI - EVIDENCE-BASED QUALITY CONTROL")
    print("Videos found:", len(folders))

    for folder in sorted(folders):

        try:
            check_video(folder)

        except Exception as error:
            print("\nQUALITY CHECK FAILED:", folder.name)
            print(type(error).__name__, error)

    print("\nQuality checks finished.")


if __name__ == "__main__":
    main()
