from ninja import Schema


class AgentSearchDTO(Schema):
    query: str
    top_k: int = 10


class AgentQueryDTO(Schema):
    question: str
    max_context_notes: int = 5


class AgentResponseDTO(Schema):
    answer: str
    relevant_notes_count: int


class AgentSimilarNoteDTO(Schema):
    id: int
    title: str
    content: str
    similarity_score: float
