"""
ストリーミングイベントハンドラー
エージェントのストリーミング応答を処理
"""
import asyncio
import json
from typing import Optional, Any, Dict
from datetime import datetime


async def send_event(
    queue: Optional[asyncio.Queue],
    message: str,
    event_type: str = "info",
    metadata: Any = None
):
    """イベントをキューに送信"""
    if not queue:
        return

    event = {
        "type": event_type,
        "message": message,
        "timestamp": datetime.now().isoformat(),
        "metadata": metadata
    }

    try:
        await queue.put({
            "event": {
                "customEvent": {
                    "type": event_type,
                    "data": json.dumps(event, ensure_ascii=False)
                }
            }
        })
    except Exception as e:
        print(f"Error sending event: {e}")


async def stream_handler(
    response_stream,
    queue: Optional[asyncio.Queue] = None,
    agent_name: str = "Agent"
) -> str:
    """ストリーミングレスポンスを処理"""
    full_response = ""

    try:
        async for chunk in response_stream:
            if isinstance(chunk, str):
                full_response += chunk

                # テキストチャンクをキューに送信
                if queue:
                    await queue.put({
                        "event": {
                            "contentBlockDelta": {
                                "delta": {
                                    "text": chunk
                                }
                            }
                        }
                    })

            elif isinstance(chunk, dict):
                # 構造化されたイベント処理
                if "event" in chunk:
                    event_data = chunk["event"]

                    # エラーイベント
                    if "error" in event_data:
                        error_msg = event_data["error"].get("message", "Unknown error")
                        await send_event(queue, f"エラー: {error_msg}", "error")

                    # 完了イベント
                    elif "complete" in event_data:
                        await send_event(
                            queue,
                            f"{agent_name}の処理が完了しました",
                            "complete"
                        )

                    # カスタムイベント
                    elif "customEvent" in event_data:
                        custom = event_data["customEvent"]
                        await send_event(
                            queue,
                            custom.get("message", ""),
                            custom.get("type", "info"),
                            custom.get("metadata")
                        )

                    # その他のイベントはそのまま転送
                    elif queue:
                        await queue.put(chunk)

    except Exception as e:
        error_msg = f"ストリーム処理エラー: {str(e)}"
        await send_event(queue, error_msg, "error")
        raise

    return full_response


class StreamProcessor:
    """ストリーム処理を管理するクラス"""

    def __init__(self, queue: Optional[asyncio.Queue] = None):
        self.queue = queue
        self.buffer = ""
        self.metadata = {}

    async def process_event(self, event: Dict[str, Any], agent_name: str = "Agent"):
        """個別のイベントを処理"""
        if "contentBlockStart" in event:
            # コンテンツブロック開始
            block = event["contentBlockStart"]
            if "toolUse" in block.get("start", {}):
                tool_info = block["start"]["toolUse"]
                await send_event(
                    self.queue,
                    f"{agent_name}がツール「{tool_info.get('name', 'unknown')}」を使用中",
                    "tool_use",
                    tool_info
                )

        elif "contentBlockDelta" in event:
            # コンテンツの増分更新
            delta = event["contentBlockDelta"].get("delta", {})
            if "text" in delta:
                self.buffer += delta["text"]
                if self.queue:
                    await self.queue.put({"event": event})

        elif "contentBlockStop" in event:
            # コンテンツブロック終了
            if self.buffer:
                await send_event(
                    self.queue,
                    f"ブロック完了: {len(self.buffer)}文字",
                    "block_complete",
                    {"length": len(self.buffer)}
                )

        elif "messageStart" in event:
            # メッセージ開始
            await send_event(
                self.queue,
                f"{agent_name}が応答を開始しました",
                "start"
            )

        elif "messageStop" in event:
            # メッセージ終了
            await send_event(
                self.queue,
                f"{agent_name}が応答を完了しました",
                "complete",
                {"total_length": len(self.buffer)}
            )

        elif "error" in event:
            # エラー
            error_info = event["error"]
            await send_event(
                self.queue,
                f"エラーが発生しました: {error_info.get('message', 'Unknown error')}",
                "error",
                error_info
            )

    def get_response(self) -> str:
        """バッファされた応答を取得"""
        return self.buffer

    def clear(self):
        """バッファをクリア"""
        self.buffer = ""
        self.metadata = {}