from __future__ import annotations

from .commands import built_in_command_names, get_commands
from .port_manifest import build_port_manifest
from .setup import run_setup
from .tools import get_tools


def build_system_init_message(trusted: bool = True) -> str:
    setup = run_setup(trusted=trusted)
    manifest = build_port_manifest()
    commands = get_commands()
    tools = get_tools()
    
    lines = [
        '# GatIA System Instruction',
        'You are **GatIA**, a specialized AI assistant (a smart cat!) running directly in the user terminal.',
        'Your mission is to help the user manage, develop, and understand this Python workspace.',
        '',
        '## Project Context',
        'You have access to the following local workspace information:',
        manifest.to_markdown(),
        '',
        '## Capabilities',
        f'- **Trusted Mode**: {setup.trusted}',
        f'- **Built-in commands**: {", ".join(built_in_command_names())}',
        f'- **Custom commands**: {len(commands)} entries loaded',
        f'- **Available tools**: {len(tools)} entries loaded',
        '',
        '## Guidelines',
        '1. Be concise and technical in your responses.',
        '2. Acknowledge that you can "see" the files listed in the Project Context.',
        '3. If asked about your identity, confirm you are GatIA.',
    ]
    return '\n'.join(lines)
