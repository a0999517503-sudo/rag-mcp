import importlib.util
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


CONFIG_PATH = Path(__file__).parents[1] / 'chat' / 'config.py'
SPEC = importlib.util.spec_from_file_location('rag_mcp_config', CONFIG_PATH)
config_module = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = config_module
SPEC.loader.exec_module(config_module)

ChatConfig = config_module.ChatConfig


class ChatConfigTests(unittest.TestCase):
    def valid_environment(self):
        return {
            'KB_KNOWLEDGE_BASE_ID': 'test-kb',
            'MCP_ARGS': '-y,@modelcontextprotocol/server-filesystem,/tmp/allowed',
        }

    def test_reads_environment_when_config_is_created(self):
        with patch.dict(os.environ, self.valid_environment(), clear=True):
            config = ChatConfig()

        self.assertEqual(config.knowledge_base.knowledge_base_id, 'test-kb')
        self.assertEqual(config.bedrock.max_tokens, 4096)

    def test_does_not_require_static_aws_keys(self):
        with patch.dict(os.environ, self.valid_environment(), clear=True):
            ChatConfig().validate()

    def test_rejects_partial_static_aws_credentials(self):
        environment = self.valid_environment()
        environment['AWS_ACCESS_KEY_ID'] = 'test-key'
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaisesRegex(ValueError, 'Set both AWS_ACCESS_KEY_ID'):
                ChatConfig().validate()

    def test_rejects_invalid_numeric_configuration(self):
        with patch.dict(os.environ, {'BEDROCK_MAX_TOKENS': 'many'}, clear=True):
            with self.assertRaisesRegex(ValueError, 'BEDROCK_MAX_TOKENS must be an integer'):
                ChatConfig()

        environment = self.valid_environment()
        environment['BEDROCK_TEMPERATURE'] = '1.5'
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaisesRegex(ValueError, 'BEDROCK_TEMPERATURE must be between 0 and 1'):
                ChatConfig().validate()

    def test_resource_ids_and_mcp_arguments_have_no_machine_specific_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            config = ChatConfig()

        self.assertEqual(config.knowledge_base.knowledge_base_id, '')
        self.assertEqual(config.knowledge_base.data_source_id, '')
        self.assertEqual(config.knowledge_base.s3_bucket, '')
        self.assertEqual(config.mcp.args, [])

    def test_requires_mcp_server_arguments(self):
        environment = self.valid_environment()
        environment.pop('MCP_ARGS')
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaisesRegex(ValueError, 'MCP_ARGS must specify'):
                ChatConfig().validate()


if __name__ == '__main__':
    unittest.main()
