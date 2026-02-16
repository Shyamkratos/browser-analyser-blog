"""AI-powered extraction of extension names/IDs from scraped HTML."""

import json
import os
from pathlib import Path
from typing import Any, Optional

from src.database.models import ExtensionMention, ExtensionIdType, DataCompleteness
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AIAgentScraper:
    """
    Uses an LLM (Claude/GPT) to extract extension data from HTML.
    Expects prompt template with {{ $json.data }} placeholder; injects HTML and parses JSON.
    """

    def __init__(
        self,
        prompt_path: Optional[Path] = None,
        output_dir: Optional[Path] = None,
    ):
        project_root = Path(__file__).resolve().parents[2]
        self.prompt_path = prompt_path or project_root / "config" / "ai-extraction-prompt.txt"
        self.output_dir = output_dir or project_root / "data" / "raw" / "extension-mentions"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def load_prompt(self) -> str:
        """Load the extraction prompt template."""
        if not self.prompt_path.exists():
            raise FileNotFoundError(f"Prompt file not found: {self.prompt_path}")
        return self.prompt_path.read_text(encoding="utf-8")

    def build_prompt(self, html_content: str) -> str:
        """Replace {{ $json.data }} with actual HTML content."""
        template = self.load_prompt()
        return template.replace("{{ $json.data }}", html_content)

    async def call_llm(self, prompt: str) -> str:
        """
        Call LLM API (Anthropic/OpenAI). Override or set env for API keys.
        Returns raw response text for parsing.
        """
        import os
        api_key = os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("No ANTHROPIC_API_KEY or OPENAI_API_KEY; returning empty extraction")
            return '{"extensions":[],"metadata":{"total_found":0}}'

        # Prefer Anthropic Claude
        if os.getenv("ANTHROPIC_API_KEY"):
            return await self._call_anthropic(prompt, api_key)
        return await self._call_openai(prompt, api_key)

    async def _call_anthropic(self, prompt: str, api_key: str) -> str:
        """Call Anthropic Claude API."""
        try:
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=api_key)
            msg = await client.messages.create(
                model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
                max_tokens=8192,
                messages=[{"role": "user", "content": prompt}],
            )
            text = msg.content[0].text if msg.content else ""
            return self._extract_json_from_response(text) or text
        except Exception as e:
            logger.exception("Anthropic API error: %s", e)
            return '{"extensions":[],"metadata":{"total_found":0}}'

    async def _call_openai(self, prompt: str, api_key: str) -> str:
        """Call OpenAI API."""
        import os
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=api_key)
            resp = await client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o"),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=8192,
            )
            text = resp.choices[0].message.content or ""
            return self._extract_json_from_response(text) or text
        except Exception as e:
            logger.exception("OpenAI API error: %s", e)
            return '{"extensions":[],"metadata":{"total_found":0}}'

    def _extract_json_from_response(self, text: str) -> Optional[str]:
        """Try to find a JSON object in the response (between ```json and ``` or raw)."""
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            return text[start:end].strip()
        if "```" in text:
            start = text.index("```") + 3
            end = text.index("```", start)
            return text[start:end].strip()
        text = text.strip()
        if text.startswith("{") and text.endswith("}"):
            return text
        return None

    def parse_extraction(self, raw: str) -> list[ExtensionMention]:
        """Parse LLM JSON response into list of ExtensionMention."""
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            logger.warning("Failed to parse extraction JSON: %s", e)
            return []
        extensions = data.get("extensions") or []
        mentions: list[ExtensionMention] = []
        for ext in extensions:
            try:
                mention = self._to_mention(ext)
                if mention:
                    mentions.append(mention)
            except Exception as e:
                logger.warning("Skip extension entry %s: %s", ext, e)
        return mentions

    def _to_mention(self, ext: dict[str, Any]) -> Optional[ExtensionMention]:
        """Convert one extension dict to ExtensionMention."""
        name = ext.get("name")
        if not name:
            return None
        ext_id = ext.get("extension_id")
        id_type = ext.get("extension_id_type", "unknown")
        try:
            id_type_enum = ExtensionIdType(id_type)
        except ValueError:
            id_type_enum = ExtensionIdType.UNKNOWN
        completeness = ext.get("data_completeness", "minimal")
        try:
            completeness_enum = DataCompleteness(completeness)
        except ValueError:
            completeness_enum = DataCompleteness.MINIMAL
        return ExtensionMention(
            extension_id=ext_id or None,
            extension_id_type=id_type_enum,
            name=name,
            browser=ext.get("browser"),
            installs=ext.get("installs"),
            data_completeness=completeness_enum,
            needs_chrome_id_lookup=ext.get("needs_chrome_id_lookup", False),
            needs_firefox_uuid_lookup=ext.get("needs_firefox_uuid_lookup", False),
            campaign=ext.get("campaign"),
            name_match_confidence=ext.get("name_match_confidence"),
            description_keywords=ext.get("description_keywords") or [],
            search_strategies=ext.get("search_strategies") or [],
        )

    async def extract_from_html(self, html_content: str, source_url: Optional[str] = None) -> list[ExtensionMention]:
        """Build prompt, call LLM, parse and return extension mentions."""
        prompt = self.build_prompt(html_content)
        raw = await self.call_llm(prompt)
        mentions = self.parse_extraction(raw)
        if source_url:
            mentions = [m.model_copy(update={"source_url": source_url}) for m in mentions]
        return mentions
