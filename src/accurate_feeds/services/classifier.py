from sentence_transformers import SentenceTransformer, util


class SemanticClassifier:
    def __init__(self, model: SentenceTransformer, topics: list[str]):
        self.model = model
        self.topics = topics
        self.topic_embeddings = self.model.encode(topics, convert_to_tensor=True)

    def score(self, text: str) -> tuple[float, str]:
        embedding = self.model.encode(text, convert_to_tensor=True)
        similarities = util.cos_sim(embedding, self.topic_embeddings)
        max_score = float(similarities.max())
        topic_index = int(similarities.argmax())
        return max_score, self.topics[topic_index]

