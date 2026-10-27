# Evaluation

## Dataset
25 answerable and 2 unanswerable questions over four fictional documents,
including one prompt injection test.

## Metrics
- **hit@k / MRR:** is the expected page retrieved, and how high?
- **recall:** share of expected facts present in the retrieved text
- **faithfulness / relevance:** scored from 0 to 1 by a model judge
- **seconds:** time taken

## Run
```bash
uv run python -m evaluation.evaluate_retrieval
uv run python -m evaluation.evaluate_answers
uv run python -m experiments.chunking_comparison
uv run python -m experiments.retrieval_comparison --llm
```

## Limitations
The dataset is small and clean, so scores will be higher than on real documents.
The judge is also a language model, so check some of its scores by hand.

## Results
Paste the tables from each script here, with the date and model names,
followed by two or three sentences on what you learned.