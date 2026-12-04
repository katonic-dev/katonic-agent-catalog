## Model registry (system: models)

The model registry: the machine learning models the company has built, each with its owner, their registry entries and evaluation results, their deployment records and monitoring metrics, and the profiles of their training data. Each part an agent reads sits beside these, with its own section below.

### Models

| What | Ids | Notes |
|---|---|---|
| Models | DTM-1 to DTM-4 | DTM-1 Weekly demand forecast; DTM-2 Late delivery risk; DTM-3 Service visit duration; DTM-4 Stock-out risk |

- `get_model` with `DTM-1` gives Weekly demand forecast.
- `get_model` with `DTM-999` answers 404: "No model with id DTM-999. The models are DTM-1 to DTM-4."
