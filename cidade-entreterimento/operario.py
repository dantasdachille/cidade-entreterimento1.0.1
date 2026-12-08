"""Executa tarefas da fila com o Antigravity CLI oficial."""
from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
CONFIG = ROOT / 'config.json'
QUEUE = ROOT / 'dados' / 'fila.json'
CATALOG = ROOT / 'funcionarios' / 'catalogo.json'

def load(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return default

def find_role(role_id):
    for role in load(CATALOG, []):
        if role.get('id') == role_id:
            return role
    raise ValueError(f'Funcionário não cadastrado: {role_id}')

def run_task(task):
    role = find_role(task['papel'])
    role_file = ROOT / 'funcionarios' / f"{role['id']}.md"
    role_prompt = role_file.read_text(encoding='utf-8') if role_file.exists() else role['nome']
    prompt = (f"Você é o funcionário {role['nome']} da Cidade Entretenimento.\n\n"
              f"INSTRUÇÕES DO PAPEL:\n{role_prompt}\n\nTAREFA:\n{task.get('tarefa', '')}\n\n"
              "Leia os arquivos da casa quando existirem. Não invente fontes. "
              "Finalize com === RELATORIO VILA === contendo status, resumo, arquivos, proximo, pergunta e === FIM ===.")
    settings = load(CONFIG, {})
    command = [settings.get('comando_operario', 'agy'), '-p', prompt, '--output-format', settings.get('formato_saida_operario', 'json')]
    try:
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, encoding='utf-8', errors='replace', timeout=task.get('timeout_segundos', 1800), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), check=False)
    except FileNotFoundError:
        return {'status': 'falhou', 'erro': 'Antigravity CLI (agy) não encontrado no PATH.'}
    except subprocess.TimeoutExpired:
        return {'status': 'falhou', 'erro': 'A tarefa excedeu o tempo limite.'}
    if result.returncode != 0:
        return {'status': 'falhou', 'erro': result.stderr.strip() or result.stdout.strip() or f'Código {result.returncode}'}
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {'status': 'feito', 'resposta': result.stdout.strip()}

def main():
    queue = load(QUEUE, [])
    if not queue:
        print('Fila vazia.')
        return 0
    print(json.dumps(run_task(queue[0]), ensure_ascii=False, indent=2))
    return 0

if __name__ == '__main__':
    sys.exit(main())
