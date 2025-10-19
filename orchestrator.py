"""
オーケストレーターエージェント
複数のエージェントを調整し、複雑なタスクを実行
"""
import asyncio
import json
from typing import Dict, Any, List, Optional
from enum import Enum
from hr_agents import create_hr_agent


class TaskType(Enum):
    """タスクタイプの定義"""
    CANDIDATE_SUPPORT = "candidate_support"
    SKILL_ANALYSIS = "skill_analysis"
    JOB_MATCHING = "job_matching"
    INTERVIEW_SUPPORT = "interview_support"
    COMPLEX_WORKFLOW = "complex_workflow"


class OrchestratorAgent:
    """複数のエージェントを調整するオーケストレーター"""

    def __init__(self):
        self.agents = {}
        self.task_history = []
        self.current_session = None

    async def process_request(
        self,
        request: str,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """ユーザーリクエストを処理"""

        # タスクタイプを判定
        task_type = self._identify_task_type(request, context)

        # タスクタイプに基づいて処理を振り分け
        if task_type == TaskType.COMPLEX_WORKFLOW:
            return await self._handle_complex_workflow(request, context)
        else:
            return await self._handle_simple_task(task_type, request, context)

    def _identify_task_type(
        self,
        request: str,
        context: Dict[str, Any] = None
    ) -> TaskType:
        """リクエストからタスクタイプを判定"""

        request_lower = request.lower()

        # キーワードベースの判定
        if any(word in request_lower for word in ["求人", "マッチング", "適合", "job match"]):
            return TaskType.JOB_MATCHING

        elif any(word in request_lower for word in ["スキル", "解析", "抽出", "skill", "parse"]):
            return TaskType.SKILL_ANALYSIS

        elif any(word in request_lower for word in ["面接", "質問", "interview", "question"]):
            return TaskType.INTERVIEW_SUPPORT

        elif any(word in request_lower for word in ["相談", "キャリア", "転職", "career"]):
            return TaskType.CANDIDATE_SUPPORT

        # 複数のキーワードが含まれる場合は複雑なワークフロー
        keyword_count = sum([
            "求人" in request_lower or "job" in request_lower,
            "スキル" in request_lower or "skill" in request_lower,
            "面接" in request_lower or "interview" in request_lower,
        ])

        if keyword_count >= 2:
            return TaskType.COMPLEX_WORKFLOW

        # デフォルトは候補者サポート
        return TaskType.CANDIDATE_SUPPORT

    async def _handle_simple_task(
        self,
        task_type: TaskType,
        request: str,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """単一タスクを処理"""

        agent_mapping = {
            TaskType.CANDIDATE_SUPPORT: "concierge",
            TaskType.SKILL_ANALYSIS: "skill_parser",
            TaskType.JOB_MATCHING: "job_matcher",
            TaskType.INTERVIEW_SUPPORT: "interviewer"
        }

        agent_type = agent_mapping.get(task_type)
        if not agent_type:
            return {
                "status": "error",
                "message": f"Unknown task type: {task_type}"
            }

        # エージェントを取得または作成
        agent = self._get_or_create_agent(agent_type)

        # エージェントを実行
        result = await agent.invoke(request, context)

        # 履歴に記録
        self._record_task(task_type, request, result)

        return {
            "status": "success",
            "task_type": task_type.value,
            "agent": agent_type,
            "result": result
        }

    async def _handle_complex_workflow(
        self,
        request: str,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """複雑なワークフローを処理"""

        workflow_steps = self._plan_workflow(request, context)
        results = {}

        for step in workflow_steps:
            step_result = await self._execute_workflow_step(step, context)
            results[step["name"]] = step_result

            # 前のステップの結果を次のコンテキストに追加
            if context is None:
                context = {}
            context[f"{step['name']}_result"] = step_result

        return {
            "status": "success",
            "task_type": TaskType.COMPLEX_WORKFLOW.value,
            "workflow": workflow_steps,
            "results": results
        }

    def _plan_workflow(
        self,
        request: str,
        context: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """ワークフローを計画"""

        workflow = []

        # リクエストを分析してワークフローを構築
        request_lower = request.lower()

        # 例: 「候補者のスキルを解析して、適切な求人をマッチングしてください」
        if "スキル" in request_lower and "マッチング" in request_lower:
            workflow.append({
                "name": "skill_analysis",
                "agent": "skill_parser",
                "description": "スキルを解析"
            })
            workflow.append({
                "name": "job_matching",
                "agent": "job_matcher",
                "description": "求人とマッチング",
                "depends_on": ["skill_analysis"]
            })

        # 例: 「面接の準備をして、求人とマッチングしてください」
        elif "面接" in request_lower and "求人" in request_lower:
            workflow.append({
                "name": "job_matching",
                "agent": "job_matcher",
                "description": "求人とマッチング"
            })
            workflow.append({
                "name": "interview_prep",
                "agent": "interviewer",
                "description": "面接準備",
                "depends_on": ["job_matching"]
            })

        else:
            # デフォルトワークフロー
            workflow.append({
                "name": "analysis",
                "agent": "concierge",
                "description": "リクエスト分析"
            })

        return workflow

    async def _execute_workflow_step(
        self,
        step: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> Any:
        """ワークフローの1ステップを実行"""

        agent_type = step["agent"]
        agent = self._get_or_create_agent(agent_type)

        # 依存関係がある場合は、前のステップの結果を含める
        if "depends_on" in step and context:
            step_context = {}
            for dep in step["depends_on"]:
                dep_key = f"{dep}_result"
                if dep_key in context:
                    step_context[dep] = context[dep_key]

            # 元のコンテキストとマージ
            if context:
                step_context.update(context)
            context = step_context

        # エージェントを実行
        return await agent.invoke(step.get("prompt", step["description"]), context)

    def _get_or_create_agent(self, agent_type: str):
        """エージェントを取得または作成"""
        if agent_type not in self.agents:
            self.agents[agent_type] = create_hr_agent(agent_type)
        return self.agents[agent_type]

    def _record_task(
        self,
        task_type: TaskType,
        request: str,
        result: Any
    ):
        """タスクを履歴に記録"""
        self.task_history.append({
            "task_type": task_type.value,
            "request": request,
            "result": result,
            "timestamp": asyncio.get_event_loop().time()
        })

    async def create_recruitment_workflow(
        self,
        job_requirements: Dict[str, Any],
        candidate_pool: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """採用ワークフロー全体を実行"""

        results = {}

        # Step 1: 候補者のスキル解析
        skill_parser = self._get_or_create_agent("skill_parser")
        parsed_candidates = []

        for candidate in candidate_pool:
            skills = await skill_parser.parse_resume(
                candidate.get("resume", "")
            )
            candidate["parsed_skills"] = skills
            parsed_candidates.append(candidate)

        results["skill_parsing"] = {
            "candidates_processed": len(parsed_candidates)
        }

        # Step 2: マッチング
        job_matcher = self._get_or_create_agent("job_matcher")
        matches = []

        for candidate in parsed_candidates:
            match_result = await job_matcher.evaluate_fit(
                candidate.get("id", ""),
                job_requirements.get("id", ""),
                detailed_analysis=True
            )
            matches.append({
                "candidate": candidate,
                "match_result": match_result
            })

        # マッチスコアでソート
        matches.sort(
            key=lambda x: x.get("match_result", {}).get("score", 0),
            reverse=True
        )
        results["matching"] = matches[:10]  # 上位10名

        # Step 3: 面接準備
        interviewer = self._get_or_create_agent("interviewer")
        interview_prep = await interviewer.generate_interview_questions(
            job_role=job_requirements.get("title", ""),
            interview_type="technical",
            count=10
        )
        results["interview_preparation"] = interview_prep

        return {
            "status": "success",
            "workflow": "complete_recruitment",
            "results": results,
            "summary": {
                "candidates_processed": len(candidate_pool),
                "top_matches": len(results["matching"])
            }
        }

    def get_task_history(self) -> List[Dict[str, Any]]:
        """タスク履歴を取得"""
        return self.task_history

    def clear_history(self):
        """履歴をクリア"""
        self.task_history = []

    def get_agent_status(self) -> Dict[str, Any]:
        """エージェントの状態を取得"""
        return {
            "active_agents": list(self.agents.keys()),
            "task_count": len(self.task_history),
            "session": self.current_session
        }