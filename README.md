# HR AI Agent System

AWS Bedrock AgentCoreを使用したHR支援AIエージェントシステム

## 概要

このシステムは、採用プロセス全体をサポートする複数の特化型AIエージェントを提供します。

## エージェント一覧

### 1. 候補者コンシェルジュ (Concierge Agent)
- キャリア相談
- 求人探しのサポート
- 応募書類作成支援

### 2. スキル解析エージェント (Skill Parser Agent)
- 履歴書からのスキル抽出
- GitHub プロフィール分析
- 技術スタックの評価

### 3. 求人マッチングエージェント (Job Matcher Agent)
- 候補者と求人の最適マッチング
- マッチスコア計算
- 推奨理由の提供

### 4. 面接官支援エージェント (Interviewer Copilot Agent)
- 面接質問の生成
- 回答の評価
- フォローアップ質問の提案

### 5. バイアス監査エージェント (Bias Auditor Agent)
- 求人票のバイアスチェック
- 面接フィードバックの公平性評価
- 改善提案

### 6. スケジュール調整エージェント (Scheduler Agent)
- 面接日程の最適化
- 参加者全員の都合を考慮
- リマインダー設定

### 7. オンボーディング支援エージェント (Onboarding Agent)
- 新入社員受け入れ計画
- トレーニングスケジュール作成
- 必要リソースの準備

## インストール

```bash
# 依存関係のインストール
pip install -r requirements.txt

# 環境変数の設定
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_REGION=ap-northeast-1
export BEDROCK_MODEL=us.anthropic.claude-3-7-sonnet-20250219-v1:0
```

## 使用方法

### 対話モード

```bash
python -m agents.main interactive
```

### デモンストレーション

```bash
python -m agents.main demo
```

### エージェント一覧表示

```bash
python -m agents.main list-agents
```

### 直接実行

```bash
python -m agents.main "Pythonエンジニアの求人を探してください"
```

### Pythonコードから使用

```python
import asyncio
from agents.main import HRAgentSystem

async def example():
    system = HRAgentSystem()

    # スキル解析
    result = await system.process(
        "Python、Django、AWSの経験が5年あります",
        agent_type="skill_parser"
    )
    print(result)

    # 求人マッチング
    result = await system.process(
        "私のスキルに合う求人を探してください",
        context={"skills": ["Python", "Django", "AWS"]},
        agent_type="job_matcher"
    )
    print(result)

asyncio.run(example())
```

## アーキテクチャ

```
agents/
├── __init__.py          # パッケージ初期化
├── main.py              # メインエントリーポイント
├── orchestrator.py      # オーケストレーター
├── hr_agents.py         # HRエージェント定義
├── agent_executor.py    # エージェント実行ハンドラ
├── stream_handler.py    # ストリーミング処理
└── requirements.txt     # 依存関係
```

## 主な機能

1. **マルチエージェント対応**: 7種類の特化型エージェント
2. **オーケストレーション**: 複雑なタスクを複数エージェントで処理
3. **ストリーミング対応**: リアルタイムレスポンス
4. **コンテキスト管理**: セッション情報の保持
5. **エラーハンドリング**: 適切なエラー処理とフォールバック

## 設定

`config`パラメータで以下を設定可能:

```python
config = {
    "model": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
    "region": "ap-northeast-1",
    "enable_streaming": True,
    "max_tokens": 4096,
    "temperature": 0.7
}

system = HRAgentSystem(config=config)
```

## 注意事項

- AWS Bedrockへのアクセスが必要です
- 適切なIAMロールと権限設定が必要です
- MCPクライアントは環境に応じて設定が必要な場合があります

## トラブルシューティング

### MCPクライアントエラー
```bash
# MCPサーバーのインストール
uvx awslabs.aws-api-mcp-server
```

### AWS認証エラー
```bash
# AWS CLIの設定確認
aws configure list
```

## ライセンス

MIT License