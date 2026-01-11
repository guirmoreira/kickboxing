import cv2
import base64
from openai import OpenAI
import os
import json

# todo: 

# Configure sua chave de API
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def encode_image(image):
    _, buffer = cv2.imencode('.jpg', image)
    return base64.b64encode(buffer).decode('utf-8')

def analisar_luta_ia(frame_base64):
    """
    Envia um frame para a IA determinar se há luta e a modalidade.
    """
    prompt = """
    Analise esta imagem de um campeonato de kickboxing. Responda APENAS um JSON:
    {
      "luta_acontecendo": true/false, (se há dois lutadores ativos lutando, não intervalo)
      "modalidade": "string" (Ex: "Ringue K1", "Tatame Kick Light", ou "Desconhecido" se não estiver claro)
    }
    """
    
    response = client.chat.completions.create(
        model="gpt-4o-mini", # Modelo mais barato e rápido para visão
        messages=[
            {"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{frame_base64}"}}
            ]}
        ],
        max_tokens=50
    )
    
    try:
        content = response.choices[0].message.content.replace('```json', '').replace('```', '')
        return json.loads(content)
    except:
        return {"luta_acontecendo": False, "modalidade": "Desconhecido"}

def processar_video_com_ia(video_path, intervalo_segundos=10):
    """
    Analisa o vídeo pegando 1 frame a cada X segundos para achar timestamps.
    """
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_interval = int(fps * intervalo_segundos)
    
    lutas = []
    luta_atual = None
    modalidade_atual = "Desconhecida"
    
    count = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
            
        # Processa apenas a cada X segundos
        if count % frame_interval == 0:
            current_time = count / fps
            img_b64 = encode_image(frame)
            analise = analisar_luta_ia(img_b64)
            
            print(f"Tempo: {current_time:.1f}s | Luta: {analise['luta_acontecendo']}")

            if analise['luta_acontecendo']:
                if luta_atual is None:
                    # Inicio de nova luta
                    luta_atual = {"start": current_time, "modality": analise['modalidade']}
                    modalidade_atual = analise['modalidade']
                else:
                    # Atualiza modalidade se a anterior era desconhecida
                    if luta_atual['modality'] == "Desconhecido":
                        luta_atual['modality'] = analise['modalidade']
            else:
                if luta_atual is not None:
                    # Fim da luta detectado
                    luta_atual["end"] = current_time
                    # Só salva se a luta durou mais de 1 minuto (filtro de ruído)
                    if luta_atual["end"] - luta_atual["start"] > 60:
                        lutas.append(luta_atual)
                    luta_atual = None
        
        count += 1
        
    cap.release()
    return lutas