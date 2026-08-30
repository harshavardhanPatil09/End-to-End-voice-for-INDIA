import asyncio
import os
import sys

from loguru import logger
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.services.whisper.stt import WhisperSTTService
from pipecat.services.kokoro.tts import KokoroTTSService
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.transports.local.audio import LocalAudioTransport, LocalAudioTransportParams
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import EndFrame
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.transcriptions.language import Language

async def main():
    logger.info("Initializing LocalAudioTransport with Silero VAD...")
    # The Antigravity secret sauce: stop_secs=0.5, start_secs=0.2
    # This configuration triggers voice activity detection quickly and cuts off smoothly
    transport = LocalAudioTransport(
        LocalAudioTransportParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_enabled=True,
            vad_analyzer=SileroVADAnalyzer(params=VADParams(start_secs=0.2, stop_secs=0.5))
        )
    )

    logger.info("Loading STT: FasterWhisper (base multilingual)...")
    # Configured to expect Hindi language natively, handling Hinglish naturally
    stt = WhisperSTTService(
        device="cpu", # Fallback to CPU to avoid missing CUDA/cuBLAS drivers
        settings=WhisperSTTService.Settings(
            model="base", # Upgraded to base for much better accuracy
            language=Language.HI,
            no_speech_prob=0.85 # Less aggressive filtering of short or quiet speech
        )
    )

    logger.info("Loading LLM: Ollama backend via OpenAI API compat layer...")
    # Connects to the local Ollama server over port 11434
    llm = OpenAILLMService(
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        settings=OpenAILLMService.Settings(
            model="qwen2.5:1.5b-instruct" # adjust model name to match what you pulled in Ollama (e.g., qwen2.5)
        )
    )

    # Core System Prompt defined by the user
    context = LLMContext(
        messages=[
            {
                "role": "system",
                "content": """you are the assistant of yash. you are natively dealing with indian people so try to answer them in hindi or english if user is speaing in egnlish, the response should always in romanized letters. keep the asnwer short helpfull and more like conversation."""
            }
        ]
    )
    
    context_aggregator = LLMContextAggregatorPair(context=context)

    logger.info("Loading TTS: Kokoro-82M (English/Hindi voice)...")
    # Using local kokoro-82m model for TTS
    tts = KokoroTTSService(
        settings=KokoroTTSService.Settings(
            voice="hf_alpha" # Hindi Female (hf) voice
        )
    )

    logger.info("Building the Pipeline...")
    # Setting up the pipeline logic integrating mic -> STT -> Agent -> TTS -> Spk
    pipeline = Pipeline(
        [
            transport.input(),               # Mic Input (Handled by PyAudio)
            stt,                             # STT (FasterWhisper)
            context_aggregator.user(),       # Insert user text into conversation context
            llm,                             # LLM generating streaming response
            tts,                             # TTS synthesizes speech from the stream
            transport.output(),              # Speaker Output (Handled by PyAudio)
            context_aggregator.assistant(),  # Insert assistant text into conversation context
        ]
    )

    # By setting allow_interruptions to False temporarily, we prevent the agent from cutting itself off if the mic picks up speaker echo
    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            allow_interruptions=False,
            enable_metrics=True,
        )
    )

    runner = PipelineRunner()

    logger.info("Pipeline ready! Start speaking in Hinglish...")
    try:
        await runner.run(task)
    except KeyboardInterrupt:
        logger.info("Shutting down the pipeline...")
        await task.queue_frames([EndFrame()])

if __name__ == "__main__":
    asyncio.run(main())
