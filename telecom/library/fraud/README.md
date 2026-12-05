# Fraud desk documents (simulated)

The written rules of the fraud desk of Larkstone Telecom, a simulated operator, as documents. Nothing here describes a real operator, a real customer or a real procedure.

| Document | Files |
|---|---|
| The fraud patterns | [Markdown](fraud-patterns.md), [PDF](fraud-patterns.pdf) |
| The identity procedure for a SIM swap | [Markdown](identity-procedure-for-a-sim-swap.md), [PDF](identity-procedure-for-a-sim-swap.pdf) |
| Scam reports: the categories and the blocking procedure | [Markdown](scam-categories-and-blocking-procedure.md), [PDF](scam-categories-and-blocking-procedure.pdf) |

## Why they are here

The simulated operator serves each of these rules as numbered records through its fraud system, so that an agent can be tried before any document store is connected. A real operator keeps them as documents. These files are the same texts as documents, for trying an agent with the rules in a knowledge source.

The files are written from the operator's own data by [`demo-operator/tools/make_fraud_documents.py`](../../../demo-operator/tools/make_fraud_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF files need the reportlab package.
