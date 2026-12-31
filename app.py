import html
import requests
import streamlit as st

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from streamlit_searchbox import st_searchbox


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="SIMFLIX",
    page_icon="🎬",
    layout="wide"
)

TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_URL = "https://image.tmdb.org/t/p/w500"

TMDB_API_KEY = st.secrets["TMDB_API_KEY"]


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background-color: #101010;
    color: white;
}

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.simflix-logo {
    color: #e50914;
    font-size: 44px;
    font-weight: 800;
    letter-spacing: -2px;
}

.simflix-subtitle {
    color: #aaaaaa;
    font-size: 14px;
    margin-bottom: 30px;
}

.section-title {
    font-size: 23px;
    font-weight: 700;
    margin-top: 30px;
    margin-bottom: 18px;
}

.movie-title {
    font-size: 30px;
    font-weight: 800;
    margin-bottom: 8px;
}

.movie-meta {
    color: #aaaaaa;
    font-size: 14px;
    margin-bottom: 18px;
}

.movie-description {
    color: #cccccc;
    line-height: 1.8;
    font-size: 15px;
}

.recommendation-title {
    font-size: 15px;
    font-weight: 700;
    margin-top: 8px;
}

.recommendation-info {
    font-size: 12px;
    color: #aaaaaa;
}

div.stButton > button {
    background-color: #e50914;
    color: white;
    border: none;
    border-radius: 7px;
    font-weight: 700;
    min-height: 43px;
}

div.stButton > button:hover {
    background-color: #b80710;
    color: white;
}

[data-testid="stImage"] img {
    border-radius: 8px;
}

hr {
    border-color: #333333;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# HEADER
# =========================================================

st.markdown(
    '<div class="simflix-logo">SIMFLIX</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="simflix-subtitle">'
    'Discover your next favourite movie.'
    '</div>',
    unsafe_allow_html=True
)


# =========================================================
# HTTP SESSION
# =========================================================

@st.cache_resource
def get_session():

    session = requests.Session()

    retry = Retry(
        total=3,
        connect=3,
        read=2,
        backoff_factor=0.8,
        status_forcelist=[
            429, 500, 502, 503, 504
        ],
        allowed_methods=["GET"]
    )

    adapter = HTTPAdapter(max_retries=retry)

    session.mount("https://", adapter)
    session.mount("http://", adapter)

    session.headers.update({
        "User-Agent": "SIMFLIX/1.0"
    })

    return session


SESSION = get_session()


# =========================================================
# MOVIE SEARCH
# =========================================================

@st.cache_data(ttl=1800, show_spinner=False)
def search_movies(query, api_key):

    if not query or not api_key:
        return None

    try:
        response = SESSION.get(
            f"{TMDB_BASE_URL}/search/movie",
            params={
                "api_key": api_key,
                "query": query,
                "include_adult": False,
                "language": "en-US",
                "page": 1
            },
            timeout=(8, 25)
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException:
        return None

    except ValueError:
        return None


# =========================================================
# MOVIE DETAILS
# =========================================================

@st.cache_data(ttl=21600, show_spinner=False)
def get_movie_details(movie_id, api_key):

    if not api_key:
        return None

    try:
        response = SESSION.get(
            f"{TMDB_BASE_URL}/movie/{movie_id}",
            params={
                "api_key": api_key,
                "language": "en-US"
            },
            timeout=(8, 25)
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException:
        return None

    except ValueError:
        return None


# =========================================================
# TMDB RECOMMENDATIONS
# =========================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_recommendations(movie_id, api_key):

    if not api_key:
        return None

    try:
        response = SESSION.get(
            f"{TMDB_BASE_URL}/movie/{movie_id}/recommendations",
            params={
                "api_key": api_key,
                "language": "en-US",
                "page": 1
            },
            timeout=(8, 25)
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException:
        return None

    except ValueError:
        return None


# =========================================================
# SIMILAR MOVIES FALLBACK
# =========================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_similar_movies(movie_id, api_key):

    if not api_key:
        return None

    try:
        response = SESSION.get(
            f"{TMDB_BASE_URL}/movie/{movie_id}/similar",
            params={
                "api_key": api_key,
                "language": "en-US",
                "page": 1
            },
            timeout=(8, 25)
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException:
        return None

    except ValueError:
        return None


# =========================================================
# IMAGE URL
# =========================================================

def get_poster_url(poster_path):

    if not poster_path:
        return None

    return f"{TMDB_IMAGE_URL}{poster_path}"


# =========================================================
# RELEASE YEAR
# =========================================================

def get_year(movie):

    release_date = movie.get("release_date", "")

    if release_date and len(release_date) >= 4:
        return release_date[:4]

    return "Year unavailable"


# =========================================================
# SEARCH AUTOCOMPLETE
# =========================================================

def movie_search_suggestions(searchterm):

    if not searchterm or len(searchterm.strip()) < 2:
        return []

    query = searchterm.strip()

    data = search_movies(
        query,
        TMDB_API_KEY
    )

    if data is None:
        return []

    suggestions = []
    seen_ids = set()
    seen_labels = set()
    suggestion_map = {}

    for movie in data.get("results", []):

        movie_id = movie.get("id")
        title = movie.get("title", "").strip()

        if not movie_id or not title:
            continue

        movie_id = int(movie_id)

        if movie_id in seen_ids:
            continue

        seen_ids.add(movie_id)

        year = get_year(movie)

        original_language = movie.get(
            "original_language",
            ""
        )

        display_title = title

        if year != "Year unavailable":
            display_title += f" ({year})"

        if display_title in seen_labels:
            display_title += (
                f" · {original_language.upper()} "
                f"· TMDB #{movie_id}"
            )

        seen_labels.add(display_title)
        suggestions.append(display_title)

        suggestion_map[display_title] = {
            "id": movie_id,
            "title": title,
            "year": year
        }

    st.session_state["tmdb_suggestion_map"] = suggestion_map

    return suggestions[:20]


# =========================================================
# SESSION STATE
# =========================================================

if "tmdb_suggestion_map" not in st.session_state:
    st.session_state.tmdb_suggestion_map = {}

if "selected_tmdb_movie" not in st.session_state:
    st.session_state.selected_tmdb_movie = None

if "searched_tmdb_movie" not in st.session_state:
    st.session_state.searched_tmdb_movie = None


# =========================================================
# SEARCH INTERFACE
# =========================================================

st.markdown(
    '<div class="section-title">Search for a movie</div>',
    unsafe_allow_html=True
)

selected_suggestion = st_searchbox(
    search_function=movie_search_suggestions,
    placeholder="Type a movie name...",
    label="",
    key="simflix_tmdb_search",
    clear_on_submit=False,
    debounce=300
)

search_col, clear_col = st.columns([1, 5])

with search_col:

    search_clicked = st.button(
        "Search",
        type="primary",
        use_container_width=True
    )

with clear_col:

    clear_clicked = st.button("Clear")

if clear_clicked:

    st.session_state.searched_tmdb_movie = None
    st.session_state.selected_tmdb_movie = None

    st.rerun()

if search_clicked:

    if not selected_suggestion:

        st.warning(
            "Type a movie name and select a suggestion."
        )

    else:

        movie_data = st.session_state.tmdb_suggestion_map.get(
            selected_suggestion
        )

        if movie_data:

            st.session_state.selected_tmdb_movie = movie_data
            st.session_state.searched_tmdb_movie = movie_data

            st.rerun()

        else:

            st.warning(
                "Please select a movie from the dropdown again."
            )


# =========================================================
# DISPLAY SELECTED MOVIE
# =========================================================

movie_selection = st.session_state.get(
    "searched_tmdb_movie"
)

if movie_selection:

    movie_id = int(movie_selection["id"])

    st.markdown("---")

    with st.spinner("Loading movie details..."):

        movie = get_movie_details(
            movie_id,
            TMDB_API_KEY
        )

    if movie is None:

        st.error(
            "Could not load movie details. Please try again."
        )

    else:

        title = movie.get("title", "Unknown movie")

        overview = movie.get(
            "overview",
            "No description available."
        )

        poster_path = movie.get("poster_path")

        release_date = movie.get(
            "release_date",
            ""
        )

        rating = movie.get("vote_average", 0)

        vote_count = movie.get("vote_count", 0)

        genres = [
            genre["name"]
            for genre in movie.get("genres", [])
        ]

        language = movie.get(
            "original_language",
            ""
        )

        runtime = movie.get("runtime")

        # MOVIE DETAILS

        poster_col, details_col = st.columns([1, 3])

        with poster_col:

            poster_url = get_poster_url(poster_path)

            if poster_url:

                st.image(
                    poster_url,
                    use_container_width=True
                )

            else:

                st.markdown("Poster unavailable")

        with details_col:

            st.markdown(
                f'<div class="movie-title">'
                f'{html.escape(title)}</div>',
                unsafe_allow_html=True
            )

            metadata = []

            if release_date:
                metadata.append(release_date[:4])

            if rating:
                metadata.append(
                    f"⭐ {float(rating):.1f}/10 TMDB"
                )

            if genres:
                metadata.append(", ".join(genres))

            if runtime:
                metadata.append(f"{runtime} minutes")

            if language:
                metadata.append(
                    f"Language: {language.upper()}"
                )

            st.markdown(
                '<div class="movie-meta">'
                + html.escape(" | ".join(metadata))
                + '</div>',
                unsafe_allow_html=True
            )

            st.markdown(
                '<div class="section-title">Story</div>',
                unsafe_allow_html=True
            )

            st.markdown(
                '<div class="movie-description">'
                + html.escape(overview)
                + '</div>',
                unsafe_allow_html=True
            )

            st.caption(
                f"TMDB ID: {movie_id} | Votes: {vote_count}"
            )

        # =================================================
        # RECOMMENDATIONS
        # =================================================

        st.markdown("---")

        st.markdown(
            '<div class="section-title">'
            'Movies Similar to This'
            '</div>',
            unsafe_allow_html=True
        )

        with st.spinner("Finding similar movies..."):

            recommendation_data = get_recommendations(
                movie_id,
                TMDB_API_KEY
            )

            recommendation_movies = []

            if recommendation_data:
                recommendation_movies = (
                    recommendation_data.get("results", [])
                )

            if not recommendation_movies:

                similar_data = get_similar_movies(
                    movie_id,
                    TMDB_API_KEY
                )

                if similar_data:
                    recommendation_movies = (
                        similar_data.get("results", [])
                    )

        # REMOVE DUPLICATES

        unique_recommendations = []
        seen_recommendation_ids = set()

        for recommended in recommendation_movies:

            recommended_id = recommended.get("id")

            if not recommended_id:
                continue

            recommended_id = int(recommended_id)

            if recommended_id == movie_id:
                continue

            if recommended_id in seen_recommendation_ids:
                continue

            seen_recommendation_ids.add(recommended_id)
            unique_recommendations.append(recommended)

        if not unique_recommendations:

            st.info(
                "TMDB has not returned recommendations "
                "for this movie yet."
            )

        else:

            st.caption(
                "Recommendations are provided by TMDB."
            )

            # RECOMMENDATION COUNT SELECTOR

            recommendation_count = st.selectbox(
                "Number of similar movies",
                options=[5, 10, 15, 20],
                index=3,
                key="recommendation_count"
            )

            displayed_recommendations = (
                unique_recommendations[:recommendation_count]
            )

            st.caption(
                f"Showing {len(displayed_recommendations)} movies"
            )

            # DISPLAY MOVIES IN ROWS OF FIVE

            for start in range(
                0,
                len(displayed_recommendations),
                5
            ):

                row = displayed_recommendations[
                    start:start + 5
                ]

                columns = st.columns(5)

                for column, recommended in zip(columns, row):

                    with column:

                        rec_title = recommended.get(
                            "title",
                            "Unknown movie"
                        )

                        rec_poster = recommended.get(
                            "poster_path"
                        )

                        rec_year = get_year(recommended)

                        rec_rating = recommended.get(
                            "vote_average",
                            0
                        )

                        poster_url = get_poster_url(
                            rec_poster
                        )

                        if poster_url:

                            st.image(
                                poster_url,
                                use_container_width=True
                            )

                        else:

                            st.markdown("🎬 Poster unavailable")

                        st.markdown(
                            '<div class="recommendation-title">'
                            + html.escape(rec_title)
                            + '</div>',
                            unsafe_allow_html=True
                        )

                        st.markdown(
                            '<div class="recommendation-info">'
                            + html.escape(rec_year)
                            + '</div>',
                            unsafe_allow_html=True
                        )

                        if rec_rating:

                            st.caption(
                                f"⭐ {float(rec_rating):.1f}/10"
                            )


# =========================================================
# FOOTER
# =========================================================

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        color:#777;
        font-size:12px;
        padding:15px;
    ">
        SIMFLIX · Movie Discovery Platform
        <br><br>
        This product uses the TMDB API but is not endorsed
        or certified by TMDB.
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div style="text-align:center;">
        <img
            src="https://www.themoviedb.org/assets/2/v4/logos/v2/long.svg"
            width="130"
        >
    </div>
    """,
    unsafe_allow_html=True
)