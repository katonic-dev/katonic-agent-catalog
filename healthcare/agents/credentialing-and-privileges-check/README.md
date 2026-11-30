# Credentialing and Privileges Check

For a privileges request or renewal, sets out from the credentialing file held by the organisation's quality system the practitioner's registration and its expiry, the indemnity, the three mandatory training certificates, the case numbers in the last 24 months against the minimum for each privilege asked, the qualifications held, the supervised period and the references, with any item expiring within 90 days, each against the privileges rules CP-1 to CP-9. So the medical staffing officer prepares the file for the credentials committee from one table. It grants, refuses and renews nothing, and never reads a qualification as a privilege.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A privileges request or renewal arriving, or handed to the desk |
| How people meet it | A credentialing file: the Quality and compliance desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's quality system: the credentialing file with the registration and each record of it, the indemnity, the training, the logbook, the qualifications, the references and the supervisor, the practitioner's and the supervisor's grants in the privileges register, and the system's measure of each requirement, in one read |
| Changes | Saves a draft check. The draft grants and refuses nothing and leaves the file and the privileges register as they were |
| State | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |

## What it does

- Reads the file, every time. One read gives the file as held (the practitioner, a first request or a renewal, the privileges asked by procedure code, the registration with the copy of its certificate and any check of the body's register, the indemnity, the three training certificates, the logbook, the qualifications, the references and the supervisor named) and what the system worked out: the end of the 90-day window, the first day the logbook counts, the grants in the privileges register with whether each is held today, and one measure for each requirement with a standing and a sentence.
- Writes one row for each requirement, the first giving the privileges asked and the request, with the system's sentence and its standing as the mark: met, not met, missing, within 90 days, recorded, not a privilege, does not apply, disagree or rules silent. It judges no requirement again and works out no expiry, window or count.
- Keeps a value exactly on its limit as the system does: a certificate that expires on the day of the check is in date, an expiry on the 91st day is not marked within 90 days, and a count equal to the minimum meets it.
- Marks an item in date today and expiring within 90 days as within 90 days. The mark does not count against the request.
- Records a qualification or certificate as held, marked not a privilege, and never adds it to the request.
- Where two records give different values for the same item, such as two expiry dates of one registration, shows both and chooses neither.
- Where the rules hold nothing for the case, such as a registration with a body of another country, marks it rules silent.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every requirement met; a requirement not met; back to the practitioner, documents to send; the records disagree; or the rules are silent.

## What it does not do

- Grant, refuse, renew or limit a privilege, or decide on a request.
- Read a qualification, a certificate or a course as a privilege.
- Judge a practitioner's skill, competence or conduct.
- Work out an expiry, a window or a count of cases of its own.
- Guarantee the same words on every run. The check is a draft for the medical staffing officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The organisation's quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the practitioner and any supervisor from the register and their grants in the privileges register, so the agent reads neither the privileges register nor the privileges rules apart, and needs no search of files.
- The Quality and compliance desk, which sends the file's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

1. Build the workflow from [`workflow/README.md`](workflow/README.md): its table gives every step, and the quick way is to paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into the builder's YAML editor and pick each Tool step's tool on the connection.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_credentialing_check` in Studio, Tool approval policies.
3. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the shape the desk reads. Code writes it; no model writes or judges anything.
4. The tests are in [`tests.yaml`](tests.yaml). [`workflow/README.md`](workflow/README.md) says which of them a workflow answers and which it leaves out, and why.

## The workflow

The agent is built once, as a workflow of fixed steps: [`workflow/README.md`](workflow/README.md) gives the steps, the code and what they guarantee, [`workflow.yaml`](workflow.yaml) the trigger, the form and the checks on a cluster, and [`workflow.canvas.yaml`](workflow.canvas.yaml) the same steps for the builder's YAML editor. It is not a chat agent with a workflow that wraps it. The steps are written and tested on a laptop and have not been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Credentialing and Privileges Check".
- **The form.** One field, "Credentialing file": the file's id.
- **What a run does.** It is given the message "Check credentialing file" with that id, the same message the tests send. A Tool step reads the case, Code steps write every row, the summary and the proposal from the system's measures, the draft is saved and code writes the reply. The workflow's result is that reply, word for word.
- **What else starts it.** A webhook. When a privileges request or renewal arrives, the arrival `privileges-request` calls the workflow's webhook with the file's id. On the invented organisation, `POST /admin/simulate/privileges-request` makes one arrive, numbered from `CRD-9370`, with every document in date and cases six over the minimum.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the organisation holds after each, and one real start by the arrival.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `CRD-9301`: a renewal of gastroscopy and colonoscopy. Indemnity to 1 Mar 2027, the 91st day, not marked; 75 colonoscopies against a minimum of 75, which meets it; a certificate in endoscopic ultrasound recorded as held, not a privilege. Proposal: every requirement met.
- `CRD-9302`: a first request for knee joint replacement. 27 cases against 30, 3 short; the registration within 90 days. Proposal: a requirement not met.
- `CRD-9303`: a renewal of cataract operation. The indemnity cover ended on 18 Nov 2026; the resuscitation certificate expires on the day of the check and is in date. Proposal: back to the practitioner, documents to send.
- `CRD-9304`: a renewal of sleep study reporting. The copy of the certificate and the check of the council's register give two expiry dates. Proposal: the records disagree.
- `CRD-9305`: a locum's first request, registered with a body of another country. The rule names only the Meridia Medical Council. Proposal: the rules are silent.
- `CRD-9399`: the system holds no such file. Two sentences, and nothing is saved.

Everyone and everything in the invented organisation is invented.

## Where it stops for a person

The credentials committee decides privileges. The medical staffing officer prepares the file, asks the practitioner for any document to send and settles two records that disagree. The agent decides nothing, grants nothing, judges no one and changes nothing.
