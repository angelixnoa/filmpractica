import os
import random

import requests
import streamlit as st
from dotenv import load_dotenv

# Local: read .env. Streamlit Cloud: read App Settings -> Secrets.
load_dotenv()

API_URL = "https://api.themoviedb.org/3/discover/movie"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"

MOODS = {
    "😂 Хочу посмеяться": "35",
    "😱 Хочу страшное": "27|53",
    "❤️ Хочу романтику": "10749",
    "🚀 Хочу приключения": "12|28",
    "🤯 Хочу подумать": "18|9648|878",
    "😌 Что-нибудь лёгкое": "35|10751|16",
    "🕵️ Хочу загадку": "9648|80|53",
}


def get_token():
    """Read the TMDB Read Access Token from .env or Streamlit Cloud Secrets."""
    token = os.getenv("TMDB_TOKEN")

    if not token:
        try:
            token = st.secrets.get("TMDB_TOKEN")
        except Exception:
            token = None

    if isinstance(token, str):
        token = token.strip().strip('"').strip("'")

    return token or None


def get_movies(mood, company, min_rating, year_from, count):
    token = get_token()
    if not token:
        raise ValueError(
            "Не найден TMDB_TOKEN. Локально добавь его в .env, "
            "а на Streamlit Cloud — в Settings → Secrets."
        )

    genres = MOODS[mood]
    if company == "👨‍👩‍👧 С семьёй":
        genres = "10751|16"

    headers = {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }
    params = {
        "language": "ru-RU",
        "sort_by": "popularity.desc",
        "include_adult": "false",
        "with_genres": genres,
        "vote_average.gte": float(min_rating),
        "vote_count.gte": 200,
        "primary_release_date.gte": f"{int(year_from)}-01-01",
    }

    response = requests.get(API_URL, headers=headers, params=params, timeout=20)

    if response.status_code == 401:
        raise PermissionError(
            "TMDB вернул 401 Unauthorized. Проверь, что в Secrets указан "
            "именно API Read Access Token, а имя секрета точно TMDB_TOKEN. "
            "Не используй вместо него API Key (v3 auth)."
        )
    if response.status_code == 429:
        raise RuntimeError(
            "TMDB временно ограничил количество запросов (429). "
            "Подожди немного и попробуй снова."
        )

    response.raise_for_status()
    data = response.json()
    movies = data.get("results", [])
    random.shuffle(movies)
    return movies[:int(count)], data


st.set_page_config(page_title="MovieMatch", page_icon="🎬", layout="wide")
st.title("🎬 MovieMatch")
st.write("Выбери настроение — получи фильмы из реального API TMDB.")

with st.sidebar:
    st.header("О MovieMatch")
    st.write(
        "Приложение получает реальные данные о фильмах через TMDB API "
        "и подбирает варианты по выбранным фильтрам."
    )

mood = st.selectbox("Какое настроение?", list(MOODS.keys()))
company = st.radio(
    "С кем смотрим?",
    ["👤 Один / одна", "❤️ Вдвоём", "👨‍👩‍👧 С семьёй", "🎉 С друзьями"],
    horizontal=True,
)
min_rating = st.slider(
    "Минимальный рейтинг", min_value=5.0, max_value=9.0,
    value=6.5, step=0.1,
)
year_from = st.number_input(
    "Фильмы не старше года", min_value=1980, max_value=2026,
    value=2010, step=1,
)
count = st.slider("Сколько фильмов показать?", min_value=3, max_value=9, value=4)

if st.button("🎬 Подобрать фильмы", type="primary"):
    try:
        with st.spinner("Ищем фильмы в TMDB..."):
            movies, raw_data = get_movies(
                mood, company, min_rating, int(year_from), count
            )

        if not movies:
            st.warning(
                "Ничего не найдено. Попробуй снизить рейтинг "
                "или выбрать другой год/настроение."
            )
        else:
            st.success(f"Нашли фильмов: {len(movies)}")
            columns = st.columns(min(3, len(movies)))

            for index, movie in enumerate(movies):
                with columns[index % len(columns)]:
                    poster_path = movie.get("poster_path")
                    if poster_path:
                        st.image(
                            POSTER_BASE + poster_path,
                            use_container_width=True,
                        )
                    else:
                        st.caption("Постер отсутствует")

                    st.subheader(movie.get("title") or "Без названия")
                    release_date = movie.get("release_date") or "дата неизвестна"
                    year = (
                        release_date[:4]
                        if release_date != "дата неизвестна"
                        else release_date
                    )
                    rating = movie.get("vote_average") or 0
                    popularity = movie.get("popularity") or 0
                    st.write(f"⭐ Рейтинг: {rating:.1f} · {year}")
                    st.caption(f"Популярность TMDB: {popularity:.1f}")
                    st.write(movie.get("overview") or "Описание отсутствует.")

            with st.expander("🔍 Посмотреть сырой ответ API (JSON)"):
                st.json(raw_data.get("results", [])[:3])

    except PermissionError as error:
        st.error(str(error))
    except ValueError as error:
        st.error(str(error))
    except requests.exceptions.Timeout:
        st.error("TMDB не ответил вовремя. Попробуй ещё раз чуть позже.")
    except requests.exceptions.ConnectionError:
        st.error(
            "Не удалось подключиться к TMDB. Проверь интернет, "
            "доступность api.themoviedb.org и попробуй ещё раз."
        )
    except requests.exceptions.HTTPError as error:
        status = error.response.status_code if error.response is not None else "неизвестен"
        st.error(f"TMDB вернул HTTP-ошибку: {status}")
    except requests.exceptions.RequestException as error:
        st.error(f"Ошибка сетевого запроса: {error}")
    except Exception as error:
        st.error(f"Непредвиденная ошибка: {error}")

st.divider()
st.caption(
    "This product uses the TMDB API but is not endorsed or certified by TMDB."
)
