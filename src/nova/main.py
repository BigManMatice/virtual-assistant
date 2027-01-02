"""NOVA FastAPI application."""

from __future__ import annotations

import asyncio
import tempfile
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette.websockets import WebSocket, WebSocketDisconnect

from nova.application import (
    NovaApplication,
    NovaConflictError,
    NovaNotFoundError,
)
from nova.config import settings
from nova.dashboard import (
    dashboard_mission_workspace,
    dashboard_overview,
    dashboard_runtime,
)
from nova.database import get_session, init_db
from nova.models.agent import Agent
from nova.models.enums import MissionStatus, TaskStatus
from nova.models.mission import Mission
from nova.models.task import Task

_voice_model = None


class MissionCreate(BaseModel):
    title: str
    objective: str
    requester_id: str
    priority: str = "normal"
    risk_class: str = "medium"
    auto_plan: bool = False


class MissionOut(BaseModel):
    id: str
    title: str
    objective: str
    status: str
    priority: str
    risk_class: str
    created_at: str | None = None


class ApproveRequest(BaseModel):
    decision: str
    decided_by: str | None = None
    reason: str | None = None


class QueueProcessOut(BaseModel):
    processed: bool
    task_id: str | None = None
    task_status: str | None = None
    output: dict[str, Any] | None = None


class ChatRequest(BaseModel):
    message: str
    model: str | None = None
    language: str = "en"


class ChatResponse(BaseModel):
    response: str
    model: str
    provider: str
    cost_eur: float


class VoiceMissionRequest(BaseModel):
    transcript: str
    language: str = "nl"
    requester_id: str = "00000000-0000-0000-0000-000000000001"


class PlanResponse(BaseModel):
    mission_id: str
    status: str
    task_count: int
    tasks: list[dict[str, Any]]


class TaskUpdate(BaseModel):
    title: str | None = None
    objective: str | None = None
    assigned_agent_id: str | None = None
    acceptance_criteria: list[str] | None = None


class MissionUpdate(BaseModel):
    title: str | None = None
    priority: str | None = None


class AgentCreate(BaseModel):
    name: str
    role: str
    system_profile_version: str = "1.0"
    concurrency_limit: int = 1


class AgentUpdate(BaseModel):
    name: str | None = None
    role: str | None = None
    system_profile_version: str | None = None
    concurrency_limit: int | None = None
    enabled: bool | None = None


def get_db() -> Iterator[Session]:
    session = get_session()
    try:
        yield session
    finally:
        session.close()


class NovaAPI:
    """Groups NOVA HTTP routes and application dependencies."""

    def __init__(self) -> None:
        self.app = FastAPI(
            title="NOVA API",
            version="0.1.0",
            description="Local-first multi-agent personal AI system",
            lifespan=self.lifespan,
        )
        self._register_routes()

    @asynccontextmanager
    async def lifespan(self, app: FastAPI):
        init_db()
        yield

    def _application(self, session: Session) -> NovaApplication:
        return NovaApplication(session)

    @staticmethod
    def _raise_application_error(exc: Exception) -> None:
        if isinstance(exc, NovaNotFoundError):
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    def _register_routes(self) -> None:
        app = self.app
        dashboard_dir = Path(__file__).resolve().parents[2] / "static" / "dashboard"
        if dashboard_dir.exists():
            app.mount(
                "/dashboard-assets",
                StaticFiles(directory=str(dashboard_dir)),
                name="dashboard-assets",
            )

        @app.get("/")
        def root() -> dict[str, str]:
            return {"message": "NOVA API is running", "docs": "/docs"}

        @app.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
        def dashboard_page() -> HTMLResponse:
            index_file = dashboard_dir / "index.html"
            if not index_file.exists():
                return HTMLResponse(
                    "<main>NOVA dashboard files are not available.</main>",
                    status_code=503,
                )
            return HTMLResponse(index_file.read_text(encoding="utf-8"))

        @app.get("/missions/{mission_id}", response_class=HTMLResponse, include_in_schema=False)
        def mission_workspace_page(
            mission_id: str,
        ) -> HTMLResponse:
            index_file = dashboard_dir / "index.html"
            if not index_file.exists():
                return HTMLResponse(
                    "<main>NOVA dashboard files are not available.</main>",
                    status_code=503,
                )
            return HTMLResponse(index_file.read_text(encoding="utf-8"))

        @app.get("/api/v1/health")
        def health() -> dict[str, str]:
            return {
                "status": "ok",
                "service": "nova",
                "version": "0.1.0",
                "env": settings.nova_env,
            }

        @app.get("/api/v1/dashboard/overview")
        def dashboard_overview_api(
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            return dashboard_overview(session)

        @app.get("/api/v1/dashboard/missions/{mission_id}")
        def dashboard_mission_workspace_api(
            mission_id: str,
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            try:
                return dashboard_mission_workspace(session, mission_id)
            except LookupError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

        @app.get("/api/v1/dashboard/agents")
        def dashboard_agents_api(
            session: Session = Depends(get_db),
        ) -> list[dict[str, Any]]:
            return dashboard_overview(session)["agents"]

        @app.get("/api/v1/agents")
        def list_agents(
            session: Session = Depends(get_db),
        ) -> list[dict[str, Any]]:
            return [
                {
                    "id": str(agent.id),
                    "name": agent.name,
                    "role": agent.role,
                    "system_profile_version": agent.system_profile_version,
                    "enabled": agent.enabled,
                    "concurrency_limit": agent.concurrency_limit,
                    "created_at": agent.created_at.isoformat() if agent.created_at else None,
                }
                for agent in session.query(Agent).order_by(Agent.name.asc()).all()
            ]

        @app.post("/api/v1/agents")
        def create_agent(
            payload: AgentCreate,
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            name = payload.name.strip()
            role = payload.role.strip().lower().replace("-", "_").replace(" ", "_")
            if not name or not role:
                raise HTTPException(status_code=400, detail="Name and role are required")
            existing = session.query(Agent).filter_by(name=name).first()
            if existing:
                raise HTTPException(status_code=409, detail="Agent name already exists")
            agent = Agent(
                name=name,
                role=role,
                system_profile_version=payload.system_profile_version,
                enabled=True,
                concurrency_limit=max(1, payload.concurrency_limit),
            )
            session.add(agent)
            session.commit()
            session.refresh(agent)
            return {
                "id": str(agent.id),
                "name": agent.name,
                "role": agent.role,
                "system_profile_version": agent.system_profile_version,
                "enabled": agent.enabled,
                "concurrency_limit": agent.concurrency_limit,
            }

        @app.patch("/api/v1/agents/{agent_id}")
        def update_agent(
            agent_id: str,
            payload: AgentUpdate,
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            try:
                uid = UUID(agent_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid agent id") from exc
            agent = session.query(Agent).filter_by(id=uid).first()
            if agent is None:
                raise HTTPException(status_code=404, detail="Agent not found")
            if payload.name is not None:
                agent.name = payload.name.strip()
            if payload.role is not None:
                agent.role = payload.role.strip().lower().replace("-", "_").replace(" ", "_")
            if payload.system_profile_version is not None:
                agent.system_profile_version = payload.system_profile_version
            if payload.concurrency_limit is not None:
                agent.concurrency_limit = max(1, payload.concurrency_limit)
            if payload.enabled is not None:
                agent.enabled = payload.enabled
            session.add(agent)
            session.commit()
            session.refresh(agent)
            return {
                "id": str(agent.id),
                "name": agent.name,
                "role": agent.role,
                "system_profile_version": agent.system_profile_version,
                "enabled": agent.enabled,
                "concurrency_limit": agent.concurrency_limit,
            }

        @app.get("/api/v1/dashboard/approvals")
        def dashboard_approvals_api(
            session: Session = Depends(get_db),
        ) -> list[dict[str, Any]]:
            return dashboard_overview(session)["approvals"]

        @app.get("/api/v1/dashboard/activity")
        def dashboard_activity_api(
            session: Session = Depends(get_db),
        ) -> list[dict[str, Any]]:
            return dashboard_overview(session)["activity"]

        @app.post("/api/v1/dashboard/chat")
        def dashboard_chat_api(
            payload: ChatRequest,
            session: Session = Depends(get_db),
        ) -> ChatResponse:
            result = self._application(session).chat(
                message=payload.message,
                model=payload.model,
                language=payload.language,
            )
            return ChatResponse(**result)

        @app.post("/api/v1/dashboard/voice/transcribe")
        async def dashboard_voice_transcribe(
            request: Request,
        ) -> dict[str, Any]:
            audio = await request.body()
            if len(audio) < 100:
                raise HTTPException(status_code=400, detail="Empty audio recording")
            extension = request.headers.get("x-audio-extension", "webm")
            if extension not in {"webm", "ogg"}:
                extension = "webm"

            temp_path: str | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    suffix=f".{extension}",
                    delete=False,
                ) as temp_file:
                    temp_file.write(audio)
                    temp_path = temp_file.name

                try:
                    from faster_whisper import WhisperModel
                    global _voice_model
                    if _voice_model is None:
                        _voice_model = WhisperModel(
                            "small",
                            device="cpu",
                            compute_type="int8",
                        )
                    model = _voice_model
                except Exception as exc:
                    raise HTTPException(
                        status_code=503,
                        detail=f"Speech transcription unavailable: {exc}",
                    ) from exc

                segments, info = model.transcribe(
                    temp_path,
                    beam_size=5,
                    language=None,
                    vad_filter=True,
                    no_speech_threshold=0.6,
                    condition_on_previous_text=False,
                )
                text = " ".join(segment.text for segment in segments).strip()
                if not text:
                    return {
                        "text": "",
                        "language": "unknown",
                        "language_probability": 0.0,
                    }
                return {
                    "text": text,
                    "language": info.language,
                    "language_probability": float(info.language_probability),
                }
            finally:
                if temp_path:
                    try:
                        Path(temp_path).unlink(missing_ok=True)
                    except OSError:
                        pass

        @app.post("/api/v1/dashboard/voice-mission")
        def dashboard_voice_mission_api(
            payload: VoiceMissionRequest,
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            transcript = payload.transcript.strip()
            if not transcript:
                raise HTTPException(status_code=400, detail="Empty transcription")

            application = self._application(session)
            title = transcript.strip()
            if len(title) > 255:
                title = title[:252].rstrip() + "..."
            mission = application.create_mission(
                title=f"Voice mission: {title}",
                objective=transcript,
                requester_id=payload.requester_id,
                priority="normal",
                risk_class="medium",
                auto_plan=False,
            )
            application.audit.log_event(
                mission_id=mission.id,
                actor_type="voice",
                actor_id="browser-stt",
                event_type="voice_transcribed",
                target_type="mission",
                target_id=str(mission.id),
                policy_decision=None,
                result="ok",
                metadata_redacted={
                    "source": "speech",
                    "language": payload.language,
                    "transcript": transcript,
                },
            )
            planned = application.plan_mission(str(mission.id))
            application.start_mission(str(mission.id))
            return {
                "mission_id": str(mission.id),
                "title": mission.title,
                "status": mission.status.value,
                "task_count": planned["task_count"],
                "tasks": planned["tasks"],
                "response": (
                    f"Ik heb je opdracht opgesplitst in {planned['task_count']} taken."
                    if payload.language == "nl"
                    else f"I split your request into {planned['task_count']} tasks."
                ),
            }

        @app.post("/api/v1/dashboard/pause")
        def dashboard_pause() -> dict[str, Any]:
            return dashboard_runtime.pause()

        @app.post("/api/v1/dashboard/resume")
        def dashboard_resume() -> dict[str, Any]:
            return dashboard_runtime.resume()

        @app.post("/api/v1/dashboard/emergency-stop")
        def dashboard_emergency_stop() -> dict[str, Any]:
            return dashboard_runtime.emergency_stop()

        @app.post("/api/v1/missions/{mission_id}/pause")
        def pause_mission(
            mission_id: str,
            session: Session = Depends(get_db),
        ) -> dict[str, str]:
            try:
                uid = UUID(mission_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid mission id") from exc
            mission = session.query(Mission).filter_by(id=uid).first()
            if mission is None:
                raise HTTPException(status_code=404, detail="Mission not found")
            if mission.status == MissionStatus.RUNNING:
                mission.transition(MissionStatus.PAUSING)
                session.commit()
                mission.transition(MissionStatus.PAUSED)
                session.commit()
            else:
                raise HTTPException(
                    status_code=409,
                    detail=f"Mission is {mission.status.value}, not running",
                )
            return {"id": str(mission.id), "status": mission.status.value}

        @app.post("/api/v1/missions/{mission_id}/resume")
        def resume_mission(
            mission_id: str,
            session: Session = Depends(get_db),
        ) -> dict[str, str]:
            try:
                uid = UUID(mission_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid mission id") from exc
            mission = session.query(Mission).filter_by(id=uid).first()
            if mission is None:
                raise HTTPException(status_code=404, detail="Mission not found")
            if mission.status != MissionStatus.PAUSED:
                raise HTTPException(
                    status_code=409,
                    detail=f"Mission is {mission.status.value}, not paused",
                )
            mission.transition(MissionStatus.QUEUED)
            session.commit()
            return {"id": str(mission.id), "status": mission.status.value}

        @app.post("/api/v1/missions/{mission_id}/cancel")
        def cancel_mission(
            mission_id: str,
            session: Session = Depends(get_db),
        ) -> dict[str, str]:
            try:
                uid = UUID(mission_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid mission id") from exc
            mission = session.query(Mission).filter_by(id=uid).first()
            if mission is None:
                raise HTTPException(status_code=404, detail="Mission not found")
            try:
                mission.transition(MissionStatus.CANCELLED)
            except ValueError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
            session.commit()
            return {"id": str(mission.id), "status": mission.status.value}

        @app.post("/api/v1/missions/{mission_id}/start")
        def start_mission(
            mission_id: str,
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            try:
                return self._application(session).start_mission(mission_id)
            except (NovaConflictError, NovaNotFoundError) as exc:
                self._raise_application_error(exc)

        @app.patch("/api/v1/missions/{mission_id}")
        def update_mission(
            mission_id: str,
            payload: MissionUpdate,
            session: Session = Depends(get_db),
        ) -> dict[str, str]:
            try:
                uid = UUID(mission_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid mission id") from exc
            mission = session.query(Mission).filter_by(id=uid).first()
            if mission is None:
                raise HTTPException(status_code=404, detail="Mission not found")
            if payload.title is not None:
                mission.title = payload.title
            if payload.priority is not None:
                mission.priority = payload.priority
            session.add(mission)
            session.commit()
            session.refresh(mission)
            return {
                "id": str(mission.id),
                "title": mission.title,
                "priority": mission.priority,
                "status": mission.status.value,
            }

        @app.patch("/api/v1/tasks/{task_id}")
        def update_task(
            task_id: str,
            payload: TaskUpdate,
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            try:
                uid = UUID(task_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid task id") from exc
            task = session.query(Task).filter_by(id=uid).first()
            if task is None:
                raise HTTPException(status_code=404, detail="Task not found")
            if payload.title is not None:
                task.title = payload.title
            if payload.objective is not None:
                task.objective = payload.objective
            if payload.assigned_agent_id is not None:
                task.assigned_agent_id = payload.assigned_agent_id
            if payload.acceptance_criteria is not None:
                task.acceptance_criteria = payload.acceptance_criteria
            session.add(task)
            session.commit()
            session.refresh(task)
            return {
                "id": str(task.id),
                "title": task.title,
                "objective": task.objective,
                "status": task.status.value,
                "assigned_agent_id": task.assigned_agent_id,
                "acceptance_criteria": task.acceptance_criteria,
            }

        @app.post("/api/v1/tasks/{task_id}/pause")
        def pause_task(
            task_id: str,
            session: Session = Depends(get_db),
        ) -> dict[str, str]:
            try:
                uid = UUID(task_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid task id") from exc
            task = session.query(Task).filter_by(id=uid).first()
            if task is None:
                raise HTTPException(status_code=404, detail="Task not found")
            try:
                task.transition(TaskStatus.PAUSED)
            except ValueError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
            session.add(task)
            session.commit()
            return {"id": str(task.id), "status": task.status.value}

        @app.post("/api/v1/tasks/{task_id}/resume")
        def resume_task(
            task_id: str,
            session: Session = Depends(get_db),
        ) -> dict[str, str]:
            try:
                uid = UUID(task_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid task id") from exc
            task = session.query(Task).filter_by(id=uid).first()
            if task is None:
                raise HTTPException(status_code=404, detail="Task not found")
            if task.status != TaskStatus.PAUSED:
                raise HTTPException(
                    status_code=409,
                    detail=f"Task is {task.status.value}, not paused",
                )
            task.transition(TaskStatus.READY)
            session.add(task)
            session.commit()
            return {"id": str(task.id), "status": task.status.value}

        @app.websocket("/ws/v1/dashboard")
        async def dashboard_socket(websocket: WebSocket) -> None:
            await websocket.accept()
            try:
                while True:
                    session = get_session()
                    try:
                        await websocket.send_json(dashboard_overview(session))
                    finally:
                        session.close()
                    await asyncio.sleep(2)
            except WebSocketDisconnect:
                return

        @app.post("/api/v1/missions", response_model=MissionOut)
        def create_mission(
            payload: MissionCreate,
            session: Session = Depends(get_db),
        ) -> MissionOut:
            try:
                mission = self._application(session).create_mission(
                    title=payload.title,
                    objective=payload.objective,
                    requester_id=payload.requester_id,
                    priority=payload.priority,
                    risk_class=payload.risk_class,
                    auto_plan=payload.auto_plan,
                )
            except (NovaConflictError, NovaNotFoundError) as exc:
                self._raise_application_error(exc)

            return MissionOut(
                id=str(mission.id),
                title=mission.title,
                objective=mission.objective,
                status=mission.status.value,
                priority=mission.priority,
                risk_class=mission.risk_class,
                created_at=(
                    mission.created_at.isoformat()
                    if mission.created_at
                    else None
                ),
            )

        @app.get("/api/v1/missions/{mission_id}")
        def get_mission(
            mission_id: str,
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            try:
                return self._application(session).get_mission(mission_id)
            except (NovaConflictError, NovaNotFoundError) as exc:
                self._raise_application_error(exc)

        @app.post("/api/v1/tasks/{task_id}/approve")
        def approve_task(
            task_id: str,
            payload: ApproveRequest,
            session: Session = Depends(get_db),
        ) -> dict[str, Any]:
            try:
                return self._application(session).decide_task_approval(
                    task_id=task_id,
                    decision=payload.decision,
                    decided_by=payload.decided_by,
                    reason=payload.reason,
                )
            except (NovaConflictError, NovaNotFoundError) as exc:
                self._raise_application_error(exc)

        @app.post(
            "/api/v1/queue/process",
            response_model=QueueProcessOut,
        )
        def process_queue(
            session: Session = Depends(get_db),
        ) -> QueueProcessOut:
            result = self._application(session).process_queue()
            return QueueProcessOut(
                processed=result["processed"],
                task_id=result.get("task_id"),
                task_status=result.get("task_status"),
                output=result.get("output"),
            )

        @app.post("/api/v1/queue/process-many")
        def process_queue_many(limit: int = 4) -> list[dict[str, Any]]:
            bounded_limit = max(1, min(limit, 8))

            def process_one(_: int) -> dict[str, Any]:
                session = get_session()
                try:
                    return NovaApplication(session).process_queue()
                finally:
                    session.close()

            with ThreadPoolExecutor(max_workers=bounded_limit) as executor:
                results = list(executor.map(process_one, range(bounded_limit)))
            return results

        @app.post(
            "/api/v1/missions/{mission_id}/plan",
            response_model=PlanResponse,
        )
        def plan_mission(
            mission_id: str,
            session: Session = Depends(get_db),
        ) -> PlanResponse:
            try:
                result = self._application(session).plan_mission(mission_id)
            except (NovaConflictError, NovaNotFoundError) as exc:
                self._raise_application_error(exc)
            return PlanResponse(**result)

        @app.post("/api/v1/chat", response_model=ChatResponse)
        def chat(
            payload: ChatRequest,
            session: Session = Depends(get_db),
        ) -> ChatResponse:
            result = self._application(session).chat(
                message=payload.message,
                model=payload.model,
                language=payload.language,
            )
            return ChatResponse(**result)


nova_api = NovaAPI()
app = nova_api.app
