import os
import requests
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("TMDB_TOKEN")

if not token:
    print("ОШИБКА: токен не найден!")
else:
    print("Токен найден. Проверяем TMDB...")

    try:
        response = requests.get(
            "https://api.themoviedb.org/3/discover/movie",
            headers={
                "Authorization": f"Bearer {token}",
                "accept": "application/json"
            },
            params={
                "language": "ru-RU",
                "sort_by": "popularity.desc"
            },
            timeout=20
        )

        print("Код ответа:", response.status_code)

        if response.status_code == 200:
            print("УРА! API РАБОТАЕТ!")
            data = response.json()
            print("Первый фильм:", data["results"][0]["title"])
        else:
            print("Ошибка API:", response.text[:500])

    except requests.exceptions.RequestException as error:
        print("Ошибка соединения:", error)