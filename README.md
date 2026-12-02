# ShortsAI

**Analyse. Create. Review.**

ShortsAI is an experimental, local-first AI assistant that helps analyse gaming videos and prepare content for YouTube Shorts.

The project combines video processing, speech recognition, computer vision, and AI-assisted content generation.

Our long-term goal is to build a reusable, provider-independent workflow that can work with different AI models and compatible AI assistants.

## Features

### Currently implemented

- Video properties and frame extraction
- Audio extraction using FFmpeg
- Speech transcription using Faster-Whisper
- AI-powered visual frame analysis
- YouTube title and description generation
- Hashtag and content generation
- Experimental AI-assisted quality review
- Automatic input-folder monitoring
- Human review before publishing

### Planned features

- Support for multiple AI providers
- Provider-independent architecture
- Portable ShortsAI AI skill
- Desktop application
- Automated testing
- Improved evidence-based quality control

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Core application |
| OpenCV | Video and frame processing |
| FFmpeg | Audio extraction |
| Faster-Whisper | Speech transcription |
| Ollama | Local AI model integration |
| Qwen3-VL 2B Instruct | Visual analysis |
| Qwen3 4B Instruct | Text generation and review |

## Requirements

- Windows 10 or Windows 11
- Python 3.12
- FFmpeg
- Ollama
- Sufficient RAM and CPU resources
- Internet connection for initial dependency and model downloads

## Installation

### 1. Clone the repository

```powershell
git clone YOUR_REPOSITORY_URL
cd ShortsAI
```

Replace `YOUR_REPOSITORY_URL` with the repository URL after publication.

### 2. Create a virtual environment

```powershell
py -3.12 -m venv .venv
```

### 3. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Install external tools

Install FFmpeg and Ollama separately.

Verify that both commands work:

```powershell
ffmpeg -version
ollama --version
```

### 5. Download the required AI models

```powershell
ollama pull qwen3-vl:2b-instruct
ollama pull qwen3:4b-instruct
```

### 6. Add videos

Place your video files inside:

```text
Shorts_Inbox/
```

### 7. Run the pipeline

```powershell
.\.venv\Scripts\python.exe .\scripts\run_pipeline.py
```

To monitor the input folder automatically:

```powershell
.\.venv\Scripts\python.exe .\scripts\watch_inbox.py
```

Press `Ctrl + C` to stop the folder monitor.

## Output Structure

Processed videos are saved inside:

```text
Shorts_Output/
```

Each processed video can contain:

- Extracted video frames
- Extracted audio
- Speech transcript
- Visual analysis
- Generated YouTube content
- Quality review report
- Review status

## Quality and Safety

ShortsAI is an experimental assistant. AI-generated content may contain inaccurate information.

The quality review is advisory and must not replace human verification.

Before publishing:

- Watch the original video.
- Verify important events and details.
- Review generated titles, descriptions, and hashtags.
- Check captions and transcripts.
- Approve the final content yourself.

ShortsAI does not automatically publish videos to YouTube.

## Project Architecture

The current prototype uses Ollama directly for AI operations.

Future development aims to separate:

- Core video-processing workflow
- AI provider integrations
- Reusable AI skill instructions
- User interface
- Configuration and testing

This separation will help make ShortsAI portable across different AI models and assistants.

## Privacy

Do not commit private videos, generated personal data, credentials, API keys, or local model files.

The repository's `.gitignore` excludes local environments, media files, generated outputs, and runtime state.

## Project Status

**Experimental - Under Active Development**

ShortsAI is currently a working prototype. Its architecture, testing, documentation, and provider-independent design are still being improved.

## Contributing

Suggestions, bug reports, and contributions are welcome as the project develops.

Contribution guidelines will be added before the first stable release.

---

**ShortsAI - Analyse. Create. Review.**

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
