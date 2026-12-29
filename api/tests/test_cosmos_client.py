import unittest
from unittest.mock import patch

from shared import cosmos_client


class CosmosClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_video_lookup_uses_user_partition(self):
        class Container:
            def query_items(self, *, query, parameters, partition_key):
                self.partition_key = partition_key

                async def results():
                    yield {"videoId": "video", "userId": partition_key}

                return results()

        container = Container()
        with patch.object(cosmos_client, "get_container", return_value=container):
            result = await cosmos_client.get_video_summary("video", "user")

        self.assertEqual(container.partition_key, "user")
        self.assertEqual(result["videoId"], "video")

    async def test_history_errors_are_not_reported_as_empty_history(self):
        with patch.object(cosmos_client, "get_container", side_effect=RuntimeError("unavailable")):
            with self.assertRaisesRegex(RuntimeError, "unavailable"):
                await cosmos_client.get_user_history("user")
