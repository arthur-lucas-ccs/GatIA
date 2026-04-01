from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from uuid import uuid4
from typing import Callable, Any

try:
    import google.generativeai as genai
    from google.generativeai import types
    import google.auth
    import google.auth.transport.requests
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

from .commands import build_command_backlog
from .models import PermissionDenial, UsageSummary
from .port_manifest import PortManifest, build_port_manifest
from .session_store import StoredSession, load_session, save_session
from .tools import build_tool_backlog, execute_tool
from .transcript import TranscriptStore
from .system_init import build_system_init_message


def get_tool_definitions() -> list[types.Tool]:
    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="FileReadTool",
                    description="Lê o conteúdo de um arquivo do workspace local.",
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={
                            "file_path": types.Schema(
                                type="STRING",
                                description="O caminho relativo do arquivo a ser lido (ex: src/main.py).",
                            ),
                        },
                        required=["file_path"],
                    ),
                ),
                types.FunctionDeclaration(
                    name="FileEditTool",
                    description="Edita um arquivo do workspace local através de uma substituição de string. Você deve fornecer o texto original exato para ser substituído.",
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={
                            "file_path": types.Schema(
                                type="STRING",
                                description="O caminho relativo do arquivo (ex: src/main.py).",
                            ),
                            "old_string": types.Schema(
                                type="STRING",
                                description="O texto exato que existe no arquivo e que você deseja remover/substituir.",
                            ),
                            "new_string": types.Schema(
                                type="STRING",
                                description="O novo texto que você deseja inserir no lugar do original.",
                            ),
                        },
                        required=["file_path", "old_string", "new_string"],
                    ),
                )
            ]
        )
    ]


@dataclass(frozen=True)
class QueryEngineConfig:
    max_turns: int = 8
    max_budget_tokens: int = 2000
    compact_after_turns: int = 12
    structured_output: bool = False
    structured_retry_limit: int = 2


@dataclass(frozen=True)
class TurnResult:
    prompt: str
    output: str
    matched_commands: tuple[str, ...]
    matched_tools: tuple[str, ...]
    permission_denials: tuple[PermissionDenial, ...]
    usage: UsageSummary
    stop_reason: str


@dataclass
class QueryEnginePort:
    manifest: PortManifest
    config: QueryEngineConfig = field(default_factory=QueryEngineConfig)
    session_id: str = field(default_factory=lambda: uuid4().hex)
    mutable_messages: list[types.Content] = field(default_factory=list)
    permission_denials: list[PermissionDenial] = field(default_factory=list)
    total_usage: UsageSummary = field(default_factory=UsageSummary)
    transcript_store: TranscriptStore = field(default_factory=TranscriptStore)
    session_balance: float = 10.0  # Saldo inicial fictício de $10.00
    tool_permission_callback: Callable[[str, dict[str, Any]], bool] | None = None

    def get_current_cost(self, input_tokens: int, output_tokens: int) -> float:
        # Preços médios Gemini 1.5 Pro (estimados): 
        # Input: $3.50 / 1M tokens -> $0.0000035 por token
        # Output: $10.50 / 1M tokens -> $0.0000105 por token
        return (input_tokens * 0.0000035) + (output_tokens * 0.0000105)

    @property
    def total_cost(self) -> float:
        return self.get_current_cost(self.total_usage.input_tokens, self.total_usage.output_tokens)

    @property
    def remaining_balance(self) -> float:
        return self.session_balance - self.total_cost

    @classmethod
    def from_workspace(cls) -> 'QueryEnginePort':
        return cls(manifest=build_port_manifest())

    @classmethod
    def from_saved_session(cls, session_id: str) -> 'QueryEnginePort':
        stored = load_session(session_id)
        # Note: This simple port doesn't restore full types.Content history yet
        # but we'll improve it to at least keep the user messages for now
        messages = [types.Content(role="user", parts=[types.Part.from_text(text=m)]) for m in stored.messages]
        transcript = TranscriptStore(entries=list(stored.messages), flushed=True)
        return cls(
            manifest=build_port_manifest(),
            session_id=stored.session_id,
            mutable_messages=messages,
            total_usage=UsageSummary(stored.input_tokens, stored.output_tokens),
            transcript_store=transcript,
        )

    def submit_message(
        self,
        prompt: str,
        matched_commands: tuple[str, ...] = (),
        matched_tools: tuple[str, ...] = (),
        denied_tools: tuple[PermissionDenial, ...] = (),
    ) -> TurnResult:
        if len(self.mutable_messages) >= self.config.max_turns * 2: # User + Assistant
            output = f'Max turns reached before processing prompt: {prompt}'
            return TurnResult(
                prompt=prompt,
                output=output,
                matched_commands=matched_commands,
                matched_tools=matched_tools,
                permission_denials=denied_tools,
                usage=self.total_usage,
                stop_reason='max_turns_reached',
            )

        api_key = os.environ.get("GOOGLE_API_KEY")
        is_error = False
        if HAS_GEMINI:
            output = self._call_gemini(prompt)
            if output.startswith("Erro de Autenticação:") or output.startswith("Gemini Error:"):
                is_error = True
        else:
            summary_lines = [
                f'Prompt: {prompt}',
                f'Matched commands: {", ".join(matched_commands) if matched_commands else "none"}',
                f'Matched tools: {", ".join(matched_tools) if matched_tools else "none"}',
                f'Permission denials: {len(denied_tools)}',
            ]
            if not HAS_GEMINI:
                summary_lines.append("(Note: google-genai not installed)")
            output = self._format_output(summary_lines)

        projected_usage = self.total_usage.add_turn(prompt, output)
        stop_reason = 'completed'
        if projected_usage.input_tokens + projected_usage.output_tokens > self.config.max_budget_tokens:
            stop_reason = 'max_budget_reached'
        
        # Only add to history if it was successful
        if not is_error:
            self.mutable_messages.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt)]))
            self.mutable_messages.append(types.Content(role="model", parts=[types.Part.from_text(text=output)]))
            
        self.transcript_store.append(prompt)
        self.permission_denials.extend(denied_tools)
        self.total_usage = projected_usage
        self.compact_messages_if_needed()
        return TurnResult(
            prompt=prompt,
            output=output,
            matched_commands=matched_commands,
            matched_tools=matched_tools,
            permission_denials=denied_tools,
            usage=self.total_usage,
            stop_reason=stop_reason,
        )

    def _get_client(self) -> genai.Client | str:
        # MODO INTEGRADO (TENTATIVA DE BYPASS)
        try:
            creds, project = google.auth.default()
            auth_req = google.auth.transport.requests.Request()
            creds.refresh(auth_req)
            
            # Tentamos inicializar o cliente APENAS com as credenciais,
            # sem passar API_KEY e sem ativar vertexai=True explicitamente 
            # para ver se ele usa o canal de 'Generative Language' com seu token.
            return genai.Client(
                credentials=creds
            )
        except Exception as e:
            return f"Erro ao capturar sua identidade: {str(e)}\n\nRode: 'gcloud auth application-default login'"

    def _call_gemini(self, prompt: str) -> str:
        try:
            # 1. Remove qualquer API Key do ambiente para evitar o erro de exclusividade
            os.environ.pop("GOOGLE_API_KEY", None)

            # 2. Captura sua identidade (gcloud)
            creds, project = google.auth.default(
                scopes=['https://www.googleapis.com/auth/generative-language']
            )
            auth_req = google.auth.transport.requests.Request()
            creds.refresh(auth_req)
            
            # 3. Configura a biblioteca apenas com Credenciais
            genai.configure(credentials=creds)
            
            # 4. Inicializa o modelo
            model = genai.GenerativeModel(
                model_name="gemini-1.5-pro",
                system_instruction=build_system_init_message()
            )
            
            # 5. Envia a mensagem
            response = model.generate_content(prompt)
            return response.text
            
        except Exception as e:
            # Fallback para o Flash se o Pro falhar
            try:
                os.environ.pop("GOOGLE_API_KEY", None)
                genai.configure(credentials=creds)
                model_flash = genai.GenerativeModel("gemini-1.5-flash")
                return model_flash.generate_content(prompt).text
            except:
                return f"Gemini Error: {str(e)}"

    def stream_submit_message(
        self,
        prompt: str,
        matched_commands: tuple[str, ...] = (),
        matched_tools: tuple[str, ...] = (),
        denied_tools: tuple[PermissionDenial, ...] = (),
    ):
        yield {'type': 'message_start', 'session_id': self.session_id, 'prompt': prompt}
        if matched_commands:
            yield {'type': 'command_match', 'commands': matched_commands}
        if matched_tools:
            yield {'type': 'tool_match', 'tools': matched_tools}
        if denied_tools:
            yield {'type': 'permission_denial', 'denials': [denial.tool_name for denial in denied_tools]}
        result = self.submit_message(prompt, matched_commands, matched_tools, denied_tools)
        yield {'type': 'message_delta', 'text': result.output}
        yield {
            'type': 'message_stop',
            'usage': {'input_tokens': result.usage.input_tokens, 'output_tokens': result.usage.output_tokens},
            'stop_reason': result.stop_reason,
            'transcript_size': len(self.transcript_store.entries),
        }

    def compact_messages_if_needed(self) -> None:
        if len(self.mutable_messages) > self.config.compact_after_turns:
            self.mutable_messages[:] = self.mutable_messages[-self.config.compact_after_turns :]
        self.transcript_store.compact(self.config.compact_after_turns)

    def replay_user_messages(self) -> tuple[str, ...]:
        return self.transcript_store.replay()

    def flush_transcript(self) -> None:
        self.transcript_store.flush()

    def persist_session(self) -> str:
        self.flush_transcript()
        path = save_session(
            StoredSession(
                session_id=self.session_id,
                messages=tuple(self.mutable_messages),
                input_tokens=self.total_usage.input_tokens,
                output_tokens=self.total_usage.output_tokens,
            )
        )
        return str(path)

    def _format_output(self, summary_lines: list[str]) -> str:
        if self.config.structured_output:
            payload = {
                'summary': summary_lines,
                'session_id': self.session_id,
            }
            return self._render_structured_output(payload)
        return '\n'.join(summary_lines)

    def _render_structured_output(self, payload: dict[str, object]) -> str:
        last_error: Exception | None = None
        for _ in range(self.config.structured_retry_limit):
            try:
                return json.dumps(payload, indent=2)
            except (TypeError, ValueError) as exc:  # pragma: no cover - defensive branch
                last_error = exc
                payload = {'summary': ['structured output retry'], 'session_id': self.session_id}
        raise RuntimeError('structured output rendering failed') from last_error

    def render_summary(self) -> str:
        command_backlog = build_command_backlog()
        tool_backlog = build_tool_backlog()
        sections = [
            '# Python Porting Workspace Summary',
            '',
            self.manifest.to_markdown(),
            '',
            f'Command surface: {len(command_backlog.modules)} mirrored entries',
            *command_backlog.summary_lines()[:10],
            '',
            f'Tool surface: {len(tool_backlog.modules)} mirrored entries',
            *tool_backlog.summary_lines()[:10],
            '',
            f'Session id: {self.session_id}',
            f'Conversation turns stored: {len(self.mutable_messages)}',
            f'Permission denials tracked: {len(self.permission_denials)}',
            f'Usage totals: in={self.total_usage.input_tokens} out={self.total_usage.output_tokens}',
            f'Max turns: {self.config.max_turns}',
            f'Max budget tokens: {self.config.max_budget_tokens}',
            f'Transcript flushed: {self.transcript_store.flushed}',
        ]
        return '\n'.join(sections)
