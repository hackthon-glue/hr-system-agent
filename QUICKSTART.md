# HR Agent System - クイックスタートガイド

## Amazon Bedrock AgentCore へのデプロイ

このガイドでは、HR Agent SystemをAmazon Bedrock AgentCoreに最速でデプロイする方法を説明します。

---

## 📋 前提条件

- ✅ AWS アカウント（プロファイル `w` で設定済み）
- ✅ Python 3.10 以上
- ✅ AWS CLI v2.x

---

## 🚀 3ステップでデプロイ

### ステップ 1: 初期セットアップ

```bash
cd agents/

# 仮想環境作成
python3 -m venv .venv
source .venv/bin/activate

# 依存関係インストール
pip install -r requirements.txt

# .envファイル作成
cp .env.example .env
```

または自動セットアップスクリプトを使用:
```bash
./setup.sh
```

このスクリプトが自動的に:
- Python仮想環境を作成
- 依存関係をインストール
- .envファイルを生成
- AWS認証を確認（プロファイル: `w`）

### ステップ 2: 環境変数の設定

`.env` ファイルを編集:

```bash
# 必須項目
AWS_REGION=ap-northeast-1

# Bedrock モデル（デフォルトのまま）
BEDROCK_MODEL=us.anthropic.claude-3-7-sonnet-20250219-v1:0

# ログレベル
LOG_LEVEL=INFO
```

**注意**: AWS認証情報は `~/.aws/credentials` の `[w]` プロファイルから自動的に読み込まれます。

### ステップ 3: ローカルテスト

まずはローカルで動作確認:

```bash
# 仮想環境有効化（別ターミナルの場合）
source .venv/bin/activate

# エージェント一覧表示
cd ..  # プロジェクトルートに移動
python3 -m agents.main list-agents

# デモ実行
python3 -m agents.main demo

# 対話モード
python3 -m agents.main interactive
```

### ステップ 4: AgentCoreデプロイ（オプション）

**注意**: AgentCore CLIツールキット（`bedrock-agentcore-toolkit`）は現在プレビュー段階です。
利用可能になったら:

```bash
cd agents/

# AgentCore CLIインストール
pip install bedrock-agentcore-toolkit

# デプロイ実行
./deploy.sh
```

デプロイスクリプトが自動的に:
1. 前提条件をチェック
2. 環境を選択（development/staging/production）
3. ローカルテストを実行（オプション）
4. AgentCoreにデプロイ
5. デプロイ結果を表示

---

## 📊 デプロイ後の確認

### デプロイステータス確認

```bash
agentcore status --environment production --profile w
```

### ログ確認

```bash
agentcore logs --environment production --profile w --tail 100
```

### 動作テスト

```bash
./test_agent.sh
```

---

## 🔌 Django Backendとの統合

### 1. Agent ARNを取得

デプロイ完了後に表示される `Agent ARN` をコピー:

```
Agent ARN: arn:aws:bedrock-agentcore:ap-northeast-1:123456789012:runtime/hr-agent-system
```

### 2. Django側の設定

`backend/.env` に追加:

```bash
# AWS Bedrock AgentCore
AWS_BEDROCK_AGENT_ID=arn:aws:bedrock-agentcore:ap-northeast-1:123456789012:runtime/hr-agent-system
AWS_REGION=ap-northeast-1
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
```

### 3. Djangoサーバー再起動

```bash
cd ../backend
source .venv/bin/activate
python manage.py runserver
```

### 4. APIテスト

```bash
# ヘルスチェック
curl http://localhost:8000/health/

# Swagger UI
open http://localhost:8000/swagger/

# エージェント呼び出し（要認証）
curl -X POST http://localhost:8000/api/candidates/1/parse_skills/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"resume_text": "Python 5年の経験があります"}'
```

---

## 🛠️ トラブルシューティング

### デプロイ失敗

```bash
# ログ確認
agentcore logs --environment production --profile w --tail 100

# ロールバック
agentcore rollback --environment production --profile w
```

### AWS認証エラー

```bash
# プロファイル確認
aws configure list --profile w

# 認証テスト
aws sts get-caller-identity --profile w
```

### Python依存関係エラー

```bash
# 仮想環境を再作成
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 📚 詳細ドキュメント

- **完全なデプロイガイド**: `DEPLOYMENT.md`
- **API統合ドキュメント**: `../backend/AGENT_INTEGRATION.md`
- **エージェント一覧**: `README.md`

---

## 🔄 アップデート方法

コードを変更した後:

```bash
./deploy.sh
# デプロイ環境を選択
# 自動的に更新がデプロイされます
```

---

## 💰 コスト管理

### デプロイ環境の削除

```bash
agentcore delete --environment development --profile w
```

### コスト確認

```bash
# CloudWatch メトリクスで確認
aws cloudwatch get-metric-statistics \
  --namespace AWS/BedrockAgentCore \
  --metric-name InvocationCount \
  --start-time 2025-01-01T00:00:00Z \
  --end-time 2025-01-31T23:59:59Z \
  --period 3600 \
  --statistics Sum \
  --profile w
```

---

## 🎯 次のステップ

1. ✅ デプロイ完了
2. ✅ Django統合
3. ⬜ フロントエンド統合（Next.js）
4. ⬜ Knowledge Base追加（オプション）
5. ⬜ Guardrails設定（オプション）

---

**質問がある場合**: `DEPLOYMENT.md` を参照するか、チームに問い合わせてください。
