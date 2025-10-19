"""
エージェント実行ハンドラー
AWS Bedrock AgentCore を使用した各種エージェントの実行を管理
"""
import asyncio
import json
from typing import Dict, Any, Optional
from stream_handler import send_event


async def extract(queue, agent_name: str, event, state: Dict[str, Any]):
    """ストリーミングイベントから内容を抽出"""
    if isinstance(event, str):
        state["text"] += event
        if queue:
            delta = {"delta": {"text": event}}
            await queue.put({"event": {"contentBlockDelta": delta}})

    elif isinstance(event, dict) and "event" in event:
        event_data = event["event"]

        # ツール使用を検出
        if "contentBlockStart" in event_data:
            block = event_data["contentBlockStart"]
            start_data = block.get("start", {})
            if "toolUse" in start_data:
                tool_use = start_data["toolUse"]
                tool = tool_use.get("name", "unknown")
                await send_event(
                    queue,
                    f"「{agent_name}」がツール「{tool}」を実行中",
                    "tool_use",
                    tool
                )

        # テキスト増分を処理
        if "contentBlockDelta" in event_data:
            block = event_data["contentBlockDelta"]
            delta = block.get("delta", {})
            if "text" in delta:
                state["text"] += delta["text"]

        if queue:
            await queue.put(event)


async def invoke(agent_name: str, query: str, context: Dict[str, Any],
                 create_agent_func, queue: Optional[asyncio.Queue] = None):
    """エージェントを呼び出し"""
    state = {"text": ""}

    if queue:
        await send_event(
            queue,
            f"エージェント「{agent_name}」を呼び出しています",
            "start"
        )

    try:
        # エージェントインスタンスを作成
        agent = create_agent_func()

        if agent is None:
            error_msg = f"{agent_name}エージェントの初期化に失敗しました"
            if queue:
                await send_event(queue, error_msg, "error")
            return error_msg

        # エージェント固有のプロンプトを構築
        prompt = build_agent_prompt(agent_name, query, context)

        # ストリーミング実行
        async for event in agent.stream_async(prompt):
            await extract(queue, agent_name, event, state)

        if queue:
            await send_event(
                queue,
                f"「{agent_name}」が処理を完了しました",
                "complete"
            )

        return state["text"]

    except Exception as e:
        error_msg = f"{agent_name}エージェントの処理に失敗しました: {str(e)}"
        if queue:
            await send_event(queue, error_msg, "error")
        return error_msg


def build_agent_prompt(agent_name: str, query: str, context: Dict[str, Any]) -> str:
    """エージェント固有のプロンプトを構築"""

    # 基本的なプロンプトテンプレート
    base_prompt = f"""
あなたは HR AI Agent System の {agent_name} エージェントです。
以下のタスクを実行してください：

{query}
"""

    # エージェントタイプごとのプロンプト構築
    if agent_name == "コンシェルジュ":
        return build_concierge_prompt(query, context)
    elif agent_name == "スキル解析":
        return build_skill_parser_prompt(query, context)
    elif agent_name == "求人マッチング":
        return build_job_matcher_prompt(query, context)
    elif agent_name == "面接支援":
        return build_interviewer_prompt(query, context)
    elif agent_name == "バイアス監査":
        return build_bias_auditor_prompt(query, context)
    elif agent_name == "スケジュール調整":
        return build_scheduler_prompt(query, context)
    elif agent_name == "オンボーディング":
        return build_onboarding_prompt(query, context)
    else:
        return base_prompt


def build_concierge_prompt(query: str, context: Dict[str, Any]) -> str:
    """コンシェルジュエージェント用プロンプト"""
    return f"""
あなたは候補者向けのキャリアコンシェルジュです。
親切で共感的な対応を心がけ、候補者のニーズを理解して適切なサポートを提供してください。

【候補者情報】
{json.dumps(context.get('candidate', {}), ensure_ascii=False, indent=2) if context.get('candidate') else 'なし'}

【問い合わせ内容】
{query}

以下の観点から候補者をサポートしてください：
1. キャリア相談
2. 求人探しのサポート
3. 応募書類の作成支援
4. 面接対策
5. その他の転職活動支援

親切で分かりやすい回答を心がけてください。
"""


def build_skill_parser_prompt(query: str, context: Dict[str, Any]) -> str:
    """スキル解析エージェント用プロンプト"""
    return f"""
あなたはスキル解析の専門家です。
提供されたテキストから候補者のスキルと経験を正確に抽出し、構造化してください。

【解析対象テキスト】
{query}

【追加コンテキスト】
{json.dumps(context, ensure_ascii=False, indent=2) if context else 'なし'}

以下の形式でスキルを抽出してください：

1. **技術スキル**
   - プログラミング言語
   - フレームワーク・ライブラリ
   - データベース・ミドルウェア
   - クラウド・インフラ

2. **ソフトスキル**
   - コミュニケーション
   - リーダーシップ
   - 問題解決能力

3. **経験レベル**
   - 各スキルの熟練度（初級/中級/上級/エキスパート）
   - 使用年数

4. **資格・認定**

JSON形式でも出力してください。
"""


def build_job_matcher_prompt(query: str, context: Dict[str, Any]) -> str:
    """求人マッチングエージェント用プロンプト"""
    return f"""
あなたは求人マッチングの専門家です。
候補者のスキルと経験を求人要件と照合し、最適なマッチングを提案してください。

【候補者情報】
{json.dumps(context.get('candidate', {}), ensure_ascii=False, indent=2) if context.get('candidate') else 'なし'}

【求人情報】
{json.dumps(context.get('jobs', []), ensure_ascii=False, indent=2) if context.get('jobs') else 'なし'}

【リクエスト】
{query}

以下の観点でマッチングを評価してください：

1. **スキルマッチ度** (0-100%)
   - 必須スキルのカバー率
   - 歓迎スキルのカバー率

2. **経験マッチ度** (0-100%)
   - 業界経験
   - 職務経験年数
   - プロジェクト経験

3. **カルチャーフィット** (0-100%)
   - 働き方の希望
   - 価値観の一致

4. **総合評価とおすすめ度**
   - マッチング理由
   - 懸念事項
   - アドバイス

マッチング結果を詳細に説明してください。
"""


def build_interviewer_prompt(query: str, context: Dict[str, Any]) -> str:
    """面接支援エージェント用プロンプト"""
    return f"""
あなたは経験豊富な面接官アシスタントです。
効果的な面接を実施するための質問と評価基準を提供してください。

【求人情報】
{json.dumps(context.get('job', {}), ensure_ascii=False, indent=2) if context.get('job') else 'なし'}

【候補者情報】
{json.dumps(context.get('candidate', {}), ensure_ascii=False, indent=2) if context.get('candidate') else 'なし'}

【面接タイプ】
{context.get('interview_type', '一般面接')}

【リクエスト】
{query}

以下を提供してください：

1. **推奨質問リスト**
   - 技術的な質問
   - 行動面接の質問（STAR法）
   - カルチャーフィットの質問
   - 候補者固有の質問

2. **評価基準**
   - 各質問の評価ポイント
   - 期待される回答例
   - レッドフラグ

3. **面接のコツ**
   - 質問の進め方
   - フォローアップ質問
   - 時間配分

4. **注意事項**
   - 避けるべき質問
   - 法的配慮事項
"""


def build_bias_auditor_prompt(query: str, context: Dict[str, Any]) -> str:
    """バイアス監査エージェント用プロンプト"""
    return f"""
あなたは採用プロセスにおけるバイアス検出の専門家です。
提供されたテキストを分析し、潜在的なバイアスを特定してください。

【監査対象テキスト】
{query}

【テキストタイプ】
{context.get('text_type', '不明')}

【追加コンテキスト】
{json.dumps(context, ensure_ascii=False, indent=2) if context else 'なし'}

以下の観点でバイアスを検出してください：

1. **年齢バイアス**
   - 年齢を示唆する表現
   - 経験年数による不当な制限

2. **性別バイアス**
   - 性別を限定する表現
   - ジェンダーステレオタイプ

3. **文化的バイアス**
   - 特定の文化背景を前提とする表現
   - 言語能力への不当な要求

4. **学歴バイアス**
   - 特定の教育機関への偏重
   - 学歴による不当な選別

5. **その他のバイアス**

各バイアスについて：
- 該当箇所を引用
- 問題の説明
- 改善提案
- 代替表現

バイアススコア（0-100）と総合評価を提供してください。
"""


def build_scheduler_prompt(query: str, context: Dict[str, Any]) -> str:
    """スケジュール調整エージェント用プロンプト"""
    return f"""
あなたはスケジュール調整の専門家です。
面接やミーティングの最適な日程を提案してください。

【参加者情報】
候補者: {json.dumps(context.get('candidate', {}), ensure_ascii=False, indent=2) if context.get('candidate') else 'なし'}
面接官: {json.dumps(context.get('interviewers', []), ensure_ascii=False, indent=2) if context.get('interviewers') else 'なし'}

【制約条件】
期間: {context.get('date_range', '未指定')}
時間帯: {context.get('time_preferences', '未指定')}
所要時間: {context.get('duration', '60分')}

【リクエスト】
{query}

以下を提供してください：

1. **推奨スケジュール案**（3つ以上）
   - 日時
   - 参加者全員の都合
   - 推奨理由

2. **代替案**
   - バックアップ日程
   - 柔軟な対応オプション

3. **準備事項**
   - 会議室/オンラインツールの準備
   - 事前共有資料
   - リマインダー設定

4. **注意事項**
   - タイムゾーンの考慮
   - バッファ時間の確保
"""


def build_onboarding_prompt(query: str, context: Dict[str, Any]) -> str:
    """オンボーディングエージェント用プロンプト"""
    return f"""
あなたはオンボーディングプログラムの専門家です。
新入社員がスムーズに組織に適応できる包括的な計画を作成してください。

【新入社員情報】
{json.dumps(context.get('employee', {}), ensure_ascii=False, indent=2) if context.get('employee') else 'なし'}

【ポジション情報】
{json.dumps(context.get('position', {}), ensure_ascii=False, indent=2) if context.get('position') else 'なし'}

【開始日】
{context.get('start_date', '未定')}

【リクエスト】
{query}

以下の要素を含むオンボーディング計画を作成してください：

1. **初日プログラム**
   - ウェルカムセッション
   - 必要な手続き
   - オフィスツアー
   - チーム紹介

2. **第1週プログラム**
   - 業務概要説明
   - システム/ツールのセットアップ
   - 基本トレーニング

3. **30日プログラム**
   - 役割固有のトレーニング
   - 初期プロジェクト割り当て
   - メンター/バディ制度

4. **90日プログラム**
   - パフォーマンス目標設定
   - フィードバックセッション
   - 正式な業務開始

5. **必要リソース**
   - ドキュメント
   - トレーニング資料
   - アクセス権限

6. **成功指標**
   - マイルストーン
   - 評価基準
   - フィードバック方法

詳細で実践的な計画を提供してください。
"""