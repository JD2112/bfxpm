import os
from typing import Optional, List, Dict, Any
from bfxpm.ai_config import AIConfig
from bfxpm.utils import console

class AIClient:
    def __init__(self, config: AIConfig):
        self.config = config
        self._genai_client = None

    def get_genai_client(self):
        """Returns the initialized Google GenAI Client (Lazy Import)."""
        if self._genai_client:
            return self._genai_client

        if self.config.provider == "gemini":
            api_key = self.config.get_api_key("gemini")
            if not api_key:
                raise ValueError("Gemini API key not configured. Run 'bfxpm ai setup'.")
            
            try:
                from google import genai
            except ImportError as e:
                raise RuntimeError('Missing AI dependency. Install optional AI extras with: pip install "bfxpm[ai]"') from e
            self._genai_client = genai.Client(api_key=api_key)
            return self._genai_client
        
        return None

    def generate_response(self, messages: List[Dict[str, str]]) -> str:
        """Sends a conversation to the configured provider and returns the response string."""
        provider = self.config.provider
        model_name = self.config.model

        if provider == "ollama":
            try:
                import ollama
            except ImportError as e:
                raise RuntimeError('Missing AI dependency. Install optional AI extras with: pip install "bfxpm[ai]"') from e
            response = ollama.chat(model=model_name, messages=messages)
            return response['message']['content']
        
        elif provider == "gemini":
            client = self.get_genai_client()
            response = client.models.generate_content(
                model=model_name,
                contents=[m['content'] for m in messages]
            )
            return response.text
        
        else:
            # Use LiteLLM for OpenAI, Anthropic, etc.
            try:
                import litellm
            except ImportError as e:
                raise RuntimeError('Missing AI dependency. Install optional AI extras with: pip install "bfxpm[ai]"') from e
            api_key = self.config.get_api_key()
            if api_key:
                env_map = {
                    "openai": "OPENAI_API_KEY",
                    "anthropic": "ANTHROPIC_API_KEY",
                    "groq": "GROQ_API_KEY",
                    "mistral": "MISTRAL_API_KEY"
                }
                env_var = env_map.get(provider)
                if env_var:
                    os.environ[env_var] = api_key
            
            prefix_map = {
                "openai": "openai/",
                "anthropic": "anthropic/",
                "groq": "groq/",
                "mistral": "mistral/"
            }
            prefix = prefix_map.get(provider, "")
            kwargs: Dict[str, Any] = {
                "model": f"{prefix}{model_name}",
                "messages": messages,
            }
            if api_key:
                kwargs["api_key"] = api_key
            if self.config.api_base:
                kwargs["api_base"] = self.config.api_base
            response = litellm.completion(**kwargs)
            return response.choices[0].message.content

    def test_connection(self) -> bool:
        """Verifies connection to the local or cloud service."""
        try:
            if self.config.provider == "ollama":
                try:
                    import ollama
                except ImportError as e:
                    raise RuntimeError('Missing AI dependency. Install optional AI extras with: pip install "bfxpm[ai]"') from e
                ollama.list()
                return True
            elif self.config.provider == "gemini":
                client = self.get_genai_client()
                return client is not None
            elif self.config.provider == "custom":
                return bool(self.config.model)
            else:
                # Basic key check for others
                return self.config.get_api_key() is not None
        except Exception as e:
            console.print(f"[red]Connection Test Failed:[/red] {e}")
            return False
