"""Corrige somente tres execucoes temporais do perfil FULL.

Uso: python experiments/scripts/corrigir_execucoes.py [--auditar]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

from comum import MOTOR, RAIZ, RESULTADOS, agora_iso, executar_motor, sha256_arquivo
from executar_experimentos import execucao_valida
import validacao_py

PASTA = RESULTADOS / 'full'
BRUTOS = PASTA / 'brutos'
ARQUIVO = BRUTOS / 'comparacao.jsonl'
ALVOS = {
    '6613091613e740d20d6f': ('SA_PURO', '198-c-c', 61322462, 9.9),
    'bdcdee0480a163932cef': ('SA_HIBRIDO', '53-r-e', 556793595, 2.65),
    '7bf913753778d7d8a2c4': ('SA_HIBRIDO_CALIBRADO', '198-c-c', 111472757, 9.9),
}


def registros(caminho):
    with caminho.open(encoding='utf-8') as f:
        for numero, linha in enumerate(f, 1):
            if linha.strip():
                try:
                    yield json.loads(linha)
                except json.JSONDecodeError as exc:
                    raise ValueError(f'{caminho}:{numero}: JSON invalido') from exc


def tempo(r):
    return (r.get('saida') or {}).get('tempo_total_s')


def resumo(r):
    return f"{tempo(r):.6f} s; makespan {(r.get('saida') or {}).get('melhor_makespan')}"


def auditar():
    """Inspeciona os brutos e as listas de tarefas esperadas, sem ler o consolidado."""
    problemas = []
    totais = Counter()
    for arquivo in sorted(BRUTOS.glob('*.jsonl')):
        categoria = arquivo.stem
        ativos = {}
        esperadas = PASTA / 'esperadas' / f'{categoria}.json'
        ids_esperados = set(json.loads(esperadas.read_text(encoding='utf-8'))['ids_unicos_esperados']) if esperadas.exists() else set()
        for r in registros(arquivo):
            ident = r.get('id')
            totais['registros'] += 1
            if ident in ativos:
                problemas.append((categoria, ident, 'ID duplicado no bruto'))
            ativos[ident] = r
        for ident, r in ativos.items():
            if r.get('status') != 'ok':
                problemas.append((categoria, ident, f"status {r.get('status')}"))
                continue
            s = r.get('saida') or {}
            if r.get('tipo') == 'motor' and s.get('solucao') is not None:
                val = s.get('validacao') or {}
                if not val.get('viavel'):
                    problemas.append((categoria, ident, 'solucao invalida no validador C'))
                else:
                    a = r['args']
                    instancia = a[a.index('--instancia') + 1]
                    tau = a[a.index('--tau') + 1]
                    py = validacao_py.validar(instancia, tau, s['solucao'])
                    if not py['viavel']:
                        problemas.append((categoria, ident, 'solucao invalida no validador Python'))
            orc = (s.get('orcamento') or {}).get('solicitado_s')
            dur = tempo(r)
            if orc and isinstance(dur, (int, float)) and math.isfinite(dur):
                # Excedentes pequenos podem decorrer de operacoes atomicas do motor.
                if dur > max(orc * 1.15, orc + 1.0):
                    problemas.append((categoria, ident, f'anomalia temporal: {dur:.3f}s / {orc:.3f}s'))
        for ident in sorted(ids_esperados - ativos.keys()):
            problemas.append((categoria, ident, 'tarefa esperada ausente'))
    print(f"Auditoria: {totais['registros']} registros ativos; {len(problemas)} apontamentos")
    for categoria, ident, motivo in problemas[:50]:
        print(f'  {categoria} {ident}: {motivo}')
    if len(problemas) > 50:
        print(f'  ... mais {len(problemas) - 50} apontamentos')
    return problemas


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--auditar', action='store_true', help='somente diagnostico; nao executa nem altera arquivos')
    args = ap.parse_args()
    if args.auditar:
        auditar()
        return 0

    manifesto = json.loads((PASTA / 'manifest.json').read_text(encoding='utf-8'))
    esperado = manifesto['assinatura']['sha256_motor']
    if not MOTOR.is_file() or sha256_arquivo(MOTOR) != esperado:
        raise RuntimeError('Binario ausente ou hash diferente do manifesto FULL; nenhuma execucao iniciada')

    encontrados = {}
    for r in registros(ARQUIVO):
        if r.get('id') in ALVOS:
            if r['id'] in encontrados:
                raise RuntimeError(f"ID alvo duplicado: {r['id']}")
            encontrados[r['id']] = r
    if set(encontrados) != set(ALVOS):
        raise RuntimeError(f'IDs ausentes: {sorted(set(ALVOS) - set(encontrados))}')
    for ident, (alg, inst, sem, orc) in ALVOS.items():
        r = encontrados[ident]
        m = r['meta']
        a = r['args']
        if (r['categoria'] != 'comparacao' or r['tipo'] != 'motor' or m['regime'] != 'tempo_igual'
                or (m['algoritmo'], m['instancia'], m['semente']) != (alg, inst, sem)
                or not math.isclose(float(m['orcamento_s']), orc)
                or a[a.index('--orcamento-segundos') + 1] != f'{orc:g}'
                or a[a.index('--semente') + 1] != str(sem)):
            raise RuntimeError(f'Metadados/argumentos divergentes para {ident}')

    if all(tempo(encontrados[i]) is not None and
           tempo(encontrados[i]) <= max(ALVOS[i][3] * 1.15, ALVOS[i][3] + 1.0)
           for i in ALVOS):
        print('As tres execucoes ja estao dentro do limite temporal de auditoria; nenhuma repeticao feita.')
        for ident in ALVOS:
            print(f'  {ident}: {resumo(encontrados[ident])}')
        auditar()
        return 0

    carimbo = datetime.now().strftime('%Y%m%dT%H%M%S')
    historico = PASTA / 'historico_correcoes' / carimbo
    historico.mkdir(parents=True, exist_ok=False)
    shutil.copy2(ARQUIVO, historico / ARQUIVO.name)
    print(f'Backup integral: {historico / ARQUIVO.name}')

    novos = {}
    for ident, antigo in encontrados.items():
        print(f"Reexecutando {ident} ({antigo['meta']['algoritmo']}, {antigo['meta']['instancia']})...", flush=True)
        # O timeout original deriva da mesma configuracao registrada no manifesto.
        cfg = manifesto['configuracao']['execucao']
        timeout = cfg['fator_timeout'] * (float(antigo['meta']['orcamento_s']) + 10) + cfg['margem_timeout_s']
        resultado = executar_motor(antigo['args'], timeout, cwd=RAIZ)
        novo = {k: antigo[k] for k in ('id', 'categoria', 'tipo', 'meta', 'args', 'versao_infra')}
        novo.update(concluido_em=agora_iso(), **resultado)
        (historico / f'{ident}.novo.json').write_text(json.dumps(novo, ensure_ascii=False, indent=1), encoding='utf-8')
        valido, motivo = execucao_valida(novo)
        if not valido or tempo(novo) is None:
            raise RuntimeError(f'{ident}: nova execucao rejeitada ({motivo}); brutos ativos intactos')
        novos[ident] = novo

    # Confere que o bruto nao mudou durante as execucoes antes de substituir.
    if sha256_arquivo(ARQUIVO) != sha256_arquivo(historico / ARQUIVO.name):
        raise RuntimeError('Bruto alterado simultaneamente; novas execucoes guardadas no historico')
    fd, temporario = tempfile.mkstemp(prefix='comparacao.', suffix='.jsonl.tmp', dir=BRUTOS)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as destino:
            for r in registros(ARQUIVO):
                destino.write(json.dumps(novos.get(r['id'], r), ensure_ascii=False, allow_nan=False) + '\n')
            destino.flush()
            os.fsync(destino.fileno())
        os.replace(temporario, ARQUIVO)
    finally:
        if os.path.exists(temporario):
            os.unlink(temporario)
    (historico / 'anteriores.jsonl').write_text(
        ''.join(json.dumps(encontrados[i], ensure_ascii=False) + '\n' for i in ALVOS), encoding='utf-8')
    print('Anterior -> posterior:')
    for ident in ALVOS:
        print(f'  {ident}: {resumo(encontrados[ident])} -> {resumo(novos[ident])}')
    auditar()
    print('Consolidado existente requer atualizacao: python experiments/scripts/executar_experimentos.py --profile full --consolidate-only')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
