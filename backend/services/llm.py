import os
import json
import hashlib
import urllib.request
from typing import Dict, Any, Type, Optional
from openai import OpenAI
from pydantic import BaseModel

# Cache Directory Configuration
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")
os.makedirs(CACHE_DIR, exist_ok=True)


class LLMClient:
    def __init__(self):
        # --- Local Ollama config ---
        self.ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
        self.ollama_client = OpenAI(base_url=self.ollama_base_url, api_key="ollama")

        # --- Hosted Gemini fallback config ---
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.gemini_model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

        # Decide once per request (LLMClient is instantiated fresh per /analyse call),
        # not once per individual LLM call, to avoid repeating the health check 3x.
        self.provider = self._select_provider()
        print(f"LLMClient initialized — using provider: {self.provider}")

    def _is_ollama_available(self) -> bool:
        """Quick reachability check for a local Ollama server (2s timeout)."""
        try:
            health_url = self.ollama_base_url.rsplit("/v1", 1)[0] + "/api/tags"
            req = urllib.request.Request(health_url)
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                return resp.status == 200
        except Exception:
            return False

    def _select_provider(self) -> str:
        if self._is_ollama_available():
            return "ollama"
        if self.gemini_api_key:
            return "gemini"
        raise RuntimeError(
            "No LLM provider available: Ollama is not reachable at "
            f"{self.ollama_base_url} and GEMINI_API_KEY is not set. "
            "Set GEMINI_API_KEY as an environment variable to use the hosted fallback."
        )

    def _get_cache_path(self, system_prompt: str, user_prompt: str) -> str:
        # Include provider in the cache key — Ollama and Gemini responses
        # should not be treated as interchangeable/cached against each other.
        combined = f"provider:{self.provider}|sys:{system_prompt}|usr:{user_prompt}"
        hash_key = hashlib.md5(combined.encode("utf-8")).hexdigest()
        return os.path.join(CACHE_DIR, f"{hash_key}.json")

    def _get_cached_response(self, system_prompt: str, user_prompt: str) -> Optional[dict]:
        cache_file = self._get_cache_path(system_prompt, user_prompt)
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r") as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error reading cache: {e}")
        return None

    def _save_cache_response(self, system_prompt: str, user_prompt: str, data: dict):
        cache_file = self._get_cache_path(system_prompt, user_prompt)
        try:
            with open(cache_file, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error writing cache: {e}")

    def generate_json(self, system_prompt: str, user_prompt: str, schema_class: Type[BaseModel]) -> dict:
        """
        Queries either local Ollama or hosted Gemini (whichever was selected at
        init) to generate a JSON response matching the given pydantic schema.
        Includes caching and a single correction retry on schema failure.
        """
        cached = self._get_cached_response(system_prompt, user_prompt)
        if cached is not None:
            return cached

        try:
            if self.provider == "ollama":
                parsed_json = self._call_ollama(system_prompt, user_prompt, schema_class)
            else:
                parsed_json = self._call_gemini(system_prompt, user_prompt, schema_class)

            schema_class.model_validate(parsed_json)
            self._save_cache_response(system_prompt, user_prompt, parsed_json)
            return parsed_json

        except Exception as e:
            raise ValueError(f"LLM ({self.provider}) failed after retry: {e}")

    # ------------------------------------------------------------------
    # Ollama path — same behavior as before, just extracted into its own method
    # ------------------------------------------------------------------
    def _call_ollama(self, system_prompt: str, user_prompt: str, schema_class: Type[BaseModel]) -> dict:
        schema_json_dict = schema_class.model_json_schema()
        schema_json_str = json.dumps(schema_json_dict, indent=2)

        enhanced_system_prompt = (
            f"{system_prompt}\n\n"
            f"You MUST return your output as a single, valid JSON object matching this schema:\n"
            f"{schema_json_str}\n\n"
            f"Do not include any chat prefix, suffix, or markdown code block markers (like ```json). "
            f"Output ONLY raw valid JSON."
        )
        messages = [
            {"role": "system", "content": enhanced_system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        def call(msgs):
            response = self.ollama_client.chat.completions.create(
                model=self.ollama_model,
                messages=msgs,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema_class.__name__,
                        "schema": schema_json_dict,
                        "strict": True
                    }
                },
                temperature=0.1,
                timeout=200.0
            )
            return json.loads(response.choices[0].message.content)

        try:
            return call(messages)
        except Exception as e:
            print(f"Ollama first attempt failed ({e}). Retrying with correction message...")
            correction_messages = messages + [
                {"role": "assistant", "content": "I apologize, let me fix the format."},
                {
                    "role": "user",
                    "content": f"The previous response failed schema validation. Error: {str(e)}. "
                               f"Please output ONLY valid JSON matching this schema:\n{schema_json_str}"
                }
            ]
            return call(correction_messages)

    # ------------------------------------------------------------------
    # Gemini path — new hosted fallback
    # ------------------------------------------------------------------
    def _call_gemini(self, system_prompt: str, user_prompt: str, schema_class: Type[BaseModel]) -> dict:
        import google.generativeai as genai

        genai.configure(api_key=self.gemini_api_key)
        model = genai.GenerativeModel(
            model_name=self.gemini_model_name,
            system_instruction=system_prompt
        )

        # Passing the Pydantic class directly (not model_json_schema()) lets the
        # SDK handle nested-model conversion internally, avoiding $defs/$ref
        # compatibility issues that structured-output APIs often choke on.
        generation_config = {
            "temperature": 0.1,
            "response_mime_type": "application/json",
            "response_schema": schema_class,
        }

        def call(prompt_text):
            response = model.generate_content(
                prompt_text,
                generation_config=generation_config,
                request_options={"timeout": 200}
            )
            return json.loads(response.text)

        try:
            return call(user_prompt)
        except Exception as e:
            print(f"Gemini first attempt failed ({e}). Retrying with correction message...")
            correction_prompt = (
                f"{user_prompt}\n\n"
                f"NOTE: A previous attempt failed schema validation with error: {str(e)}. "
                f"Ensure your output strictly matches the required JSON schema."
            )
            return call(correction_prompt)
