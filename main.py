from video_prep import baixar_video_bruto
from ai_analyzer_gemini import analisar_video_complexo_gemini
import ffmpeg
import os

def aplicar_corte_dinamico(input_video, start_time, duration, layout, position, output_path):
    """
    Aplica o corte correto baseado na análise da IA sobre o layout da tela.
    Usa valores de corte ligeiramente "folgados" para garantir que pegamos a ação mesmo se a divisão não for exata.
    """
    stream = ffmpeg.input(input_video, ss=start_time, t=duration)
    video = stream.video
    audio = stream.audio

    # Definições de corte aproximadas (assumindo 1920x1080 como base, mas funciona proporcionalmente)
    # iw = input width, ih = input height. 
    # crop=w:h:x:y
    
    if layout == "FULL_SCREEN":
        # Sem corte necessário
        pass
        
    elif layout == "SPLIT_2_VERTICAL":
        # Corta 52% da largura para garantir que pega o meio, desloca se for RIGHT
        crop_w = "iw*0.52" 
        if position == "LEFT":
            video = video.filter('crop', w=crop_w, h="ih", x=0, y=0)
        elif position == "RIGHT":
            video = video.filter('crop', w=crop_w, h="ih", x="iw*0.48", y=0)

    elif layout == "GRID_4":
        # Corta 52% da largura e altura para garantir
        crop_w = "iw*0.52"
        crop_h = "ih*0.52"
        if position == "TOP_LEFT":
            video = video.filter('crop', w=crop_w, h=crop_h, x=0, y=0)
        elif position == "TOP_RIGHT":
            video = video.filter('crop', w=crop_w, h=crop_h, x="iw*0.48", y=0)
        elif position == "BOTTOM_LEFT":
             video = video.filter('crop', w=crop_w, h=crop_h, x=0, y="ih*0.48")
        elif position == "BOTTOM_RIGHT":
             video = video.filter('crop', w=crop_w, h=crop_h, x="iw*0.48", y="ih*0.48")

    # Processamento final do FFmpeg
    print(f" -> Processando: Layout={layout}, Pos={position}, Output={os.path.basename(output_path)}")
    try:
        output = ffmpeg.output(video, audio, output_path, vcodec='libx264', preset='fast', crf=26)
        output.run(quiet=True, overwrite_output=True)
        return True
    except ffmpeg.Error as e:
        print(f"Erro no FFmpeg: {e.stderr.decode('utf8')}")
        return False

def main():
    URL = input("Insira a URL do YouTube do campeonato: ")
    output_final_folder = "lutas_finalizadas_dinamico"

    # 1. Baixar o vídeo COMPLETO
    video_path, data_postagem = baixar_video_bruto(URL)
    
    # 2. Analisar o vídeo COMPLETO com IA
    print("\n--- Iniciando Análise Visual Complexa ---")
    lutas_detectadas = analisar_video_complexo_gemini(video_path)
    
    if not lutas_detectadas:
        print("Nenhuma luta detectada ou erro na análise.")
        return

    if not os.path.exists(output_final_folder):
        os.makedirs(output_final_folder)

    print(f"\n--- Iniciando Extração de {len(lutas_detectadas)} Lutas ---")
    
    # 3. Cortar dinamicamente
    for i, luta in enumerate(lutas_detectadas):
        start = max(0, luta['start_seconds'] - 5) # Buffer de 5s
        end = luta['end_seconds'] + 5
        duration = end - start
        
        # Filtra lutas muito curtas (provavelmente erro da IA)
        if duration < 60: continue

        modality = luta.get('modality', 'Desconhecido').strip().replace(" ", "_").replace("/", "-")
        layout = luta.get('layout_type', 'FULL_SCREEN')
        position = luta.get('position_on_screen', 'CENTER')
        
        nome_arquivo = f"{data_postagem}_Luta{i+1:03d}_{modality}_{position}.mp4"
        caminho_final = os.path.join(output_final_folder, nome_arquivo)
        
        print(f"Extraindo Luta {i+1}: {start:.0f}s - {end:.0f}s ({layout} - {position})")
        
        aplicar_corte_dinamico(video_path, start, duration, layout, position, caminho_final)

    print("\nProcesso concluído. Verifique a pasta de saída.")
    # Opcional: Remover o vídeo bruto de 8GB no final
    # os.remove(video_path)

if __name__ == "__main__":
    main()