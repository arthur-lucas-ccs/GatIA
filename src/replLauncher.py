from __future__ import annotations

import os
import sys
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.live import Live
from rich.spinner import Spinner
from rich.table import Table
from rich.text import Text
from rich.prompt import Confirm

from .query_engine import QueryEnginePort

console = Console()

# --- PALETA DRACULA ---
PURPLE = "bold #bd93f9"
PINK = "bold #ff79c6"
GREEN = "bold #50fa7b"
CYAN = "bold #8be9fd"
YELLOW = "bold #f1fa8c"
COMMENT = "#6272a4"

# Mascote GatIA (Gatinho corrigido sem tags voadoras)
GATIA_CAT_LINES = [
    f"[{PINK}]  /\\_/\\ [/{PINK}]",
    f"[{PURPLE}] ( o.o )[/{PURPLE}]",
    f"[{PURPLE}]  > ^ < [/{PURPLE}]"
]

# Gato do Banner (Dormindo)
GATIA_CAT_BANNER_LINES = [
    f"[{PURPLE}]      |\\      _,,,---,,_ [/{PURPLE}]",
    f"[{PINK}]ZZZzz[/{PINK}][{PURPLE}] /,`.-'`'    -.  ;-;;,_ [/{PURPLE}]",
    f"[{PURPLE}]     |,4-  ) )-,_. ,\\ (  `'-' [/{PURPLE}]",
    f"[{PURPLE}]    '---''(_/--'  `-'\\_) [/{PURPLE}]"
]

def build_repl_banner(engine: QueryEnginePort) -> Panel:
    title = Text.assemble(
        (" ✦ ", PINK),
        ("GatIA TERMINAL", "bold white"),
        (" ✦ ", PINK)
    )
    
    content_table = Table.grid(padding=(0, 3))
    content_table.add_column()
    content_table.add_column()
    
    info_lines = [
        f"[{PURPLE}]Modelo:[/{PURPLE}] [bold white]Gemini 1.5 Pro[/bold white]",
        f"[{PURPLE}]Arquivos:[/{PURPLE}] [bold white]{engine.manifest.total_python_files}[/bold white]",
        f"[{PURPLE}]Sessão:[/{PURPLE}] [bold white]{engine.session_id[:8]}[/bold white]",
        "",
        f"[{COMMENT}]Digite [bold]/exit[/bold] para sair ou [bold]/clear[/bold] para limpar[/{COMMENT}]"
    ]
    
    cat_text = Text.from_markup("\n".join(GATIA_CAT_BANNER_LINES))
    
    content_table.add_row(
        cat_text,
        Text.from_markup("\n".join(info_lines))
    )
    
    return Panel(
        content_table,
        title=title,
        border_style="#6272a4", 
        padding=(1, 2)
    )

def render_gatia_response(engine: QueryEnginePort, result):
    sidebar_table = Table.grid(padding=(0, 0))
    sidebar_table.add_column(justify="center", width=14)
    
    for line in GATIA_CAT_LINES:
        sidebar_table.add_row(Text.from_markup(line))
    
    sidebar_table.add_row("") 
    
    this_cost = engine.get_current_cost(result.usage.input_tokens, result.usage.output_tokens)
    sidebar_table.add_row(Text.from_markup(f"[{YELLOW}]Custo[/{YELLOW}]"))
    sidebar_table.add_row(Text.from_markup(f"[{GREEN}]${this_cost:.6f}[/{GREEN}]"))
    
    sidebar_table.add_row("") 
    
    sidebar_table.add_row(Text.from_markup(f"[{CYAN}]Saldo[/{CYAN}]"))
    sidebar_table.add_row(Text.from_markup(f"[{PINK}]${engine.remaining_balance:.4f}[/{PINK}]"))

    main_table = Table.grid(padding=(0, 2))
    main_table.add_column() 
    main_table.add_column() 
    
    response_panel = Panel(
        Markdown(result.output),
        title=f"[{PINK}]GatIA[/{PINK}]",
        title_align="left",
        subtitle=f"[{COMMENT}]Tokens: {result.usage.input_tokens} in / {result.usage.output_tokens} out[/{COMMENT}]",
        subtitle_align="right",
        border_style="#bd93f9", 
        padding=(1, 2)
    )
    
    main_table.add_row(
        sidebar_table,
        response_panel
    )
    return main_table

def ask_for_tool_permission(tool_name: str, args: dict) -> bool:
    if tool_name == "FileEditTool":
        console.print("")
        permission_panel = Panel(
            Text.assemble(
                (" GatIA ", PINK), ("quer editar o arquivo: ", "bold white"), (f"{args.get('file_path')}\n\n", CYAN),
                ("--- Texto a remover ---\n", YELLOW), (f"{args.get('old_string')}\n\n", COMMENT),
                ("+++ Texto a adicionar +++\n", GREEN), (f"{args.get('new_string')}", "bold white")
            ),
            title="[bold yellow]⚠️ PEDIDO DE PERMISSÃO[/bold yellow]",
            border_style="yellow",
            padding=(1, 2)
        )
        console.print(permission_panel)
        return Confirm.ask(f"[bold white]Você permite que o [/bold white][{PINK}]GatIA[/{PINK}][bold white] faça essa alteração?[/bold white]")
    return True

def run_repl() -> int:
    engine = QueryEnginePort.from_workspace()
    engine.tool_permission_callback = ask_for_tool_permission
    
    console.print(build_repl_banner(engine))
    console.print("")

    while True:
        try:
            user_input = Prompt.ask(f"[{GREEN}]❯[/{GREEN}]")
            
            if user_input.lower() in ("/exit", "exit", "quit"):
                console.print(f"\n[{YELLOW}]O GatIA está indo tirar um cochilo! Até logo... 🐾[/{YELLOW}]\n")
                break
            
            if user_input.lower() == "/clear":
                engine = QueryEnginePort.from_workspace()
                console.clear()
                console.print(build_repl_banner(engine))
                continue

            if not user_input.strip():
                continue

            with Live(Spinner("dots8Bit", text=f"[{PURPLE}]GatIA está processando...[/{PURPLE}]", style=PINK), 
                     refresh_per_second=15, transient=True):
                result = engine.submit_message(user_input)

            console.print("")
            console.print(render_gatia_response(engine, result))
            console.print("") 

        except KeyboardInterrupt:
            console.print(f"\n[{YELLOW}]Interrupção detectada. O GatIA se assustou e fugiu![/{YELLOW}]")
            break
        except Exception as e:
            console.print(Panel(f"[bold red]ERRO NO SISTEMA:[/bold red]\n{str(e)}", border_style="red", title="Falha"))

    return 0
