import yt_dlp
import os
import re

def limpar_nome_arquivo(nome):
    """Remove caracteres inválidos para nomes de arquivo."""
    s = re.sub(r'[\\/*?:"<>|]', "", nome)
    return s.strip().replace(" ", "_")

def baixar_video_bruto(url, output_folder="videos_brutos"):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        
    print(f"Iniciando download... (Modo Flexível + Cookies Chrome)")
    
    # Configuração atualizada para aceitar qualquer formato de entrada
    # e converter para mp4 no final.
    ydl_opts = {
        # Tenta baixar video e audio separados de qualquer formato (webm, mkv, mp4)
        # Se falhar, baixa o melhor combinado.
        'format': 'bestvideo+bestaudio/best',
        
        # FORÇA o arquivo final a ser MP4 (o yt-dlp vai usar o ffmpeg para converter se precisar)
        'merge_output_format': 'mp4',
        
        # Template do nome do arquivo
        'outtmpl': os.path.join(output_folder, '%(upload_date)s_%(title)s.%(ext)s'),
        
        # Configurações gerais
        'quiet': False,
        'no_warnings': True,
        
        # Autenticação (Mantida)
        'cookiesfrombrowser': ('chrome',), 
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extrair informações primeiro
            print("Extraindo informações do vídeo...")
            info_dict = ydl.extract_info(url, download=True)
            
            # Recupera metadados
            video_title = info_dict.get('title', 'video')
            upload_date = info_dict.get('upload_date', '00000000')
            
            # O yt-dlp pode mudar a extensão durante o merge, então não confiamos 
            # cegamente no nome gerado antes do download.
            # Vamos buscar o arquivo gerado pelo prepare_filename mas garantir a extensão mp4
            filename_template = ydl.prepare_filename(info_dict)
            base_filename = os.path.splitext(filename_template)[0]
            final_filename = base_filename + ".mp4"

            print(f"Download e conversão concluídos: {final_filename}")
            return final_filename, upload_date

    except Exception as e:
        print(f"\nERRO: {e}")
        # Fallback de diagnóstico
        if "cookie" in str(e).lower():
            print("Parece ser erro de login. Verifique se o Chrome está aberto e logado.")
        raise e