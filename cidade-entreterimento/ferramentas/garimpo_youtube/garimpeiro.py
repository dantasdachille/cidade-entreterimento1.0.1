
import yt_dlp
import csv
import time

termos = [
    "faceless youtube channel",
    "bible stories",
    "sleep stories",
    "mystery documentary",
    "history documentary",
    "motivational stories",
    "relaxing music",
    "space documentary",
    "animated stories",
    "true scary stories"
]

resultados = []
ids = set()

opcoes = {
    "quiet": True,
    "no_warnings": True,
    "extract_flat": True,
    "skip_download": True,
    "ignoreerrors": True
}

with yt_dlp.YoutubeDL(opcoes) as ydl:

    for termo in termos:

        print("Pesquisando:", termo)

        try:
            busca = ydl.extract_info(
                f"ytsearch30:{termo}",
                download=False
            )

            if not busca:
                continue

            for video in busca.get("entries", []):

                if not video:
                    continue

                video_id = video.get("id")

                if not video_id or video_id in ids:
                    continue

                ids.add(video_id)

                resultados.append([
                    termo,
                    video_id,
                    video.get("title"),
                    video.get("channel"),
                    video.get("channel_id"),
                    video.get("upload_date"),
                    video.get("view_count"),
                    f"https://www.youtube.com/watch?v={video_id}"
                ])

            time.sleep(3)

        except Exception as erro:
            print("Erro:", erro)

with open(
    "garimpo_youtube.csv",
    "w",
    newline="",
    encoding="utf-8-sig"
) as arquivo:

    escritor = csv.writer(arquivo)

    escritor.writerow([
        "Nicho",
        "ID Video",
        "Titulo",
        "Canal",
        "ID Canal",
        "Data",
        "Visualizacoes",
        "Link"
    ])

    escritor.writerows(resultados)

print("\nGARIMPO CONCLUIDO!")
print("Total de videos:", len(resultados))
print("Arquivo: garimpo_youtube.csv")
