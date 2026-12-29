import json
import unittest
from unittest.mock import patch

import httpx2 as httpx
from openai import AsyncOpenAI

from shared import openai_client


class SummarizationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncTearDown(self):
        if openai_client._client:
            await openai_client._client.close()
        openai_client._client = None

    async def test_reasoning_request_and_summary(self):
        requests = []

        def respond(request):
            requests.append(request)
            return httpx.Response(200, json={
                "id": "chatcmpl-test", "object": "chat.completion", "created": 0,
                "model": "gpt-5.4-mini", "choices": [{
                    "index": 0, "finish_reason": "stop", "message": {
                        "role": "assistant", "content": '{"executive_summary":"Bonjour"}'
                    }
                }]
            })

        async def token():
            return "test-token"

        openai_client._client = AsyncOpenAI(
            base_url="https://example.openai.azure.com/openai/v1/",
            api_key=token,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)),
        )
        result = await openai_client.summarize_content("content", "id", "French")
        payload = json.loads(requests[0].content)
        self.assertEqual(requests[0].url.path, "/openai/v1/chat/completions")
        self.assertEqual(payload["model"], "gpt-5.4-mini")
        self.assertEqual(payload["max_completion_tokens"], 5000)
        self.assertNotIn("max_tokens", payload)
        self.assertNotIn("temperature", payload)
        self.assertEqual(result["executive_summary"], "Bonjour")
        self.assertEqual(result["language"], "French")

    async def test_empty_model_response_is_reported(self):
        def respond(request):
            return httpx.Response(200, json={
                "id": "chatcmpl-test", "object": "chat.completion", "created": 0,
                "model": "gpt-5.4-mini", "choices": [{
                    "index": 0, "finish_reason": "length",
                    "message": {"role": "assistant", "content": None}
                }]
            })
        openai_client._client = AsyncOpenAI(
            base_url="https://example.openai.azure.com/openai/v1/",
            api_key="test-token",
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)),
        )
        with self.assertRaisesRegex(Exception, "no text.*length"):
            await openai_client.summarize_content("content", "id")

    async def test_client_uses_v1_and_async_identity(self):
        openai_client._client = None
        with patch.object(openai_client, "endpoint", "https://example.openai.azure.com/"), \
             patch.object(openai_client, "DefaultAzureCredential"), \
             patch.object(openai_client, "get_bearer_token_provider") as provider:
            async def token():
                return "test-token"
            provider.return_value = token
            client = openai_client.get_client()
            self.assertEqual(str(client.base_url), "https://example.openai.azure.com/openai/v1/")
            provider.assert_called_once()
