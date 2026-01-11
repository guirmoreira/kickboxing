import yt_dlp
import ffmpeg
import os
from loguru import logger

# todo: indentificar quando separar ou não os frames e as quantidades de câmeras
# todo: incluir barra de progresso com tqdm

def baixar_video(url, output_path="original.mp4"):
    logger.info(f"Baixando vídeo: {url}...")
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': output_path,
        'quiet': True
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        return output_path, info['upload_date']

def dividir_grade_4x4(input_video, output_folder):
    """
    Assume que o vídeo é uma grade 2x2. Divide em 4 quadrantes.
    """
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    # Obter resolução
    probe = ffmpeg.probe(input_video)
    video_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'video'), None)
    width = int(video_stream['width'])
    height = int(video_stream['height'])
    
    half_w = width // 2
    half_h = height // 2

    # Coordenadas (w, h, x, y)
    quadrantes = [
        (half_w, half_h, 0, 0, "cam1"),      # Top-Left
        (half_w, half_h, half_w, 0, "cam2"), # Top-Right
        (half_w, half_h, 0, half_h, "cam3"), # Bottom-Left
        (half_w, half_h, half_w, half_h, "cam4") # Bottom-Right
    ]

    output_files = []
    
    logger.info("Dividindo vídeo em 4 quadrantes (isso pode demorar)...")
    for w, h, x, y, suffix in quadrantes:
        out_name = os.path.join(output_folder, f"split_{suffix}.mp4")
        (
            ffmpeg
            .input(input_video)
            .filter('crop', w, h, x, y)
            .output(out_name, vcodec='libx264', preset='fast', crf=23, acodec='copy')
            .overwrite_output()
            .run(quiet=True)
        )
        output_files.append(out_name)
    
    # Remove o original para economizar espaço
    os.remove(input_video)
    return output_files


if __name__ == "__main__":
    url = input("Digite a URL do vídeo: ")
    video_path, upload_date = baixar_video(url)
    logger.info(f"Vídeo baixado com sucesso! Data de upload: {upload_date}")
    
    output_folder = "split_videos"
    split_videos = dividir_grade_4x4(video_path, output_folder)
    logger.info("Vídeos divididos salvos em:", output_folder)
    for vid in split_videos:
        logger.info(vid)