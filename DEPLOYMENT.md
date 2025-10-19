# HR AI Agent System - デプロイメントガイド

## 概要

このドキュメントでは、`agents/` ディレクトリのHR AI Agent SystemをAWSにデプロイする方法を説明します。

現在のシステムは **Strands Agents SDK** を使用して構築されており、以下の3つのデプロイオプションがあります。

## デプロイオプション比較

| オプション | 難易度 | コスト | スケーラビリティ | 推奨用途 |
|----------|-------|-------|----------------|---------|
| **Amazon Bedrock AgentCore** | ⭐ 簡単 | 💰 従量課金 | ⭐⭐⭐ 高 | **本番環境推奨** |
| **AWS Lambda** | ⭐⭐ 中 | 💰 低〜中 | ⭐⭐ 中 | 軽量エージェント |
| **AWS Fargate** | ⭐⭐⭐ 複雑 | 💰💰 中〜高 | ⭐⭐⭐ 高 | 大規模本番環境 |

---

## オプション1: Amazon Bedrock AgentCore（推奨）

### 概要

Amazon Bedrock AgentCoreは、エンタープライズグレードのセキュリティでAIエージェントを簡単にデプロイ・運用できるフルマネージドサービスです。

**メリット:**
- ✅ CLIツールキットで1コマンドデプロイ
- ✅ 自動スケーリング
- ✅ メモリ管理、IAM、可観測性が組み込み済み
- ✅ Strands Agents SDKとネイティブ統合
- ✅ CloudWatch自動統合

**デメリット:**
- ⚠️ まだPreviewサービス（2025年現在）
- ⚠️ 特定のリージョンのみ利用可能

### 前提条件

```bash
# 必要なツール
- AWS CLI (v2.x)
- Python 3.10+
- boto3
- AWS認証情報設定済み

# インストール確認
aws --version
python3 --version
```

### デプロイ手順

#### 1. AgentCore CLIツールキットのインストール

```bash
pip install bedrock-agentcore-toolkit
```

#### 2. エージェントの設定

```bash
cd agents/

# エントリーポイントを指定
agentcore configure --entrypoint main.py
```

設定ファイル `agentcore.yaml` が生成されます:

```yaml
# agentcore.yaml
runtime:
  entrypoint: main.py
  handler: HRAgentSystem  # メインクラス
  python_version: "3.13"

environment:
  BEDROCK_MODEL: "us.anthropic.claude-3-7-sonnet-20250219-v1:0"
  AWS_REGION: "ap-northeast-1"

resources:
  memory: 2048  # MB
  timeout: 300  # 秒

observability:
  cloudwatch_logs: true
  tracing: true
```

#### 3. ローカルテスト

```bash
# ローカル環境でテスト
agentcore test --local

# 対話モード
python -m agents.main interactive
```

#### 4. デプロイ

```bash
# デプロイ実行
agentcore deploy --environment production

# デプロイ状況確認
agentcore status
```

デプロイ成功後、以下が出力されます:
```
✓ Agent deployed successfully!
  Agent ARN: arn:aws:bedrock-agentcore:ap-northeast-1:123456789012:runtime/hr-agent-system
  Invoke URL: https://xxxxx.execute-api.ap-northeast-1.amazonaws.com/prod/invoke
```

#### 5. Django側の設定更新

`backend/.env` を更新:
```bash
AWS_BEDROCK_AGENT_ID=<Agent ARN>
AWS_REGION=ap-northeast-1
```

#### 6. テスト

```bash
# Django側からテスト
cd backend
source .venv/bin/activate
python manage.py shell

>>> from services.agent_client import get_agent_client
>>> client = get_agent_client()
>>> client.is_available()
True
```

---

## オプション2: AWS Lambda（サーバーレス）

### 概要

Lambda関数としてデプロイし、API Gateway経由で呼び出します。

**メリット:**
- ✅ 使った分だけ課金
- ✅ 自動スケーリング
- ✅ サーバー管理不要

**デメリット:**
- ⚠️ コールドスタート遅延
- ⚠️ 15分のタイムアウト制限
- ⚠️ パッケージサイズ制限（250MB）

### デプロイ手順

#### 1. Lambda用のハンドラー作成

```bash
cd agents/
```

`lambda_handler.py` を作成:

```python
"""
AWS Lambda ハンドラー
"""
import json
import asyncio
from main import HRAgentSystem

# グローバルインスタンス（コールドスタート最適化）
agent_system = HRAgentSystem()

def lambda_handler(event, context):
    """
    Lambda関数のエントリーポイント

    event: {
        "agent_type": "concierge",
        "request": "キャリアアドバイスください",
        "context": {}
    }
    """
    try:
        # イベントからパラメータ取得
        agent_type = event.get('agent_type')
        request = event.get('request', '')
        req_context = event.get('context', {})

        # 非同期処理を実行
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(
            agent_system.process(request, req_context, agent_type)
        )

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(result, ensure_ascii=False)
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({
                'status': 'error',
                'message': str(e)
            })
        }
```

#### 2. 依存関係のパッケージング

```bash
# 依存関係をインストール
pip install -r requirements.txt -t package/

# コードをコピー
cp -r *.py package/
cp -r agents/ package/ 2>/dev/null || true

# ZIPファイル作成
cd package/
zip -r ../lambda_function.zip .
cd ..
```

#### 3. Lambda関数の作成

```bash
# IAMロール作成
aws iam create-role \
  --role-name HRAgentLambdaRole \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "lambda.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

# Bedrock呼び出し権限を付与
aws iam attach-role-policy \
  --role-name HRAgentLambdaRole \
  --policy-arn arn:aws:iam::aws:policy/AmazonBedrockFullAccess

# CloudWatch Logs権限を付与
aws iam attach-role-policy \
  --role-name HRAgentLambdaRole \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

# Lambda関数作成
aws lambda create-function \
  --function-name hr-agent-system \
  --runtime python3.13 \
  --role arn:aws:iam::YOUR_ACCOUNT_ID:role/HRAgentLambdaRole \
  --handler lambda_handler.lambda_handler \
  --zip-file fileb://lambda_function.zip \
  --timeout 300 \
  --memory-size 2048 \
  --environment Variables="{
    BEDROCK_MODEL=us.anthropic.claude-3-7-sonnet-20250219-v1:0,
    AWS_REGION=ap-northeast-1
  }"
```

#### 4. API Gateway設定

```bash
# REST API作成
aws apigateway create-rest-api \
  --name hr-agent-api \
  --description "HR Agent System API"

# リソースとメソッド設定（省略 - AWS Consoleで設定推奨）
```

#### 5. Django側の設定

Lambda URLを使う場合:
```python
# backend/services/agent_client.py を修正
import requests

def invoke_lambda(payload):
    response = requests.post(
        'https://xxxxx.lambda-url.ap-northeast-1.on.aws/',
        json=payload
    )
    return response.json()
```

---

## オプション3: AWS Fargate（コンテナ）

### 概要

Dockerコンテナとしてデプロイし、ECS Fargateで実行します。

**メリット:**
- ✅ 完全なカスタマイズ性
- ✅ タイムアウトなし
- ✅ 大規模トラフィック対応

**デメリット:**
- ⚠️ 最も複雑
- ⚠️ コスト高め
- ⚠️ インフラ管理が必要

### デプロイ手順

#### 1. Dockerfile作成

```dockerfile
# agents/Dockerfile
FROM python:3.13-slim

WORKDIR /app

# 依存関係インストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションコピー
COPY . .

# FastAPI サーバーとして起動
CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### 2. FastAPI サーバー作成

```python
# agents/api_server.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from main import HRAgentSystem
import asyncio

app = FastAPI(title="HR Agent System API")
agent_system = HRAgentSystem()

class AgentRequest(BaseModel):
    agent_type: str = None
    request: str
    context: dict = {}

@app.post("/invoke")
async def invoke_agent(req: AgentRequest):
    try:
        result = await agent_system.process(
            req.request,
            req.context,
            req.agent_type
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "healthy"}
```

#### 3. イメージビルド＆プッシュ

```bash
# ECRリポジトリ作成
aws ecr create-repository --repository-name hr-agent-system

# イメージビルド
docker build -t hr-agent-system agents/

# ECRにログイン
aws ecr get-login-password --region ap-northeast-1 | \
  docker login --username AWS --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.ap-northeast-1.amazonaws.com

# タグ付け
docker tag hr-agent-system:latest \
  YOUR_ACCOUNT_ID.dkr.ecr.ap-northeast-1.amazonaws.com/hr-agent-system:latest

# プッシュ
docker push YOUR_ACCOUNT_ID.dkr.ecr.ap-northeast-1.amazonaws.com/hr-agent-system:latest
```

#### 4. ECS Fargate設定

```bash
# クラスター作成
aws ecs create-cluster --cluster-name hr-agent-cluster

# タスク定義登録（JSON省略 - AWS Consoleで設定推奨）
# サービス作成（JSON省略 - AWS Consoleで設定推奨）
```

---

## 本番環境のベストプラクティス

### 1. セキュリティ

```bash
# AWS Secrets Managerでシークレット管理
aws secretsmanager create-secret \
  --name hr-agent/bedrock-config \
  --secret-string '{
    "BEDROCK_MODEL": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
    "API_KEY": "your-api-key"
  }'
```

### 2. モニタリング

```bash
# CloudWatchアラーム設定
aws cloudwatch put-metric-alarm \
  --alarm-name hr-agent-errors \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 300 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold
```

### 3. コスト最適化

- **Bedrock**: `on-demand` と `provisioned throughput` を比較
- **Lambda**: Reserved Concurrencyで予測可能なコストに
- **Fargate**: Savings Plansで最大50%削減

---

## 推奨デプロイパス

### 開発フロー

```
1. ローカル開発
   ↓
2. Lambda（開発環境）でテスト
   ↓
3. AgentCore（ステージング）で検証
   ↓
4. AgentCore（本番）にデプロイ
```

### 小規模〜中規模プロジェクト

**推奨: Amazon Bedrock AgentCore**

理由:
- セットアップが最速
- 自動スケーリング
- メンテナンスフリー

### 大規模エンタープライズ

**推奨: AWS Fargate + Application Load Balancer**

理由:
- 完全なカスタマイズ性
- マルチリージョン展開
- 高可用性構成

---

## トラブルシューティング

### AgentCore デプロイエラー

```bash
# ログ確認
agentcore logs --tail 100

# ロールバック
agentcore rollback --version previous
```

### Lambda タイムアウト

```bash
# タイムアウト時間を延長
aws lambda update-function-configuration \
  --function-name hr-agent-system \
  --timeout 900  # 最大15分
```

### Fargate起動失敗

```bash
# タスクログ確認
aws logs tail /ecs/hr-agent-system --follow
```

---

## 次のステップ

1. ✅ デプロイオプションを選択
2. ✅ 開発環境でテスト
3. ✅ ステージング環境にデプロイ
4. ✅ 負荷テスト実施
5. ✅ 本番環境にデプロイ
6. ✅ モニタリング設定

---

## 参考リンク

- [Amazon Bedrock AgentCore公式ドキュメント](https://docs.aws.amazon.com/bedrock-agentcore/)
- [Strands Agents SDK](https://strandsagents.com/)
- [AWS Lambda デプロイガイド](https://strandsagents.com/latest/documentation/docs/user-guide/deploy/deploy_to_aws_lambda/)
- [Bedrock Pricing](https://aws.amazon.com/bedrock/pricing/)

---

**質問や問題がある場合**: GitHub Issuesまたは社内Slackチャンネルへ
