import os
import requests
import json

MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY")
MISTRAL_API_URL = "https://api.mistral.ai/v1/chat/completions"
MISTRAL_MODEL   = "mistral-small-latest"  


def generate_summary(merge_results: dict) -> str:

    text = json.dumps(merge_results, ensure_ascii=False, indent=2)

    prompt = f"""Ты аналитик открытых данных. Тебе предоставлены данные о человеке из публичных баз.

Данные:
{text}

Напиши краткую сводку на русском языке (3-5 предложений):
- Кто этот человек и чем известен
- Какие должности занимал или занимает
- Упомяни если есть в санкционных списках и в каких именно
- Если данных недостаточно — честно напиши об этом

Пиши нейтрально, только факты из предоставленных данных."""

    headers = {
        "Authorization": f"Bearer {MISTRAL_API_KEY}",
        "Content-Type":  "application/json",
    }

    payload = {
        "model":    MISTRAL_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 512,
    }

    try:
        response = requests.post(
            MISTRAL_API_URL,
            headers=headers,
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    except requests.exceptions.RequestException as e:
        print(f"Mistral API error: {e}")
        raise