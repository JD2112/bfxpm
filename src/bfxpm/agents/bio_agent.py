from dataclasses import dataclass
from typing import List, Dict
import os
from bfxpm.ai_client import AIClient
from bfxpm.ai_config import AIConfig
from bfxpm.safety import SafetyLayer


@dataclass
class ModelOutput:
    content: str


def _create_gemini_model(model_id: str, api_key: str):
    try:
        import smolagents
        from google import genai
    except ImportError as e:
        raise RuntimeError(
            'Missing AI dependency. Install optional AI extras with: pip install "bfxpm[ai]"'
        ) from e

    class GoogleGenAIModel(smolagents.Model):
        """Custom smolagents wrapper for the google-genai SDK."""

        def __init__(self, model_id: str, api_key: str, **kwargs):
            super().__init__(model_id=model_id, **kwargs)
            self.client = genai.Client(api_key=api_key)

        def generate(self, messages: List[Dict[str, str]], stop_sequences: List[str] = None, **kwargs) -> ModelOutput:
            contents = []
            for m in messages:
                role = "user" if m["role"] == "user" else "model"
                contents.append({"role": role, "parts": [{"text": m["content"]}]})

            response = self.client.models.generate_content(
                model=self.model_id,
                contents=contents,
                config={"stop_sequences": stop_sequences} if stop_sequences else None
            )
            return ModelOutput(content=response.text)

    return GoogleGenAIModel(model_id=model_id, api_key=api_key)


class BioAssistant:
    def __init__(self, config: AIConfig, client: AIClient):
        self.config = config
        self.client = client
        self.safety = SafetyLayer(config)

        if config.provider == "gemini":
            self.model = _create_gemini_model(model_id=config.model, api_key=config.get_api_key("gemini"))
        else:
            try:
                from smolagents import LiteLLMModel
            except ImportError as e:
                raise RuntimeError(
                    'Missing AI dependency. Install optional AI extras with: pip install "bfxpm[ai]"'
                ) from e

            api_key = config.get_api_key()
            if api_key:
                env_map = {
                    "openai": "OPENAI_API_KEY",
                    "anthropic": "ANTHROPIC_API_KEY",
                    "groq": "GROQ_API_KEY",
                    "mistral": "MISTRAL_API_KEY"
                }
                env_var = env_map.get(config.provider)
                if env_var:
                    os.environ[env_var] = api_key

            prefix_map = {
                "ollama": "ollama_chat/",
                "openai": "openai/",
                "anthropic": "anthropic/",
                "groq": "groq/",
                "mistral": "mistral/"
            }
            prefix = prefix_map.get(config.provider, "")
            model_kwargs = {"model_id": f"{prefix}{config.model}"}
            if api_key:
                model_kwargs["api_key"] = api_key
            if config.api_base:
                model_kwargs["api_base"] = config.api_base
            self.model = LiteLLMModel(**model_kwargs)

    def run(self, prompt: str):
        """Runs the agent with SafetyLayer-backed tools only (no unguarded base tools)."""
        try:
            from smolagents import CodeAgent
        except ImportError as e:
            raise RuntimeError(
                'Missing AI dependency. Install optional AI extras with: pip install "bfxpm[ai]"'
            ) from e

        from bfxpm.agents.tools import create_bio_tools

        tools = create_bio_tools(self.safety)
        agent = CodeAgent(
            tools=tools,
            model=self.model,
            add_base_tools=False
        )

        contextual_prompt = (
            f"Context: You are the BfxPM AI Assistant. Current Project: {self.config.project_dir}\n"
            f"User Query: {prompt}"
        )

        try:
            return agent.run(contextual_prompt)
        except Exception as e:
            return f"Agent Error: {str(e)}"
