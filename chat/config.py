"""
Configuration management for the chat application.
All configuration values are loaded from environment variables.
The .env file is automatically loaded from the project root.
"""

import os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc


# Auto-load .env file from project root
def load_env_file():
    """Load .env file from project root if it exists."""
    try:
        from dotenv import load_dotenv
        current_dir = Path(__file__).parent
        project_root = current_dir.parent
        env_file = project_root / '.env'

        if env_file.exists():
            load_dotenv(env_file)
    except ImportError:
        pass

load_env_file()


@dataclass
class BedrockConfig:
    """Configuration for AWS Bedrock."""
    region_name: str = field(default_factory=lambda: os.getenv('AWS_REGION', 'us-east-1'))
    aws_access_key_id: Optional[str] = field(default_factory=lambda: os.getenv('AWS_ACCESS_KEY_ID'))
    aws_secret_access_key: Optional[str] = field(default_factory=lambda: os.getenv('AWS_SECRET_ACCESS_KEY'))
    default_model_id: str = field(
        default_factory=lambda: os.getenv('BEDROCK_MODEL_ID', 'us.anthropic.claude-3-7-sonnet-20250219-v1:0')
    )
    max_tokens: int = field(default_factory=lambda: _env_int('BEDROCK_MAX_TOKENS', 4096))
    temperature: float = field(default_factory=lambda: _env_float('BEDROCK_TEMPERATURE', 0.7))


@dataclass
class MCPConfig:
    """Configuration for MCP server."""
    command: str = field(default_factory=lambda: os.getenv('MCP_COMMAND', 'npx'))
    args: Optional[List[str]] = None
    env: Optional[Dict[str, str]] = None

    def __post_init__(self):
        if self.args is None:
            mcp_args_str = os.getenv('MCP_ARGS', '')
            self.args = [arg.strip() for arg in mcp_args_str.split(',') if arg.strip()]

        if self.env is None:
            self.env = {}


@dataclass
class KnowledgeBaseConfig:
    """Configuration for Knowledge Base."""
    knowledge_base_id: str = field(default_factory=lambda: os.getenv('KB_KNOWLEDGE_BASE_ID', ''))
    data_source_id: str = field(default_factory=lambda: os.getenv('KB_DATA_SOURCE_ID', ''))
    s3_bucket: str = field(default_factory=lambda: os.getenv('KB_S3_BUCKET', ''))


@dataclass
class ChatConfig:
    """Main configuration class."""
    bedrock: BedrockConfig = field(default_factory=BedrockConfig)
    mcp: MCPConfig = field(default_factory=MCPConfig)
    knowledge_base: KnowledgeBaseConfig = field(default_factory=KnowledgeBaseConfig)
    max_tool_rounds: int = field(default_factory=lambda: _env_int('CHAT_MAX_TOOL_ROUNDS', 5))
    enable_auto_tool_calling: bool = field(
        default_factory=lambda: os.getenv('CHAT_ENABLE_AUTO_TOOLS', 'true').lower() == 'true'
    )

    def validate(self) -> None:
        """Validate configuration and raise errors for missing required values."""
        errors = []

        if bool(self.bedrock.aws_access_key_id) != bool(self.bedrock.aws_secret_access_key):
            errors.append("Set both AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY, or neither to use the AWS credential provider chain")

        if not self.knowledge_base.knowledge_base_id:
            errors.append("KB_KNOWLEDGE_BASE_ID environment variable is required")
        if not self.mcp.command.strip():
            errors.append("MCP_COMMAND must not be empty")
        if not self.mcp.args:
            errors.append("MCP_ARGS must specify the MCP server and its allowed directory")

        if self.bedrock.max_tokens <= 0:
            errors.append("BEDROCK_MAX_TOKENS must be greater than zero")
        if not 0 <= self.bedrock.temperature <= 1:
            errors.append("BEDROCK_TEMPERATURE must be between 0 and 1")
        if self.max_tool_rounds <= 0:
            errors.append("CHAT_MAX_TOOL_ROUNDS must be greater than zero")

        if errors:
            raise ValueError("Configuration validation failed:\n" + "\n".join(f"- {error}" for error in errors))


def load_config() -> ChatConfig:
    """
    Load and validate configuration from environment variables.
    
    Returns:
        ChatConfig: Validated configuration object
        
    Raises:
        ValueError: If required environment variables are missing
    """
    config = ChatConfig()
    config.validate()
    return config 