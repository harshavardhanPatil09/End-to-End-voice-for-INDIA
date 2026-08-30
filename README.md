# Antigravity Voice
 END to END Voice for INDIA
> Local-first Hinglish voice assistant prototype: mic → STT → LLM → TTS → speaker.

## Overview

Antigravity Voice is a prototype that captures microphone audio, transcribes Hinglish speech using a local Faster-Whisper STT, forwards text to a local LLM (via an OpenAI-compatible Ollama endpoint), synthesizes a spoken response with Kokoro TTS, and plays it back — all wired together using the `pipecat-ai` pipeline.

The project emphasizes local/edge-first models and low-latency conversational turns tuned for Indian users (Hindi/Hinglish with romanized responses).

## Features
- Real-time voice activity detection (Silero VAD).
- Transcription using Faster-Whisper (multilingual, configured for Hindi).
- Local LLM connectivity via Ollama's OpenAI-compatible API.
- Streaming synthesis with Kokoro TTS.
- Simple pipeline wiring in `main.py`.

## Repository Files
- [main.py](main.py) — pipeline wiring and runtime entrypoint.
- [requirements.txt](requirements.txt) — Python dependencies.
- [setup_and_run.bat](setup_and_run.bat) — Windows helper to create a `venv` and install dependencies.
- `venv/` — optional local virtual environment (not committed normally).

## Prerequisites
- Python 3.8 or newer.
- Windows / Linux / macOS with audio input/output drivers configured.
- `pip` available in your Python environment.
- PyAudio or equivalent audio backend (installed by `pipecat-ai` extras; platform-specific build tools may be required).
- A running Ollama server (if you want local LLM inference) with the model referenced in `main.py`.

Recommended: GPU with CUDA for faster Whisper and TTS models, but the code is configured to fall back to CPU.

## Quick Start (Windows)

1. Open a PowerShell terminal in the project folder.
2. Run the included setup script:

```powershell
.
setup_and_run.bat
```

3. Start Ollama (example):

```powershell
# ensure ollama is running and the desired model is available
ollama run qwen2.5:1.5b-instruct
```

4. Activate the virtual environment and run the app:

```powershell
venv\Scripts\activate
python main.py
```

## Quick Start (cross-platform manual)

```bash
python -m venv venv
source venv/bin/activate   # macOS / Linux
# or: venv\Scripts\activate (Windows PowerShell)
pip install -r requirements.txt
# start ollama locally with the model referenced in main.py
python main.py
```

## Configuration

Most runtime options are defined in `main.py`:
- Change the STT model and language in `WhisperSTTService.Settings` (for example, `model="base"`, `language=Language.HI`).
- Point the LLM service to a different base URL or model by editing `OpenAILLMService` settings (`base_url`, `api_key`, `settings.model`).
- Adjust VAD sensitivity in `VADParams(start_secs, stop_secs)`.
- Choose a different Kokoro voice in `KokoroTTSService.Settings.voice`.

Recommend: externalize these into a `config.yaml` or environment variables for production or repeated experimentation.

## How it works (high-level)

1. `LocalAudioTransport` captures microphone audio and applies `SileroVADAnalyzer` to detect speech segments.
2. Detected audio is sent to `WhisperSTTService` for transcription.
3. Transcribed text is appended to an `LLMContext` aggregator and sent to the LLM via `OpenAILLMService` (configured to use Ollama's OpenAI-compatible endpoint).
4. The LLM's streaming text output is converted to audio by `KokoroTTSService` and played back by the audio transport.
5. Conversation context is maintained (user + assistant messages) by `LLMContextAggregatorPair`.

## Troubleshooting

- Ollama connection errors: ensure the server is running and the `base_url` in `main.py` matches (default `http://localhost:11434/v1`).
- Model not found in Ollama: verify you started Ollama with the model name used in `OpenAILLMService.Settings.model`.
- Audio capture / playback issues: confirm your system microphone and speakers are accessible and that any native audio dependencies (e.g., PortAudio/PyAudio build tools) are installed.
- Slow performance on CPU: consider using GPU-backed models or smaller models for lower latency.

## Development

1. Create a branch for changes.
2. Use the included virtual environment and install deps from `requirements.txt`.
3. Add tests or a simple harness if you modify pipeline components.

Suggested files to add for a more complete project:
- `.gitignore` (ignore `venv/`, `__pycache__/`, model checkpoints)
- `config.yaml` or `.env` for runtime options
- `README.md` (this file)

## Security & Privacy

The project is designed to be local-first. If you run Ollama locally and use local models for STT and TTS, audio and conversation data can remain on-device. If you change the `OpenAILLMService` to hit remote OpenAI endpoints, be aware that text data will be sent to external services.

## Contributing

Contributions are welcome. Please open issues for bugs and feature requests. For code changes, add tests and open a pull request with a description of your changes.

## License

This repository does not include a license file. Add a `LICENSE` if you want to specify terms.

---
Generated README for the Antigravity Voice prototype. Edit `main.py` to tune models and endpoints as needed.
