# Antigravity Voice — End-to-End Voice for INDIA

> Local-first, real-time Hinglish voice assistant prototype: **Microphone → Silero VAD → Faster-Whisper STT → Ollama LLM → Kokoro TTS → Speaker**, orchestrated with `pipecat-ai`.

---

## Overview

**Antigravity Voice** (`End-to-End-voice-for-INDIA`) is a Python CLI voice-assistant prototype built on the [`pipecat-ai`](https://github.com/pipecat-ai/pipecat) frame-processing pipeline. It captures live microphone audio, detects speech boundaries locally using Silero VAD, transcribes Hindi/Hinglish speech with Faster-Whisper, generates short romanized conversational replies via a local Ollama LLM (`qwen2.5:1.5b-instruct`) over an OpenAI-compatible API, and synthesizes spoken responses with Kokoro-82M (`hf_alpha` Hindi female voice) back to the system speaker.

All speech recognition, language modeling, and speech synthesis run locally on-device by default, keeping audio and conversation history private without requiring cloud API keys.

---

## Problem Statement

Most voice assistants rely on cloud-hosted STT, LLM, and TTS APIs, which introduces:

- **Latency & connectivity dependency:** Round-trip network calls degrade conversational responsiveness and fail offline.
- **Privacy exposure:** Raw microphone audio and transcripts are transmitted to third-party servers.
- **Poor Hinglish support:** Many pipelines assume monolingual English or pure Devanagari Hindi, struggling with code-switched Indian English/Hindi speech and romanized Hinglish responses.

---

## Proposed Solution

`main.py` wires a fully local, streaming audio pipeline using `pipecat-ai`:

1. **Fast local turn detection:** `LocalAudioTransport` pairs PyAudio microphone/speaker I/O with `SileroVADAnalyzer` (`start_secs=0.2`, `stop_secs=0.5`) for responsive voice activity detection.
2. **Hindi/Hinglish transcription:** `WhisperSTTService` (Faster-Whisper `base` model on CPU) is configured with `language=Language.HI` and `no_speech_prob=0.85` to handle Hindi and Hinglish speech without aggressively dropping short or quiet utterances.
3. **Local conversational LLM:** `OpenAILLMService` connects to a local Ollama server (`http://localhost:11434/v1`) running `qwen2.5:1.5b-instruct`, guided by a system prompt instructing the assistant to reply in short, conversational, romanized Hindi or English.
4. **Local Hindi-capable TTS:** `KokoroTTSService` synthesizes streaming LLM text using the `hf_alpha` voice.
5. **Echo-safe turn taking:** `PipelineTask` sets `allow_interruptions=False` to prevent the microphone from cutting off the assistant when speaker output leaks back into the mic, while `enable_metrics=True` enables pipeline metrics logging.

---

## Key Features

- **Local-first end-to-end voice pipeline** via `pipecat-ai` (`Pipeline`, `PipelineTask`, `PipelineRunner`).
- **Real-time Voice Activity Detection (VAD)** using `SileroVADAnalyzer` (`start_secs=0.2`, `stop_secs=0.5`).
- **Multilingual Faster-Whisper STT** (`model="base"`, `device="cpu"`, `language=Language.HI`, `no_speech_prob=0.85`).
- **Local LLM integration** via `OpenAILLMService` pointed at Ollama (`http://localhost:11434/v1`, `qwen2.5:1.5b-instruct`).
- **Multi-turn conversation memory** managed by `LLMContext` and `LLMContextAggregatorPair` (`.user()` and `.assistant()`).
- **Streaming speech synthesis** using `KokoroTTSService` with the `hf_alpha` Hindi female voice.
- **Structured terminal logging** powered by `loguru`.
- **Windows quick-setup batch script** ([setup_and_run.bat](setup_and_run.bat)) for creating a virtual environment and installing dependencies.

---

## Screenshots and Visual Walkthrough

> [!NOTE]
> **No GUI / Web Interface:** This repository is a headless terminal/audio CLI application (`main.py`) using `LocalAudioTransport` (PyAudio) for direct microphone and speaker I/O. It does **not** include a web frontend, HTTP server, or desktop GUI, so there are no browser or UI screens to capture.
>
> Additionally, runtime terminal execution could not be captured in the current environment because Python is not installed on the host system (only the Windows Store stub is present). Once Python 3.8+ and Ollama are available, running `python main.py` outputs `loguru` initialization logs for VAD, Whisper STT, Ollama LLM, Kokoro TTS, and the ready prompt (`Pipeline ready! Start speaking in Hinglish...`).

---

## System Architecture

### High-Level Pipeline Architecture

```mermaid
flowchart LR
    Mic["Microphone (PyAudio)"] --> TransportIn["LocalAudioTransport.input() + SileroVADAnalyzer"]
    TransportIn --> STT["WhisperSTTService (Faster-Whisper base, HI, CPU)"]
    STT --> UserAgg["LLMContextAggregatorPair.user()"]
    UserAgg --> Context[("LLMContext (System Prompt + History)")]
    Context --> LLM["OpenAILLMService (Ollama API Compat)"]
    LLM <--> Ollama["Local Ollama Server (localhost:11434/v1, qwen2.5:1.5b-instruct)"]
    LLM --> TTS["KokoroTTSService (voice: hf_alpha)"]
    TTS --> TransportOut["LocalAudioTransport.output()"]
    TransportOut --> Speaker["Speaker (PyAudio)"]
    TransportOut --> AsstAgg["LLMContextAggregatorPair.assistant()"]
    AsstAgg --> Context
```

### Component Communication (Turn Lifecycle)

```mermaid
sequenceDiagram
    participant U as User (Mic / Speaker)
    participant T as LocalAudioTransport + SileroVAD
    participant S as WhisperSTTService
    participant C as LLMContextAggregatorPair
    participant L as OpenAILLMService (Ollama)
    participant K as KokoroTTSService

    U->>T: Speak in Hindi / Hinglish
    Note over T: VAD triggers (start_secs=0.2, stop_secs=0.5)
    T->>S: Speech audio frames
    S->>C: Transcribed user text (user aggregator)
    C->>L: Updated LLMContext messages
    L-->>K: Streaming romanized text tokens
    K-->>T: Synthesized audio frames (hf_alpha)
    T-->>U: Play audio response on speaker
    T->>C: Assistant response frames (assistant aggregator)
```

### Runtime & Deployment Architecture

```mermaid
flowchart TB
    subgraph Host["Local Host Machine (Windows / Linux / macOS)"]
        subgraph Hardware["Audio Hardware (PyAudio)"]
            MicDev["Microphone Input"]
            SpkDev["Speaker Output"]
        end

        subgraph PyApp["Python Runtime (venv / main.py)"]
            Transport["LocalAudioTransport + SileroVADAnalyzer"]
            Pipe["Pipecat Pipeline & PipelineTask"]
            Ctx["LLMContext & LLMContextAggregatorPair"]
            STT["WhisperSTTService (CPU)"]
            TTS["KokoroTTSService"]
            LLMClient["OpenAILLMService"]
        end

        subgraph OllamaProc["Ollama Local Server (Port 11434)"]
            API["OpenAI-Compatible API (/v1)"]
            Model["qwen2.5:1.5b-instruct"]
        end
    end

    MicDev --> Transport
    Transport --> SpkDev
    Transport <--> Pipe
    Pipe <--> STT
    Pipe <--> Ctx
    Pipe <--> LLMClient
    Pipe <--> TTS
    LLMClient <-->|HTTP localhost:11434/v1| API
    API <--> Model
```

---

## Application Workflow

The execution flow inside `main()` in [main.py](main.py) initializes each service sequentially, assembles the `Pipeline`, and runs it asynchronously until interrupted:

```mermaid
flowchart TD
    Start["asyncio.run(main())"] --> InitTransport["Initialize LocalAudioTransport + SileroVADAnalyzer (0.2s start / 0.5s stop)"]
    InitTransport --> InitSTT["Load WhisperSTTService (base, cpu, HI, no_speech_prob=0.85)"]
    InitSTT --> InitLLM["Configure OpenAILLMService (http://localhost:11434/v1, qwen2.5:1.5b-instruct)"]
    InitLLM --> InitCtx["Create LLMContext (system prompt) & LLMContextAggregatorPair"]
    InitCtx --> InitTTS["Load KokoroTTSService (voice=hf_alpha)"]
    InitTTS --> BuildPipe["Assemble Pipeline & PipelineTask (allow_interruptions=False, enable_metrics=True)"]
    BuildPipe --> RunLoop["PipelineRunner.run(task) — Listen & Process Turns"]
    RunLoop -->|Ctrl+C / KeyboardInterrupt| Shutdown["Queue EndFrame() & Exit"]
```

### Data-Processing Frame Flow

```mermaid
flowchart LR
    RawAudio["Raw Mic Audio"] -->|SileroVADAnalyzer| SpeechSeg["Speech Segments (0.2s start / 0.5s stop)"]
    SpeechSeg -->|WhisperSTTService| HinglishText["Hindi / Hinglish Transcript"]
    HinglishText -->|context_aggregator.user()| PromptMsgs["LLMContext Messages"]
    PromptMsgs -->|OpenAILLMService| RomanText["Romanized Streaming Text"]
    RomanText -->|KokoroTTSService| SynthAudio["Synthesized Speech (hf_alpha)"]
    SynthAudio -->|transport.output()| Playback["Speaker Playback"]
    SynthAudio -->|context_aggregator.assistant()| HistoryUpdate["Append to LLMContext"]
```

---

## Technology Stack

Dependencies declared in [requirements.txt](requirements.txt) (unpinned; latest compatible versions installed at setup time):

| Layer | Technology / Package | Role in Repository |
|---|---|---|
| **Orchestration** | `pipecat-ai[local,silero,faster-whisper,openai,kokoro]` | Frame-based audio pipeline, transport, VAD, STT, LLM, and TTS integrations |
| **Audio I/O** | `LocalAudioTransport` (PyAudio via `[local]` extra) | Captures microphone audio and plays synthesized audio to speakers |
| **VAD** | `SileroVADAnalyzer` (`[silero]` extra) | Detects speech start (`0.2s`) and stop (`0.5s`) |
| **STT** | `WhisperSTTService` (`[faster-whisper]` extra) | Local Faster-Whisper `base` model on CPU with `Language.HI` |
| **LLM Client** | `OpenAILLMService` (`[openai]` extra) | Sends chat context to Ollama's OpenAI-compatible `/v1` endpoint |
| **LLM Runtime** | Ollama (`qwen2.5:1.5b-instruct`) | External local LLM server listening on `http://localhost:11434/v1` |
| **TTS** | `KokoroTTSService` (`[kokoro]` extra) | Local Kokoro-82M speech synthesis using `hf_alpha` |
| **Logging** | `loguru` | Structured console logging for pipeline startup and shutdown |
| **Runtime** | Python `asyncio` | Asynchronous execution of the pipeline runner |

---

## Project Directory Structure

```text
End-to-End-voice-for-INDIA/
├── .gitignore           # Excludes venv/, __pycache__/, *.pyc, .env, .pytest_cache/, *.log
├── README.md            # Project documentation
├── main.py              # Async pipeline entrypoint (VAD -> STT -> LLM -> TTS)
├── requirements.txt     # Python package dependencies
└── setup_and_run.bat    # Windows batch helper to create venv and install requirements
```

---

## Prerequisites

- **Python:** 3.8 or newer with `venv` and `pip` available.
- **Audio Hardware & Drivers:** Working microphone and speaker/headset, plus native audio dependencies required by PyAudio (e.g., PortAudio on Linux/macOS; prebuilt wheels or Visual C++ Build Tools on Windows if needed).
- **Ollama:** Installed locally and running with the target model pulled (default in [main.py](main.py): `qwen2.5:1.5b-instruct`).
- **Hardware:** Runs on CPU by default (`device="cpu"` in `WhisperSTTService`). A CUDA-capable GPU is optional if you modify `device` for faster inference.

---

## Installation and Setup

### Windows (Batch Script)

1. Open PowerShell or Command Prompt in the repository root.
2. Run [setup_and_run.bat](setup_and_run.bat):

```powershell
.\setup_and_run.bat
```

This creates `venv/`, activates it, and runs `pip install -r requirements.txt`.

### Cross-Platform (Manual)

```bash
python -m venv venv

# Windows (PowerShell)
venv\Scripts\Activate.ps1

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

---

## Configuration & Environment Variables

Currently, **no `.env` file or `os.getenv()` configuration loader is implemented** in [main.py](main.py) (although `.env` is listed in [.gitignore](.gitignore)). All runtime parameters are configured directly in [main.py](main.py):

| Component | Parameter | Current Value in `main.py` | Location |
|---|---|---|---|
| **VAD** | `start_secs` / `stop_secs` | `0.2` / `0.5` | `SileroVADAnalyzer(params=VADParams(...))` |
| **STT** | `device` | `"cpu"` | `WhisperSTTService(...)` |
| **STT** | `model` / `language` / `no_speech_prob` | `"base"` / `Language.HI` / `0.85` | `WhisperSTTService.Settings(...)` |
| **LLM** | `api_key` | `"ollama"` | `OpenAILLMService(...)` |
| **LLM** | `base_url` | `"http://localhost:11434/v1"` | `OpenAILLMService(...)` |
| **LLM** | `model` | `"qwen2.5:1.5b-instruct"` | `OpenAILLMService.Settings(...)` |
| **TTS** | `voice` | `"hf_alpha"` | `KokoroTTSService.Settings(...)` |
| **Pipeline** | `allow_interruptions` / `enable_metrics` | `False` / `True` | `PipelineParams(...)` |

To change the persona or language behavior, edit the system message inside `LLMContext(messages=[...])` in [main.py](main.py).

---

## Running Locally

1. **Start Ollama and ensure the model is available:**

```bash
ollama run qwen2.5:1.5b-instruct
```

> [!TIP]
> [setup_and_run.bat](setup_and_run.bat) prints `ollama run qwen` in its completion message, while [main.py](main.py) specifically requests `qwen2.5:1.5b-instruct`. Make sure the model name in Ollama matches `OpenAILLMService.Settings.model` in [main.py](main.py).

2. **Activate the virtual environment and start the assistant:**

```powershell
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
python main.py
```

```bash
# macOS / Linux
source venv/bin/activate
python main.py
```

3. **Interact:** Wait for `Pipeline ready! Start speaking in Hinglish...` in the console, then speak into your microphone. Press `Ctrl+C` to trigger `KeyboardInterrupt` and queue `EndFrame()` for shutdown.

---

## AI/ML Pipeline Details

- **Voice Activity Detection (`SileroVADAnalyzer`):** Segments continuous microphone input into speech turns using a `0.2s` start threshold and `0.5s` stop threshold.
- **Speech-to-Text (`WhisperSTTService`):** Uses Faster-Whisper `base` on CPU with `Language.HI` and `no_speech_prob=0.85` to tolerate short or quiet Hinglish phrases.
- **Language Model (`OpenAILLMService` + Ollama):** Uses `qwen2.5:1.5b-instruct` with a system prompt instructing the model to act as Yash's assistant, answer Indian users in Hindi or English, always output **romanized letters**, and keep replies short and conversational.
- **Context Management (`LLMContextAggregatorPair`):** Appends user transcriptions before the LLM stage and assistant responses after `transport.output()` so multi-turn history is preserved.
- **Text-to-Speech (`KokoroTTSService`):** Streams synthesized audio using Kokoro-82M's `hf_alpha` voice.

---

## Testing and Validation

- **Automated tests:** There is currently **no test suite** (`tests/` directory, `pytest`, or CI workflow) in this repository.
- **Manual verification:** After installing dependencies and starting Ollama, verify end-to-end operation by running `python main.py`, confirming all four stages (`LocalAudioTransport`, `WhisperSTTService`, `OpenAILLMService`, `KokoroTTSService`) initialize without error in `loguru` output, and testing a spoken Hinglish turn.

---

## Security & Privacy Considerations

- **Local-first data flow:** When running with the default `http://localhost:11434/v1` Ollama endpoint, Faster-Whisper on CPU, and Kokoro TTS locally, audio and conversation transcripts remain on your machine.
- **External endpoint risk:** If you change `OpenAILLMService` `base_url` and `api_key` to point to a remote/cloud OpenAI-compatible provider, transcribed user speech will be sent over the network.
- **Secrets hygiene:** Never commit real API keys into `main.py` if switching to a remote provider; load them from `.env` (already listed in [.gitignore](.gitignore)) instead. The placeholder `api_key="ollama"` in `main.py` is only a dummy value required by the OpenAI client interface for local Ollama.

---

## Known Limitations

- **No barge-in / interruptions:** `allow_interruptions=False` is set in `PipelineParams` to avoid speaker echo triggering false interruptions; users must wait for the assistant to finish speaking.
- **CPU-bound STT:** `WhisperSTTService` is hardcoded to `device="cpu"`, which increases transcription latency compared to CUDA.
- **Hardcoded configuration:** Model names, endpoints, VAD thresholds, and system prompts are hardcoded in [main.py](main.py) rather than externalized to `.env` or a config file.
- **Unpinned dependencies:** [requirements.txt](requirements.txt) does not pin package versions, which may cause breaking changes across future `pipecat-ai` releases.
- **Minor script discrepancies:** [main.py](main.py) imports `os` and `sys` without using them, and [setup_and_run.bat](setup_and_run.bat) references `ollama run qwen` in its help text instead of `qwen2.5:1.5b-instruct`.
- **No automated tests or license file:** The repository lacks unit/integration tests and a `LICENSE` file.

---

## Future Improvements

- Externalize configuration (`OLLAMA_BASE_URL`, `LLM_MODEL`, `WHISPER_DEVICE`, `KOKORO_VOICE`, VAD thresholds) via environment variables / `.env`.
- Pin dependency versions in [requirements.txt](requirements.txt) or adopt `pyproject.toml`.
- Enable acoustic echo cancellation (AEC) so `allow_interruptions=True` can be used safely for natural barge-in.
- Add unit tests for pipeline configuration and mock-based integration tests.
- Add a `LICENSE` file to clarify open-source usage terms.

---

## Contributing

1. Fork the repository and create a feature branch.
2. Set up a local virtual environment and test your changes against a running Ollama instance.
3. Avoid committing `venv/`, `.env`, or log files (covered by [.gitignore](.gitignore)).
4. Open a pull request with a clear description of your changes and how you tested them.

---

## License

No `LICENSE` file is currently included in this repository. Add a `LICENSE` file if you intend to distribute or accept contributions under specific open-source terms.
