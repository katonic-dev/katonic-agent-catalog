# Service assurance documents (simulated)

The diagnosis procedure and the fault history of Larkstone Telecom, a simulated operator, as documents. Nothing here describes a real operator, a real network or a real procedure.

| Document | Files |
|---|---|
| The diagnosis procedure for a customer's fault, DG-1 to DG-7 | [Markdown](diagnosis-procedure.md), [PDF](diagnosis-procedure.pdf) |
| The fault history of the network equipment, FLT-01 to FLT-13 | [Markdown](fault-history.md), [PDF](fault-history.pdf) |

## Why they are here

The simulated operator serves the diagnosis procedure through its assurance system and the fault history through its performance system, as numbered records, so that Fault Diagnosis and Predictive Maintenance can be tried before any document store is connected. These files are the same texts as documents, for the runs that try each agent with them in a knowledge source: the procedure for Fault Diagnosis, the fault history for Predictive Maintenance.

The files are written from the operator's own data by [`demo-operator/tools/make_site_manual_documents.py`](../../../demo-operator/tools/make_site_manual_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. The PDF files need the reportlab package. The dates of the past faults are those the performance system gives at the operator date 28 Nov 2026.

## What the documents hold on purpose

- The procedure is silent on a fault that comes and goes. No step covers it.
- The fault history holds the figures the comparison is made against, and no comparison. With the history as a document, the count of past faults preceded by a reading in a range is still the performance system's: the document gives the faults, not the count.
