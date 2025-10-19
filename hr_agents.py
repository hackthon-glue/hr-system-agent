"""
HR エージェントの定義
各種HR関連タスクを処理するエージェントを定義
"""
import os
import asyncio
from typing import Optional, Dict, Any, List
from agent_executor import invoke


class BaseHRAgent:
    """HR エージェントの基底クラス"""

    def __init__(self, name: str, model: str = "anthropic.claude-3-5-sonnet-20240620-v1:0"):
        self.name = name
        self.model = model
        self.client = None
        self.queue = None
        self.agent = None

    def setup(self, queue: Optional[asyncio.Queue] = None):
        """エージェントをセットアップ"""
        self.queue = queue

    async def invoke(self, query: str, context: Dict[str, Any] = None):
        """エージェントを実行"""
        if context is None:
            context = {}

        # TODO: AgentCoreにデプロイ後、実際のBedrockランタイムと統合
        # 現在はプロンプトを返すのみ（AgentCoreが実際の処理を行う）
        return {
            "agent_name": self.name,
            "query": query,
            "context": context,
            "model": self.model
        }


class ConciergeAgent(BaseHRAgent):
    """候補者コンシェルジュエージェント"""

    def __init__(self):
        super().__init__("コンシェルジュ")

    async def assist_candidate(self, query: str, candidate_info: Dict[str, Any] = None):
        """候補者をアシスト"""
        context = {
            "candidate": candidate_info,
            "agent_type": "concierge"
        }
        return await self.invoke(query, context)

    async def answer_career_question(self, question: str, career_history: List[Dict] = None):
        """キャリアに関する質問に回答"""
        context = {
            "question": question,
            "career_history": career_history,
            "agent_type": "career_advisor"
        }

        prompt = f"""
候補者からのキャリア相談です：
{question}

経歴情報：
{career_history if career_history else "なし"}

親切で具体的なアドバイスを提供してください。
"""
        return await self.invoke(prompt, context)


class SkillParserAgent(BaseHRAgent):
    """スキル解析エージェント"""

    def __init__(self):
        super().__init__("スキル解析")

    async def parse_resume(self, resume_text: str):
        """履歴書からスキルを抽出"""
        context = {
            "source": "resume",
            "agent_type": "skill_parser"
        }
        return await self.invoke(resume_text, context)

    async def parse_github_profile(self, github_url: str):
        """GitHubプロフィールからスキルを抽出"""
        context = {
            "source": "github",
            "github_url": github_url,
            "agent_type": "skill_parser"
        }

        prompt = f"""
GitHubプロフィール（{github_url}）から技術スキルを分析してください。

以下を抽出：
1. 使用言語とその比率
2. 主要なプロジェクト
3. コントリビューション傾向
4. 技術スタック

注: 実際のGitHub APIアクセスが必要な場合は、適切なツールを使用してください。
"""
        return await self.invoke(prompt, context)

    async def extract_skills_from_text(self, text: str, source_type: str = "general"):
        """テキストからスキルを抽出"""
        context = {
            "source": source_type,
            "agent_type": "skill_parser"
        }
        return await self.invoke(text, context)


class JobMatcherAgent(BaseHRAgent):
    """求人マッチングエージェント"""

    def __init__(self):
        super().__init__("求人マッチング")

    async def match_candidate_to_jobs(
        self,
        candidate_profile: Dict[str, Any],
        available_jobs: List[Dict[str, Any]]
    ):
        """候補者と求人をマッチング"""
        context = {
            "candidate": candidate_profile,
            "jobs": available_jobs,
            "agent_type": "job_matcher"
        }

        prompt = f"""
候補者プロフィールと求人リストをマッチングしてください。

各求人について以下を評価：
1. スキルマッチ度（0-100%）
2. 経験マッチ度（0-100%）
3. 総合評価
4. マッチング理由
5. 懸念事項

上位5件の求人を推奨してください。
"""
        return await self.invoke(prompt, context)

    async def evaluate_fit(
        self,
        candidate_id: str,
        job_id: str,
        detailed_analysis: bool = False
    ):
        """個別のマッチング評価"""
        context = {
            "candidate_id": candidate_id,
            "job_id": job_id,
            "detailed": detailed_analysis,
            "agent_type": "job_matcher"
        }

        prompt = f"""
候補者ID: {candidate_id} と 求人ID: {job_id} の詳細マッチング分析を実行してください。

評価項目：
1. 必須要件の充足度
2. 歓迎要件の充足度
3. カルチャーフィット
4. 成長可能性
5. リスク要因

{"詳細な分析レポートを作成してください。" if detailed_analysis else "簡潔な評価を提供してください。"}
"""
        return await self.invoke(prompt, context)


class InterviewerCopilotAgent(BaseHRAgent):
    """面接官支援エージェント"""

    def __init__(self):
        super().__init__("面接支援")

    async def generate_interview_questions(
        self,
        job_role: str,
        interview_type: str = "general",
        difficulty: str = "medium",
        count: int = 5
    ):
        """面接質問を生成"""
        context = {
            "job_role": job_role,
            "interview_type": interview_type,
            "difficulty": difficulty,
            "agent_type": "interviewer_copilot"
        }

        prompt = f"""
{job_role} ポジションの {interview_type} 面接用の質問を {count} 個生成してください。
難易度: {difficulty}

各質問に以下を含めてください：
1. 質問文
2. 質問の意図
3. 評価ポイント
4. 期待される回答例
5. フォローアップ質問
"""
        return await self.invoke(prompt, context)

    async def evaluate_answer(self, question: str, answer: str, job_context: Dict = None):
        """回答を評価"""
        context = {
            "question": question,
            "answer": answer,
            "job_context": job_context,
            "agent_type": "interviewer_copilot"
        }

        prompt = f"""
面接での回答を評価してください。

質問: {question}
回答: {answer}

評価基準：
1. 回答の完成度（1-10）
2. 具体性（1-10）
3. 関連性（1-10）
4. コミュニケーション（1-10）

強みと改善点を指摘してください。
"""
        return await self.invoke(prompt, context)


# エージェントインスタンスのファクトリ関数
def create_hr_agent(agent_type: str) -> Optional[BaseHRAgent]:
    """指定されたタイプのHRエージェントを作成"""
    agents = {
        "concierge": ConciergeAgent,
        "skill_parser": SkillParserAgent,
        "job_matcher": JobMatcherAgent,
        "interviewer": InterviewerCopilotAgent
    }

    agent_class = agents.get(agent_type)
    if agent_class:
        return agent_class()
    return None