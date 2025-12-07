"""Claude Code CLI provider - uses local claude CLI with Max subscription."""

import asyncio
import json
import subprocess
from dataclasses import dataclass

import structlog

logger = structlog.get_logger()


@dataclass
class ClaudeCodeResponse:
    """Response from Claude Code CLI."""

    content: str
    model: str = "claude-opus-4-5"
    success: bool = True
    error: str | None = None


class ClaudeCodeProvider:
    """Provider that uses Claude Code CLI for LLM calls.

    This leverages the user's Claude Max subscription via the CLI,
    avoiding the need for an ANTHROPIC_API_KEY.

    Usage:
        provider = ClaudeCodeProvider()
        response = await provider.generate("Extract obligations from: ...")
    """

    def __init__(
        self,
        model: str = "opus",
        timeout: int = 120,
        max_tokens: int = 4096,
    ):
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens
        self._verify_cli()

    def _verify_cli(self) -> None:
        """Verify claude CLI is available."""
        try:
            result = subprocess.run(
                ["claude", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode != 0:
                raise RuntimeError("Claude CLI not available")
            logger.info("claude_code_provider_ready", version=result.stdout.strip())
        except FileNotFoundError:
            raise RuntimeError(
                "Claude CLI not found. Install: https://claude.ai/download"
            )

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> ClaudeCodeResponse:
        """Generate response using Claude Code CLI.

        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt (prepended to prompt)

        Returns:
            ClaudeCodeResponse with content or error
        """
        # Combine system prompt if provided
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n---\n\n{prompt}"

        logger.info(
            "claude_code_calling",
            prompt_length=len(full_prompt),
            model=self.model,
        )

        try:
            # Run claude CLI in print mode (-p)
            # --model flag to specify model (opus, sonnet, etc)
            cmd = [
                "claude",
                "-p",  # Print mode (non-interactive)
                "--model", self.model,
                full_prompt,
            ]

            # Run async via subprocess
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=self.timeout,
                )
            except asyncio.TimeoutError:
                process.kill()
                return ClaudeCodeResponse(
                    content="",
                    success=False,
                    error=f"Timeout after {self.timeout}s",
                )

            if process.returncode != 0:
                error_msg = stderr.decode().strip() if stderr else "Unknown error"
                logger.error("claude_code_error", error=error_msg)
                return ClaudeCodeResponse(
                    content="",
                    success=False,
                    error=error_msg,
                )

            content = stdout.decode().strip()
            logger.info(
                "claude_code_success",
                response_length=len(content),
            )

            return ClaudeCodeResponse(
                content=content,
                model=f"claude-{self.model}",
                success=True,
            )

        except Exception as e:
            logger.error("claude_code_exception", error=str(e))
            return ClaudeCodeResponse(
                content="",
                success=False,
                error=str(e),
            )

    async def extract_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> dict | list | None:
        """Generate and parse JSON response.

        Args:
            prompt: Prompt that should return JSON
            system_prompt: Optional system prompt

        Returns:
            Parsed JSON or None on error
        """
        # Add JSON instruction
        json_prompt = f"{prompt}\n\nRespond ONLY with valid JSON, no markdown or explanation."

        response = await self.generate(json_prompt, system_prompt)

        if not response.success:
            return None

        # Try to parse JSON from response
        content = response.content

        # Handle markdown code blocks
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        try:
            return json.loads(content.strip())
        except json.JSONDecodeError as e:
            logger.error("json_parse_error", error=str(e), content=content[:200])
            return None
