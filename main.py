"""
HR AI Agent System - Bedrock AgentCore Runtime
"""
import os
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent

# BedrockAgentCoreAppのインスタンスを作成
app = BedrockAgentCoreApp()

# Strandsエージェントを作成
# Using Claude 3.5 Sonnet (available in ap-northeast-1)
agent = Agent(
    model=os.environ.get("BEDROCK_MODEL", "anthropic.claude-3-5-sonnet-20240620-v1:0"),
    system_prompt="You are a helpful HR AI assistant. Respond to user queries in a friendly and professional manner."
)

@app.entrypoint
def invoke(payload):
    """
    エージェントのエントリーポイント

    Args:
        payload: リクエストペイロード（prompt含む）

    Returns:
        エージェントの応答
    """
    try:
        print(f"[DEBUG] Received payload: {payload}")
        user_message = payload.get("prompt", "Hello! How can I help you today?")
        print(f"[DEBUG] User message (first 200 chars)")

        result = agent(user_message)
        print(f"[DEBUG] Agent result type: {type(result)}")

        # result.message is a dict with structure: {'role': 'assistant', 'content': [{'text': '...'}]}
        # Extract the actual text content
        if hasattr(result, 'message') and isinstance(result.message, dict):
            content = result.message.get('content', [])
            if content and isinstance(content, list) and len(content) > 0:
                text_content = content[0].get('text', '')
                print(f"[DEBUG] Extracted text content length: {len(text_content)}")
                print(f"[DEBUG] Text content preview: {text_content[:200]}...")
                # BedrockAgentCoreApp expects the response wrapped in a 'result' key
                response = {"result": text_content}
                print(f"[DEBUG] Response keys: {response.keys()}")
                print(f"[DEBUG] Response result length: {len(response['result'])}")
            else:
                print(f"[WARNING] No content found in result.message")
                response = {"result": str(result.message)}
        else:
            print(f"[WARNING] result.message is not a dict: {type(result.message)}")
            response = {"result": str(result.message)}

        print(f"[DEBUG] Returning response with keys: {list(response.keys())}")
        return response
    except Exception as e:
        print(f"[ERROR] Error in invoke: {e}")
        import traceback
        traceback.print_exc()
        return {"result": f"Error: {str(e)}"}

# Agentオブジェクトもエクスポート（agentcore.yamlのhandlerで参照される）
HRAgentSystem = app

if __name__ == "__main__":
    app.run()
