#!/bin/bash
# Amazon Bedrock AgentCoreデプロイスクリプト
# HR Agent Systemを簡単にデプロイ

set -e  # エラー時に停止

# AWSプロファイル
AWS_PROFILE="w"

# 色付きログ
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 環境変数の読み込み
if [ -f .env ]; then
    log_info ".envファイルを読み込んでいます..."
    export $(cat .env | grep -v '^#' | xargs)
fi

# 前提条件チェック
log_info "前提条件をチェックしています..."

# Python チェック
if ! command -v python3 &> /dev/null; then
    log_error "Python 3が見つかりません。インストールしてください。"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
log_info "Python バージョン: $PYTHON_VERSION"

# AWS CLI チェック
if ! command -v aws &> /dev/null; then
    log_error "AWS CLIが見つかりません。インストールしてください。"
    exit 1
fi

AWS_VERSION=$(aws --version 2>&1 | cut -d' ' -f1 | cut -d'/' -f2)
log_info "AWS CLI バージョン: $AWS_VERSION"

# AWS認証チェック
if ! aws sts get-caller-identity --profile "$AWS_PROFILE" &> /dev/null; then
    log_error "AWS認証に失敗しました（プロファイル: $AWS_PROFILE）"
    log_info "aws configure --profile $AWS_PROFILE を実行してください。"
    exit 1
fi

AWS_ACCOUNT=$(aws sts get-caller-identity --profile "$AWS_PROFILE" --query Account --output text)
AWS_REGION=${AWS_REGION:-ap-northeast-1}
log_success "AWS認証OK - プロファイル: $AWS_PROFILE, アカウント: $AWS_ACCOUNT, リージョン: $AWS_REGION"

# AgentCore CLIツールキットの確認
if ! command -v agentcore &> /dev/null; then
    log_warning "AgentCore CLIが見つかりません。インストールしますか? (y/n)"
    read -r install_cli
    if [ "$install_cli" = "y" ]; then
        log_info "Strands Agents SDKをインストール中..."
        pip install strands-agents
        log_success "インストール完了"
    else
        log_error "AgentCore CLIが必要です（strands-agents パッケージ）"
        exit 1
    fi
fi

log_success "前提条件チェック完了"

# デプロイ環境の選択
echo ""
log_info "デプロイ環境を選択してください:"
echo "  1) development (開発環境)"
echo "  2) staging (ステージング環境)"
echo "  3) production (本番環境)"
read -p "選択 (1-3): " env_choice

case $env_choice in
    1)
        ENVIRONMENT="development"
        ;;
    2)
        ENVIRONMENT="staging"
        ;;
    3)
        ENVIRONMENT="production"
        log_warning "本番環境にデプロイします。よろしいですか? (yes/no)"
        read -r confirm
        if [ "$confirm" != "yes" ]; then
            log_info "デプロイをキャンセルしました。"
            exit 0
        fi
        ;;
    *)
        log_error "無効な選択です。"
        exit 1
        ;;
esac

log_info "デプロイ環境: $ENVIRONMENT"

# 依存関係のインストール
log_info "Python依存関係をインストール中..."
pip install -r requirements.txt > /dev/null 2>&1
log_success "依存関係のインストール完了"

# ローカルテスト
log_info "ローカルテストを実行しますか? (y/n)"
read -r run_test
if [ "$run_test" = "y" ]; then
    log_info "ローカルテストを実行中..."
    python3 -m agents.main demo
    log_success "ローカルテスト完了"
fi

# AgentCore設定の確認
if [ ! -f "agentcore.yaml" ]; then
    log_warning "agentcore.yamlが見つかりません。デフォルト設定で初期化します。"
    agentcore configure --entrypoint main.py --handler HRAgentSystem
fi

# 環境変数をAgentCoreに渡す
export AWS_PROFILE="$AWS_PROFILE"

# デプロイ実行
log_info "AgentCoreにデプロイを開始します（プロファイル: $AWS_PROFILE）..."
echo ""

agentcore launch \
    --environment "$ENVIRONMENT" \
    --region "$AWS_REGION" \
    --profile "$AWS_PROFILE"

if [ $? -eq 0 ]; then
    log_success "デプロイが完了しました！"
    echo ""

    # デプロイ情報の表示
    log_info "デプロイ情報:"
    agentcore status --environment "$ENVIRONMENT" --profile "$AWS_PROFILE"

    echo ""
    log_info "次のステップ:"
    echo "  1. Django backend/.env に以下を追加:"
    echo "     AWS_BEDROCK_AGENT_ID=<表示されたAgent ARN>"
    echo "     AWS_REGION=$AWS_REGION"
    echo ""
    echo "  2. 動作確認:"
    echo "     ./test_agent.sh"
    echo ""
    log_success "すべて完了しました！"
else
    log_error "デプロイに失敗しました。"
    log_info "ログを確認してください:"
    echo "  agentcore logs --environment $ENVIRONMENT --profile $AWS_PROFILE --tail 100"
    exit 1
fi
