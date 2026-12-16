"""Tokenization and normalized vectors for a small cookbook."""
import math
import re
from collections import Counter


def tokenize(text):
    return re.findall(r"[^\W_]+", text.casefold())


class KeywordEmbeddings:
    """Offline baseline: sparse TF-IDF vectors. No model download."""
    def fit(self, texts):
        texts = list(texts)
        df = Counter(word for text in texts for word in set(tokenize(text)))
        self.idf = {word: 1 + math.log((1 + len(texts)) / (1 + n))
                    for word, n in df.items()}
        return self

    def encode(self, texts):
        result = []
        for text in texts:
            v = {w: (1 + math.log(n)) * self.idf[w]
                 for w, n in Counter(tokenize(text)).items() if w in self.idf}
            norm = math.sqrt(sum(x*x for x in v.values()))
            result.append({w: x / norm for w, x in v.items()} if norm else {})
        return result

    @staticmethod
    def similarity(a, b):
        return sum(x * b.get(w, 0) for w, x in a.items())


class SemanticEmbeddings:
    """SentenceTransformer handles its own tokenizer and dense vectors."""
    def __init__(self, model_name):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)

    def fit(self, texts):
        return self

    def encode(self, texts):
        return self.model.encode(list(texts), normalize_embeddings=True)

    @staticmethod
    def similarity(a, b):
        return float(a @ b)
