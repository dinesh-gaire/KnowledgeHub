# LlamaIndex compared with LangChain

## Observed while building
| Topic | LangChain (the app) | LlamaIndex (experiment) |
|---|---|---|
| PDF loading | pypdf with custom cleaning | `SimpleDirectoryReader` |
| Chunking | 1000 characters, configurable | Library defaults |
| Vector store | ChromaDB, persistent | In-memory default |
| gemini-embedding-2 | Custom `Embeddings` class | Subclass of the built-in class |
| Dependencies | Part of the app | Needs a separate environment |
| Control | Each step is explicit | Much is handled by the query engine |

## Measured
Add hit@5 from both, and your own view on developer experience.