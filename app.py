import os
import random
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TMDB_TOKEN")

API_URL = "https://api.themoviedb.org/3/discover/movie"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"

MOODS = {
    "😂 Хочу посмеяться": "35",
    "😱 Хочу страшное": "27|53",
    "❤️ Хочу романтику": "10749",
    "🚀 Хочу приключения": "12|28",
    "🤯 Хочу подумать": "18|9648|878",
    "😌 Что-нибудь лёгкое": "35|10751|16",
    # МОЁ ИЗМЕНЕНИЕ №1: новое настроение (драма + история + музыка)
    "🎭 Хочу сильную историю": "18|36|10402",
}

# PRO №1: список жанров TMDB (название -> id)
GENRES = {
    "Боевик": 28,
    "Приключения": 12,
    "Мультфильм": 16,
    "Комедия": 35,
    "Криминал": 80,
    "Документальный": 99,
    "Драма": 18,
    "Семейный": 10751,
    "Фэнтези": 14,
    "История": 36,
    "Ужасы": 27,
    "Музыка": 10402,
    "Детектив": 9648,
    "Мелодрама": 10749,
    "Фантастика": 878,
    "Триллер": 53,
    "Военный": 10752,
    "Вестерн": 37,
}


def get_movies(mood, company, min_rating, year_from, count,
               chosen_genres, genre_mode):
    if not TOKEN:
        raise ValueError("Не найден TMDB_TOKEN в файле .env")

    if chosen_genres:
        # PRO №1: жанры, выбранные вручную, главнее настроения.
        # "|" значит "любой из жанров", "," значит "все жанры сразу".
        separator = "|" if genre_mode == "Любой из выбранных" else ","
        genres = separator.join(str(GENRES[name]) for name in chosen_genres)
    else:
        genres = MOODS[mood]

        # Для семейного просмотра делаем отдельное безопасное правило.
        if company == "👨‍👩‍👧 С семьёй":
            genres = "10751|16"

    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "accept": "application/json",
    }

    params = {
        "language": "ru-RU",
        "sort_by": "popularity.desc",
        "include_adult": "false",
        "with_genres": genres,
        "vote_average.gte": min_rating,
        "vote_count.gte": 200,
        "primary_release_date.gte": f"{year_from}-01-01",
    }

    response = requests.get(
        API_URL,
        headers=headers,
        params=params,
        timeout=10,
    )

    response.raise_for_status()

    data = response.json()

    movies = data.get("results", [])
    random.shuffle(movies)

    return movies[:count], data


# ---------- ИЗБРАННОЕ (PRO №2) ----------
# st.session_state — память страницы: данные не пропадают,
# пока ты не закроешь вкладку или не обновишь страницу.

if "favorites" not in st.session_state:
    st.session_state.favorites = {}   # id фильма -> данные фильма

if "movies" not in st.session_state:
    st.session_state.movies = []

if "raw_data" not in st.session_state:
    st.session_state.raw_data = None


def add_favorite(movie):
    st.session_state.favorites[movie["id"]] = movie


def remove_favorite(movie_id):
    st.session_state.favorites.pop(movie_id, None)


def show_card(movie):
    poster_path = movie.get("poster_path")

    if poster_path:
        st.image(POSTER_BASE + poster_path, width=250)

    st.subheader(movie.get("title", "Без названия"))

    release_date = movie.get("release_date") or "дата неизвестна"

    st.write(
        f"⭐ {movie.get('vote_average', 0):.1f} "
        f"· {release_date[:4]}"
    )

    # МОЁ ИЗМЕНЕНИЕ №3: показываем ещё одно поле из JSON
    st.caption(f"👥 Голосов: {movie.get('vote_count', 0)}")

    overview = movie.get("overview")
    st.write(overview if overview else "Описание отсутствует.")

    if movie["id"] in st.session_state.favorites:
        st.button(
            "✅ В избранном",
            key=f"fav_{movie['id']}",
            disabled=True,
        )
    else:
        st.button(
            "⭐ В избранное",
            key=f"fav_{movie['id']}",
            on_click=add_favorite,
            args=(movie,),
        )


# ---------- ИНТЕРФЕЙС ----------

st.set_page_config(
    page_title="MovieMatch",
    page_icon="🎬",
    layout="wide",
)

# Боковая панель с избранным
with st.sidebar:
    st.header("⭐ Избранное")

    if not st.session_state.favorites:
        st.write("Пока пусто. Нажми «⭐ В избранное» под фильмом.")
    else:
        for fav_id, fav in list(st.session_state.favorites.items()):
            year = (fav.get("release_date") or "")[:4]
            st.write(f"**{fav.get('title', 'Без названия')}** ({year})")
            st.caption(f"⭐ {fav.get('vote_average', 0):.1f}")
            st.button(
                "🗑 Удалить",
                key=f"del_{fav_id}",
                on_click=remove_favorite,
                args=(fav_id,),
            )
            st.divider()

st.title("🎬 MovieMatch")
st.write("Выбери настроение — получи фильмы из реального API.")

mood = st.selectbox("Какое настроение?", list(MOODS.keys()))

company = st.radio(
    "С кем смотрим?",
    [
        "👤 Один / одна",
        "❤️ Вдвоём",
        "👨‍👩‍👧 С семьёй",
        "🎉 С друзьями",
    ],
    horizontal=True,
)

# PRO №1: выбор нескольких жанров
chosen_genres = st.multiselect(
    "Жанры (необязательно — если выбрать, они заменят настроение)",
    list(GENRES.keys()),
)

genre_mode = st.radio(
    "Как искать по выбранным жанрам?",
    ["Любой из выбранных", "Все выбранные сразу"],
    horizontal=True,
)

min_rating = st.slider(
    "Минимальный рейтинг",
    min_value=5.0,
    max_value=9.0,
    value=7.0,
    step=0.1,
)

year_from = st.number_input(
    "Фильмы не старше года",
    min_value=1980,
    max_value=2026,
    value=2010,
    step=1,
)

# МОЁ ИЗМЕНЕНИЕ №2: можно выбрать, сколько фильмов показать
count = st.slider(
    "Сколько фильмов показать?",
    min_value=3,
    max_value=6,
    value=3,
)

if st.button("🎬 Подобрать фильмы", type="primary"):
    try:
        movies, raw_data = get_movies(
            mood,
            company,
            min_rating,
            int(year_from),
            count,
            chosen_genres,
            genre_mode,
        )

        # Запоминаем результат, чтобы он не исчезал
        # при нажатии на «В избранное»
        st.session_state.movies = movies
        st.session_state.raw_data = raw_data
        st.session_state.searched = True

    except requests.exceptions.HTTPError as error:
        status = error.response.status_code
        st.session_state.movies = []
        st.session_state.raw_data = None
        st.session_state.searched = False

        if status == 401:
            st.error("Ошибка 401. Проверь TMDB_TOKEN.")
        elif status == 429:
            st.error("Ошибка 429. Слишком много запросов. Попробуй позже.")
        else:
            st.error(f"API вернул ошибку: {status}")

    except requests.exceptions.RequestException:
        st.session_state.searched = False
        st.error(
            "Не удалось подключиться к API. "
            "Проверь интернет и попробуй ещё раз."
        )

    except Exception as error:
        st.session_state.searched = False
        st.error(f"Ошибка: {error}")

# Показ результатов (берём из памяти страницы)
if st.session_state.get("searched"):
    movies = st.session_state.movies

    if not movies:
        st.warning(
            "Ничего не найдено. "
            "Попробуй снизить рейтинг, изменить год или жанры."
        )
    else:
        # Карточки по 3 в ряд
        for start in range(0, len(movies), 3):
            row = movies[start:start + 3]
            columns = st.columns(3)

            for column, movie in zip(columns, row):
                with column:
                    show_card(movie)

        with st.expander("🔍 Посмотреть сырой ответ API"):
            st.json(st.session_state.raw_data["results"][:3])

st.divider()

st.caption(
    "This product uses the TMDB API "
    "but is not endorsed or certified by TMDB."
)
