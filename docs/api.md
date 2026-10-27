# API

Base path: `/api/v1`. Try every endpoint at `/docs`.
Errors look like `{"error": {"message": "..."}}`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/documents/upload` | Upload a PDF |
| GET | `/documents`, `/documents/{id}` | List or view documents |
| DELETE | `/documents/{id}` | Delete a document, its file and vectors |
| POST | `/documents/{id}/reprocess` | Index again |
| POST | `/chat` | Ask a question |
| GET | `/conversations`, `/conversations/{id}` | List or view conversations |
| DELETE | `/conversations/{id}` | Delete a conversation |
| POST | `/messages/{id}/feedback` | Rate an answer |
| POST | `/research/compare` | Compare documents |
| POST | `/research/extract` | Extract structured information |
| POST | `/research/report` | Write a research report |
| POST | `/agent/execute` | Run the agent |
| GET | `/stats` | Dashboard numbers |

`GET /health` and `GET /ready` are outside the base path.