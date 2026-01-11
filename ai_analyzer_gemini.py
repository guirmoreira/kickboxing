import google.generativeai as genai
import os
import time
import json
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

def upload_to_gemini(path, mime_type="video/mp4"):
    # (Mesma função do exemplo anterior - omitida para economizar espaço, mas necessária)
    file_size = os.path.getsize(path)
    print(f"Iniciando upload de {path} ({file_size / (1024*1024*1024):.2f} GB)...")
    file_ref = genai.upload_file(path, mime_type=mime_type)
    print(f"Upload ID: {file_ref.name}. Aguardando processamento (isso pode levar vários minutos para vídeos longos)...")
    while file_ref.state.name == "PROCESSING":
        print('.', end='', flush=True)
        time.sleep(30) # Verificar a cada 30s para vídeos grandes
        file_ref = genai.get_file(file_ref.name)
    if file_ref.state.name == "FAILED":
        raise ValueError(f"Processamento falhou: {file_ref.state.name}")
    print("\nVídeo pronto.")
    return file_ref

def analisar_video_complexo_gemini(video_path):
    video_file_ref = None
    try:
        video_file_ref = upload_to_gemini(video_path)
        
        # Usando o modelo Pro para melhor raciocínio visual em layouts complexos, 
        # ou Flash se o custo for a prioridade máxima. O Flash é capaz, mas o Pro é mais preciso.
        # Vamos tentar com o Flash primeiro pelo custo. Se falhar, mude para "gemini-1.5-pro".
        model = genai.GenerativeModel(
            model_name="gemini-1.5-flash", 
            generation_config={"response_mime_type": "application/json", "temperature": 0.2}
        )

        # --- O NOVO PROMPT INTELIGENTE ---
        prompt = """
        Analise este vídeo longo de um campeonato de kickboxing.
        O layout visual da tela muda dinamicamente. Às vezes é uma luta em tela cheia, às vezes a tela é dividida em 2 lutas, às vezes é uma grade de 4 lutas, e às vezes são comerciais ou intervalos (que devem ser ignorados).

        Sua tarefa é identificar cada luta individual que ocorre. Como o layout muda, você deve especificar ONDE na tela a luta estava.

        Para cada luta identificada, retorne um objeto JSON com:
        1. "start_seconds": (float) Tempo de início.
        2. "end_seconds": (float) Tempo de término.
        3. "modality": (string) Ex: "Ringue K1", "Tatame Light".
        4. "layout_type": (string) O layout geral da tela naquele momento. Opções: ["FULL_SCREEN", "SPLIT_2_VERTICAL", "GRID_4"].
        5. "position_on_screen": (string) Onde essa luta específica estava.
           - Se layout_type for "FULL_SCREEN", use "CENTER".
           - Se layout_type for "SPLIT_2_VERTICAL", use "LEFT" ou "RIGHT".
           - Se layout_type for "GRID_4", use "TOP_LEFT", "TOP_RIGHT", "BOTTOM_LEFT", ou "BOTTOM_RIGHT".

        Retorne APENAS uma lista JSON. Exemplo:
        [
            {"start_seconds": 100, "end_seconds": 300, "modality": "K1", "layout_type": "FULL_SCREEN", "position_on_screen": "CENTER"},
            {"start_seconds": 400, "end_seconds": 650, "modality": "Tatame Light", "layout_type": "GRID_4", "position_on_screen": "TOP_RIGHT"},
             {"start_seconds": 400, "end_seconds": 620, "modality": "Point Fighting", "layout_type": "GRID_4", "position_on_screen": "BOTTOM_LEFT"}
        ]
        """

        print("Enviando prompt complexo para o Gemini (pode demorar)...")
        # Timeout aumentado para 20 minutos para vídeos de 8h
        response = model.generate_content([video_file_ref, prompt], request_options={"timeout": 1200})
        print("Resposta recebida.")
        
        return json.loads(response.text)

    except Exception as e:
        print(f"Erro na análise IA: {e}")
        if 'response' in locals() and hasattr(response, 'text'):
             print(f"Resposta bruta da IA (se houver): {response.text}")
        return []
    finally:
        if video_file_ref:
            print(f"Limpando arquivo na nuvem...")
            genai.delete_file(video_file_ref.name)