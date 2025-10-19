#!/bin/bash
# AgentCore動作確認スクリプト

set -e

# AWSプロファイル
AWS_PROFILE="w"

# 色付きログ
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 環境変数読み込み
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

AWS_REGION=${AWS_REGION:-ap-northeast-1}

# AgentCore Status確認
log_info "AgentCoreのステータスを確認中（プロファイル: $AWS_PROFILE）..."
agentcore status --environment production --profile "$AWS_PROFILE"

# テストケース実行
log_info "テストケースを実行します..."
echo ""

# Test 1: スキル解析
log_info "Test 1: スキル解析エージェント"
python3 << 'EOF'
import asyncio
import sys
sys.path.insert(0, '.')
from main import HRAgentSystem

async def test_skill_parser():
    system = HRAgentSystem()
    result = await system.process(
        "Python、Django、AWS、Docker、Kubernetesの経験が5年あります。機械学習プロジェクトにも参加しました。",
        agent_type="skill_parser"
    )
    print(f"結果: {result.get('status')}")
    if result.get('status') == 'success':
        print(f"レスポンス: {result.get('result')[:200]}...")
        return True
    return False

success = asyncio.run(test_skill_parser())
sys.exit(0 if success else 1)
EOF

if [ $? -eq 0 ]; then
    log_success "Test 1: 成功"
else
    log_error "Test 1: 失敗"
    exit 1
fi

echo ""

# Test 2: キャリア相談
log_info "Test 2: コンシェルジュエージェント"
python3 << 'EOF'
import asyncio
import sys
sys.path.insert(0, '.')
from main import HRAgentSystem

async def test_concierge():
    system = HRAgentSystem()
    result = await system.process(
        "バックエンドエンジニアとしてキャリアアップするにはどうすればよいですか？",
        agent_type="concierge"
    )
    print(f"結果: {result.get('status')}")
    if result.get('status') == 'success':
        print(f"レスポンス: {result.get('result')[:200]}...")
        return True
    return False

success = asyncio.run(test_concierge())
sys.exit(0 if success else 1)
EOF

if [ $? -eq 0 ]; then
    log_success "Test 2: 成功"
else
    log_error "Test 2: 失敗"
    exit 1
fi

echo ""

# Test 3: Django統合テスト
log_info "Test 3: Django Backend統合テスト"
log_info "Djangoサーバーが起動していることを確認してください"
log_info "テストをスキップする場合はEnterを押してください"
read -p "テストを実行しますか? (y/n): " run_django_test

if [ "$run_django_test" = "y" ]; then
    # Djangoサーバーへのリクエスト（要認証）
    log_info "Django APIエンドポイントをテスト中..."

    # ヘルスチェック
    if curl -s http://localhost:8000/health/ | grep -q "healthy"; then
        log_success "Djangoサーバー: 起動中"
    else
        log_error "Djangoサーバーが起動していません"
        exit 1
    fi

    log_info "認証が必要なエンドポイントのテストは手動で実行してください:"
    echo "  1. /api/candidates/{id}/parse_skills/"
    echo "  2. /api/candidates/{id}/career_advice/"
    echo "  3. /api/jobs/{id}/audit_bias/"
fi

echo ""
log_success "すべてのテストが完了しました！"
log_info "CloudWatchログを確認:"
echo "  agentcore logs --environment production --profile $AWS_PROFILE --tail 50"
