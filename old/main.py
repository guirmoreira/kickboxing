from old.video_prep import baixar_video, dividir_grade_4x4
from old.ai_analyzer import processar_video_com_ia
from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip
import os

def main():
    URL = input("Insira a URL do YouTube: ")
    
    # 1. Baixar
    video_path, data_postagem = baixar_video(URL)
    
    # 2. Dividir Grade
    split_folder = "temp_splits"
    videos_separados = dividir_grade_4x4(video_path, split_folder)
    
    output_final = "lutas_extraidas"
    if not os.path.exists(output_final):
        os.makedirs(output_final)

    # 3. Processar cada quadrante
    for idx, video_file in enumerate(videos_separados):
        print(f"Processando vídeo {idx+1}/4: {video_file}")
        
        # IA identifica timestamps e modalidades
        # Intervalo de 5 segundos para precisão razoável vs custo
        lutas_detectadas = processar_video_com_ia(video_file, intervalo_segundos=10)
        
        # 4. Cortar e Salvar
        for i, luta in enumerate(lutas_detectadas):
            start = luta['start']
            end = luta['end']
            modalidade = luta['modality'].replace(" ", "_").replace("/", "-")
            
            nome_arquivo = f"{modalidade}_{data_postagem}_Luta{i+1}_Cam{idx+1}.mp4"
            caminho_final = os.path.join(output_final, nome_arquivo)
            
            print(f"Salvando: {nome_arquivo} ({start:.0f}s a {end:.0f}s)")
            
            # Adicionamos um buffer de 5s antes e depois
            ffmpeg_extract_subclip(video_file, max(0, start-5), end+5, targetname=caminho_final)

    # Limpeza (Opcional)
    # import shutil
    # shutil.rmtree(split_folder)

if __name__ == "__main__":
    main()