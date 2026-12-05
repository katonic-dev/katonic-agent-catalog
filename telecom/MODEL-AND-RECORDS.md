# Where the model runs and what is kept

For the architect and the risk officer of an operator that builds these agents on its own Katonic cluster. It says where a model call goes, what each agent sends to the model, and what the platform keeps of a run. Settings and periods can differ between releases: confirm them for the release you install.

## Where the model runs

- **Every model call goes through the AI Gateway inside your cluster.** An agent does not call a model provider itself.
- **An agent names a tier, not a model.** Each `agent.yaml` in this pack gives a tier: Fast, Balanced or Reasoning. The gateway picks the model for that tier from the models your administrator has enabled for the tenant.
- **You choose the models.** A model can be one you serve yourself inside your infrastructure, or a hosted model you connect with your own key. An agent can also be pinned to one named model, which then serves it whatever its tier.
- **With a self-hosted model, nothing an agent reads leaves your infrastructure.** With a hosted model, the provider receives the whole call: the agent's instructions, the conversation, and whatever the tools returned in that turn or that step.
- **The pack names no model.** The tests of each agent say what a right answer holds. Run them on the model you choose, five times each, before anyone relies on a draft.

## What each agent sends to the model

It differs by the kind of agent.

- **A workflow agent** sends only what its model step is given, and the step is narrow. Trouble Ticket Enrichment sends the notes of the ticket and not the alarms, the services or the customers. Contact Summary sends the turns of the transcript and not the account. Three workflows have no model step at all. Each agent's [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) has a section, "What reaches the model", that lists what is sent and what is not.
- **A chat agent or a team** sends the person's message and the whole reply of every tool it calls. For Bill Explanation that is the bill. For Fault Diagnosis it is the customer's fault report and the line's tests.

Where personal data must not reach a hosted model, pin those agents to a model inside your infrastructure.

## What the platform keeps of a run

All of it is kept in the databases of your own cluster.

| What | What is kept |
|---|---|
| A workflow run | Who or what started it, what it was started with, its result, its status and its token counts |
| Each step of a workflow run | What the step was handed and what it returned, including the reply of a model step, the model that served it and any error |
| A chat | Every message of the person and of the agent, in full. Each tool call with its arguments and its result. The model that answered, the token counts, the cost and the time taken |
| A trace | For each model call and tool call: the model or tool, the time and the counts, without the text. For the run as a whole: the question and the answer, cut short |
| A tool call that waited for approval | Who asked, the arguments in full, who decided, when, and any note. An approval holds for those arguments only and is used once |
| An approval step of a workflow | What the approver was shown, who decided and when |
| Administration | Who published, promoted or approved an agent, and who changed a role or a guardrail, with the change |

Two points for a risk officer:

- **The text of a case is in these records.** A step's output, a chat message and a tool's result hold whatever the systems returned. Access to the run history and the chat history is access to that data. Give it the same care as the systems behind it.
- **Decide how long each record is kept.** Chat history is deleted after a period each tenant sets. Traces and usage records expire after fixed periods. Workflow runs, approvals and the administration record are kept until you remove them. Settle the periods with your records policy before the first real case is run.

## Guardrails and approvals

- **A guardrail profile is something you choose.** A profile checks what goes to the model and what comes back: personal data, credentials, attempts to redirect the agent, unsafe content. An agent published with no profile, in a tenant with no default profile, runs with none of these checks. Set a default profile for the tenant before you publish.
- **A line in the instructions is not a control.** Each agent is told to treat what it reads as material and to follow no instruction in it. That helps, and it does not replace a guardrail profile, the code steps that check the model's answer, or the person who decides.
- **A customer's read is tied to the signed-in customer by the connection, not by the instructions.** An OpenAPI connection has a setting, "Forward caller identity". With it on, every tool call through the connection carries the signed-in person's identity to the API in a header, `X-Principal` unless the connection names another, as the person's platform user id or email, as the connection says. With no identity to send, the platform refuses the call. A connection can also bind one argument of its tools to that identity: the platform fills the argument itself and refuses with "access denied" a call in which the model gave a different value, before the API is called. These are settings of the connection, made by whoever connects the system. The API must take who is asking from the header and answer another customer's record as one it does not hold. Bill Explanation is for care staff as built, and its README says how to put it in front of customers this way.
- **A tool that writes waits where you say it waits.** Each `agent.yaml` lists the tools that save a draft and the tools that wait for approval. Put the approval rules in place before the agent is published, and do not rely on a default.
- **Whoever starts a run cannot approve it.** The name on an approval is taken from the signed-in person who decided.
- **A customer recorded as vulnerable is the operator's own record.** Care staff set the marker on the customer record by the operator's procedure for vulnerable customers, and no agent sets, clears or judges it. It says only that the customer is recorded as vulnerable, when and by which role, and carries no reason. Code places it in Churn Prediction, Fraud Detection, Complaint Handling and Bill Dispute Investigation, and each save refuses a draft that leaves it off or puts it on the wrong customer. It is not sent to the model.

## What leaves the cluster

- Calls to a hosted model, where you have connected one.
- Calls to any tool or server you have connected that runs outside your infrastructure. Two servers this pack suggests for reading public pages are of that kind: see the `met_by` lines in each `agent.yaml`.
- The gateway reads a public list of model prices from time to time, and sends no data with the request. It can be turned off for a cluster with no route out.

Nothing else in an agent's run needs a route out of the cluster.
