#!/bin/bash
# HR Agent System - 初期セットアップスクリプト

set -e

# AWSプロファイル
AWS_PROFILE="w"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

echo "========================================="
echo "  HR Agent System - 初期セットアップ"
echo "========================================="
echo ""
log_info "AWS プロファイル: $AWS_PROFILE"
echo ""

# Python仮想環境の作成
log_info "Python仮想環境をセットアップ中..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    log_success "仮想環境を作成しました"
else
    log_info "仮想環境は既に存在します"
fi

# 仮想環境のアクティベート
source .venv/bin/activate

# 依存関係のインストール
log_info "Python依存関係をインストール中..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt > /dev/null 2>&1
log_success "依存関係のインストール完了"

# Strands Agents SDK のインストール
log_info "Strands Agents SDK (AgentCore CLI含む) をインストールしますか? (y/n)"
read -r install_agentcore
if [ "$install_agentcore" = "y" ]; then
    log_info "Strands Agents SDKをインストール中..."
    if pip install strands-agents > /dev/null 2>&1; then
        log_success "Strands Agents SDK インストール完了"
        if command -v agentcore &> /dev/null; then
            log_success "AgentCore CLI が利用可能です"
        fi
    else
        log_warning "インストールに失敗しました。"
        log_info "手動でインストールしてください: pip install strands-agents"
    fi
fi

# .envファイルの作成
if [ ! -f ".env" ]; then
    log_info ".envファイルを作成中..."
    cp .env.example .env
    log_success ".envファイルを作成しました"
    log_warning "必ず .env ファイルを編集してAWS認証情報を設定してください！"
else
    log_info ".envファイルは既に存在します"
fi

# AWS CLI設定確認
log_info "AWS CLI設定を確認中（プロファイル: $AWS_PROFILE）..."
if aws sts get-caller-identity --profile "$AWS_PROFILE" &> /dev/null; then
    AWS_ACCOUNT=$(aws sts get-caller-identity --profile "$AWS_PROFILE" --query Account --output text)
    log_success "AWS認証OK - プロファイル: $AWS_PROFILE, アカウント: $AWS_ACCOUNT"
else
    log_warning "AWS認証が設定されていません（プロファイル: $AWS_PROFILE）"
    log_info "以下のコマンドでAWS認証を設定してください:"
    echo "  aws configure --profile $AWS_PROFILE"
fi

# デプロイスクリプトに実行権限を付与
log_info "デプロイスクリプトに実行権限を付与中..."
chmod +x deploy.sh test_agent.sh
log_success "実行権限を付与しました"

# セットアップ完了
echo ""
log_success "セットアップが完了しました！"
echo ""
log_info "次のステップ:"
echo "  1. .env ファイルを編集してAWS認証情報を設定"
echo "  2. ローカルでテスト:"
echo "     python -m agents.main interactive"
echo "  3. AgentCoreにデプロイ:"
echo "     ./deploy.sh"
echo ""
log_info "詳細は DEPLOYMENT.md を参照してください"
