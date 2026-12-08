import calendar
import csv
import getpass
import json
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

# Altere os termos e os critérios conforme o seu objetivo.
TERMOS = [
    'bible stories', 'sleep stories', 'mystery documentary',
    'history documentary', 'motivational stories', 'relaxing music',
    'space documentary', 'animated stories', 'true scary stories',
]
MESES = 4  # canais criados nos últimos quatro meses
RESULTADOS_POR_TERMO = 30
VIDEOS_POR_CANAL = 50  # amostra dos envios mais recentes
VIEWS_BOM = 1000  # critério inicial ajustável, não é garantia de sucesso
MIN_VIDEOS_BONS = 3
MAX_INSCRITOS = 10000
MIN_SEGUNDOS = 240


def duracao_segundos(valor):
    achou = re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?', valor or '')
    if not achou or not any(achou.groups()):
        return None
    dias, horas, minutos, segundos = (int(x or 0) for x in achou.groups())
    return dias * 86400 + horas * 3600 + minutos * 60 + segundos


def meses_atras(data, meses):
    mes_zero = data.year * 12 + data.month - 1 - meses
    ano, mes = divmod(mes_zero, 12)
    mes += 1
    return data.replace(year=ano, month=mes,
                        day=min(data.day, calendar.monthrange(ano, mes)[1]))


def api(recurso, chave, **parametros):
    parametros['key'] = chave
    url = 'https://www.googleapis.com/youtube/v3/' + recurso + '?' + urlencode(parametros)
    try:
        with urlopen(url, timeout=30) as resposta:
            return json.load(resposta)
    except HTTPError as erro:
        try:
            dados = json.loads(erro.read().decode('utf-8'))
            mensagem = dados.get('error', {}).get('message', 'Erro na API')
        except Exception:
            mensagem = 'Erro na API'
        raise RuntimeError(f'YouTube recusou a consulta (HTTP {erro.code}): {mensagem}') from None
    except URLError as erro:
        raise RuntimeError(f'Falha de conexão: {erro.reason}') from None


def blocos(lista, tamanho=50):
    for inicio in range(0, len(lista), tamanho):
        yield lista[inicio:inicio + tamanho]


def salvar(caminho, colunas, linhas):
    with caminho.open('w', encoding='utf-8-sig', newline='') as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas, delimiter=';')
        escritor.writeheader()
        escritor.writerows(linhas)


def executar():
    print('\nGARIMPEIRO DE CANAIS RECENTES\n')
    print('Cole sua chave da API do YouTube. Ela não aparecerá na tela nem será salva.')
    chave = getpass.getpass('Chave: ').strip()
    if not chave:
        raise RuntimeError('Nenhuma chave foi informada.')
    agora = datetime.now(timezone.utc)
    limite = meses_atras(agora, MESES)
    canais_encontrados = {}
    for termo in TERMOS:
        print(f'Pesquisando: {termo}', flush=True)
        dados = api('search', chave, part='snippet', type='video', q=termo,
                    maxResults=RESULTADOS_POR_TERMO, order='date',
                    publishedAfter=limite.strftime('%Y-%m-%dT%H:%M:%SZ'))
        for item in dados.get('items', []):
            canal_id = item.get('snippet', {}).get('channelId')
            if canal_id:
                canais_encontrados.setdefault(canal_id, set()).add(termo)
    print(f'Canais encontrados: {len(canais_encontrados)}. Verificando datas...', flush=True)
    recentes = []
    for grupo in blocos(list(canais_encontrados)):
        dados = api('channels', chave, part='snippet,contentDetails,statistics', id=','.join(grupo), maxResults=50)
        for canal in dados.get('items', []):
            data = canal.get('snippet', {}).get('publishedAt')
            if not data:
                continue
            criado = datetime.fromisoformat(data.replace('Z', '+00:00'))
            stats = canal.get('statistics', {})
            inscritos = stats.get('subscriberCount')
            if (limite <= criado <= agora and not stats.get('hiddenSubscriberCount')
                    and inscritos is not None and int(inscritos) <= MAX_INSCRITOS):
                recentes.append(canal)
    print(f'Canais recentes com até {MAX_INSCRITOS} inscritos visíveis: {len(recentes)}.', flush=True)
    canais_saida, videos_saida = [], []
    for indice, canal in enumerate(recentes, 1):
        cid = canal['id']
        nome = canal['snippet'].get('title', '')
        print(f'Analisando canal {indice}/{len(recentes)}: {nome}', flush=True)
        uploads = canal.get('contentDetails', {}).get('relatedPlaylists', {}).get('uploads')
        if not uploads:
            print('  Lista de vídeos indisponível; canal ignorado.')
            continue
        lista = api('playlistItems', chave, part='contentDetails', playlistId=uploads,
                    maxResults=VIDEOS_POR_CANAL)
        ids = [x.get('contentDetails', {}).get('videoId') for x in lista.get('items', [])]
        ids = [x for x in ids if x]
        videos = []
        for grupo in blocos(ids):
            resultado = api('videos', chave, part='snippet,statistics,contentDetails', id=','.join(grupo), maxResults=50)
            videos.extend(resultado.get('items', []))
        videos = [v for v in videos if (duracao_segundos(v.get('contentDetails', {}).get('duration')) or 0) >= MIN_SEGUNDOS]
        contagens = [int(v['statistics']['viewCount']) for v in videos
                     if v.get('statistics', {}).get('viewCount') is not None]
        bons = sum(v >= VIEWS_BOM for v in contagens)
        mediana = int(statistics.median(contagens)) if contagens else ''
        stats = canal.get('statistics', {})
        inscritos = '' if stats.get('hiddenSubscriberCount') else stats.get('subscriberCount', '')
        proporcao = round(mediana / int(inscritos), 2) if mediana != '' and inscritos and int(inscritos) else ''
        status = 'DESTAQUE' if bons >= MIN_VIDEOS_BONS and proporcao != '' and proporcao > 1 else 'Analisar'
        bio = canal.get('snippet', {}).get('description', '').casefold()
        sinais = [s for s in ('instagram', 'instagr.am', 'assessoria', 'management', 'manager', 'agencia', 'agência') if s in bio]
        canais_saida.append({
            'Classificacao': status, 'Canal': nome, 'Nichos pesquisados': ' | '.join(sorted(canais_encontrados[cid])),
            'Criado em (UTC)': canal['snippet']['publishedAt'][:10], 'Inscritos (aprox.)': inscritos,
            'Total de videos publicos': stats.get('videoCount', ''), 'Videos analisados': len(contagens),
            f'Videos com {VIEWS_BOM} ou mais views': bons, 'Mediana de views': mediana,
            'Mediana dividida por inscritos': proporcao, 'Link do canal': f'https://www.youtube.com/channel/{cid}',
            'Sinais na descricao (revisar)': ', '.join(sinais),
        })
        for video in videos:
            snippet, estat = video.get('snippet', {}), video.get('statistics', {})
            videos_saida.append({
                'Canal': nome, 'Titulo': snippet.get('title', ''),
                'Publicado em (UTC)': snippet.get('publishedAt', '')[:10],
                'Visualizacoes': estat.get('viewCount', ''),
                'Duracao (ISO 8601)': video.get('contentDetails', {}).get('duration', ''),
                'Link': 'https://www.youtube.com/watch?v=' + video['id'],
                'ID do canal': cid,
            })
    chave = None
    campo_bons = f'Videos com {VIEWS_BOM} ou mais views'
    canais_saida.sort(key=lambda x: (x['Classificacao'] == 'DESTAQUE', x[campo_bons], x['Mediana de views'] if x['Mediana de views'] != '' else -1), reverse=True)
    destino = Path(__file__).resolve().parent
    marca = datetime.now().strftime('%Y%m%d_%H%M%S')
    arquivo_canais = destino / f'canais_garimpados_{marca}.csv'
    arquivo_videos = destino / f'videos_garimpados_{marca}.csv'
    salvar(arquivo_canais, ['Classificacao', 'Canal', 'Nichos pesquisados', 'Criado em (UTC)', 'Inscritos (aprox.)',
          'Total de videos publicos', 'Videos analisados', campo_bons, 'Mediana de views',
          'Mediana dividida por inscritos', 'Link do canal', 'Sinais na descricao (revisar)'], canais_saida)
    salvar(arquivo_videos, ['Canal', 'Titulo', 'Publicado em (UTC)', 'Visualizacoes', 'Duracao (ISO 8601)', 'Link', 'ID do canal'], videos_saida)
    print(f'\nConcluído! {len(canais_saida)} canais e {len(videos_saida)} vídeos analisados.')
    print('Arquivos:', arquivo_canais.name, 'e', arquivo_videos.name, sep='\n')
    print('Destaque: ao menos 3 vídeos com 1.000 views e mediana maior que inscritos, entre vídeos de 4 minutos ou mais.')
    print('Canais com inscritos ocultos e vídeos curtos não entram no cálculo; confira os sinais na descrição manualmente.')


if __name__ == '__main__':
    try:
        executar()
    except (RuntimeError, OSError, ValueError) as erro:
        print(f'\nNão foi possível concluir: {erro}', file=sys.stderr)
        sys.exit(1)
