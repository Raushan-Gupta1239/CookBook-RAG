# Cookbook Chat

Cookbook Chat is a Flask web app that helps you find recipes from ingredients you already have. Type a question like **“What can I make with chickpeas and beets?”** and it returns matching cookbook entries with ingredients, directions, and a link to the original PDF page.

The default version runs locally without an API key. It retrieves recipes rather than asking a language model to write a new answer.

## Features

- Sign up, sign in, and sign out using SQLite-backed accounts and hashed passwords.
- Search by recipe name or ingredients through a simple HTML, CSS, and JavaScript interface.
- Browse an 85-entry dataset adapted from Leanne Brown’s *Good and Cheap*: 79 recipes or recipe families and six cooking methods or ideas.
- Open the cookbook page for each match. If there is no match, the app says so rather than inventing a recipe.

## Run locally

You need Python 3.10 or later. Open the project folder containing `app.py` in VS Code. If you downloaded the expanded dataset separately, place it at `data/good_and_cheap.json`, replacing the starter file.

In PowerShell, run:

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000), choose **Create an account**, and try **“chickpeas and beets”**. The first match should be **Beet and Chickpea Salad**. Flask creates the SQLite database in the `instance/` folder automatically. The Flask development-server warning is normal when running locally.

## How it works

```text
Cookbook JSON → recipe records → local TF-IDF vectors
Browser question → Flask /api/chat → cosine similarity → ranked recipe cards
```

At startup, the app loads the cookbook and creates a local search index. It tokenizes recipe titles and ingredients, then represents them with TF-IDF vectors. When you ask a question, it uses the same vocabulary to represent the question, ranks recipes by cosine similarity, and returns up to three matches. Each returned record keeps the ingredients, steps, and source together.

This is the **retrieval** part of retrieval-augmented generation (RAG). The current setup does not use an LLM to generate answers. The separate OpenRouter update is optional and is not required to run this version.

## Project structure

```text
cookbook-flask/
├── app.py                    # Flask routes and chat endpoint
├── models.py                 # SQLAlchemy User model
├── recipes.py                # CSV/JSON recipe loader
├── embeddings.py             # Tokenization and local search vectors
├── rag.py                    # Recipe retrieval and optional generation
├── main.py                   # Original terminal demo
├── requirements.txt
├── data/
│   └── good_and_cheap.json   # Cookbook used by the web app
├── templates/                # Sign-in, registration, and chat pages
├── static/                   # Styles and browser JavaScript
└── tests/                    # Authentication and search tests
```

## Use your own cookbook

The web app accepts a CSV or JSON dataset with one record per recipe. Each record needs `title`, `ingredients`, and `steps`. You can also include `minutes`, `source`, and `source_url` when available. Set the dataset path before starting Flask:

```powershell
$env:COOKBOOK_PATH = "data/my_recipes.csv"
python app.py
```

Restart Flask after changing the dataset. The app does not upload or automatically parse arbitrary PDFs; convert them into recipe records first.

## Tests

```powershell
python -m unittest discover -s tests -v
```

This is a local demo. Recipe ranking is not a strict pantry, diet, time, or allergen check. Use the source recipe before cooking, and don’t expose the Flask development server publicly.

## Cookbook attribution

Recipe data is adapted from Leanne Brown’s [*Good and Cheap*](https://leannebrown.com/good-and-cheap-2/) ([original PDF](https://leannebrown.com/wp-content/uploads/2024/08/good-and-cheap-by-leanne-brown.pdf)). The dataset preserves page links and uses paraphrased directions. The adapted recipe dataset is shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/); this attribution applies to the cookbook data, not the project code.
