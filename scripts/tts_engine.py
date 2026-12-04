import os

import pyttsx3


def generate_tts_offline(text, output_path):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    engine = pyttsx3.init()
    # Configure voice properties for professional natural pacing
    engine.setProperty('rate', 165)
    engine.save_to_file(text, output_path)
    engine.runAndWait()
    print(f"Offline TTS audio successfully saved to {output_path}")

if __name__ == "__main__":
    script_text = (
        "Welcome back to Faceless Studio AI! Today, we are looking at five new GitHub repositories "
        "every AI developer should know. Number one: LangChain, building applications with LLMs "
        "through composability. Number two: Llama Index, the ultimate data framework for your AI apps. "
        "Number three: Stable Diffusion Web UI by Automatic1111 for powerful image generation. "
        "Number four: Ollama, running large language models locally with ease. "
        "And number five: ComfyUI, the modular node-based backend for diffusion models. "
        "Make sure to subscribe for more AI developer insights!"
    )
    generate_tts_offline(script_text, "output/voiceover.mp3")
