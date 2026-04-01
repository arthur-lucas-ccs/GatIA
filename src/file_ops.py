from __future__ import annotations

import os
from pathlib import Path

def read_local_file(file_path: str) -> str:
    """Lê o conteúdo de um arquivo no workspace de forma segura."""
    # Garante que estamos lendo apenas arquivos dentro do diretório do projeto
    base_path = Path(__file__).resolve().parent.parent
    full_path = (base_path / file_path).resolve()
    
    if not full_path.is_relative_to(base_path):
        return f"Erro: Acesso negado. O caminho {file_path} está fora do workspace."
    
    if not full_path.exists():
        return f"Erro: O arquivo {file_path} não foi encontrado."
    
    if full_path.is_dir():
        return f"Erro: {file_path} é um diretório, não um arquivo."
        
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # Limita o tamanho da leitura para não estourar o contexto da IA
            if len(content) > 10000:
                return content[:10000] + "\n\n... (conteúdo truncado por ser muito longo) ..."
            return content
    except Exception as e:
        return f"Erro ao ler o arquivo: {str(e)}"

def edit_local_file(file_path: str, old_string: str, new_string: str) -> str:
    """Edita um arquivo substituindo uma string antiga por uma nova."""
    base_path = Path(__file__).resolve().parent.parent
    full_path = (base_path / file_path).resolve()
    
    if not full_path.is_relative_to(base_path):
        return f"Erro: Acesso negado. O caminho {file_path} está fora do workspace."
    
    if not full_path.exists():
        return f"Erro: O arquivo {file_path} não foi encontrado."
        
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if old_string not in content:
            return f"Erro: O texto original não foi encontrado no arquivo {file_path}. Verifique se o texto é exatamente igual (espaços, quebras de linha, etc)."
        
        # Verifica se o texto ocorre mais de uma vez para evitar edições ambíguas
        if content.count(old_string) > 1:
            return f"Erro: O texto original ocorre múltiplas vezes no arquivo {file_path}. Forneça um contexto mais específico para a substituição ser única."
            
        new_content = content.replace(old_string, new_string)
        
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
            
        return f"Sucesso! O arquivo {file_path} foi editado corretamente."
    except Exception as e:
        return f"Erro ao editar o arquivo: {str(e)}"
