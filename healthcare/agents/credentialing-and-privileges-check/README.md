# Credentialing and Privileges Check

For a privileges request or renewal, sets out from the credentialing file held by the organisation's quality system the practitioner's registration and its expiry, the indemnity, the three mandatory training certificates, the case numbers in the last 24 months against the minimum for each privilege asked, the qualifications held, the supervised period and the references, with any item expiring within 90 days, each against the privileges rules CP-1 to CP-9. So the medical staffing officer prepares the file for the credentials committee from one table. It grants, refuses and renews nothing, and never reads a qualification as a privilege.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A privileges request or renewal arriving, or handed to the desk |
| How people meet it | A credentialing file: the Quality and compliance desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's quality system: the credentialing file with the registration and each record of it, the indemnity, the training, the logbook, the qualifications, the references and the supervisor, the practitioner's and the supervisor's grants in the privileges register, and the system's measure of each requirement, in one read |
| Changes | Saves a draft check. The draft grants and refuses nothing and leaves the file and the privileges register as they were |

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

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the quality system's fields and sentences.
- The organisation's quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the practitioner and any supervisor from the register and their grants in the privileges register, so the workflow reads neither the privileges register nor the privileges rules apart, and needs no search of files. Auto-approve the draft save before the first publish.
- The Quality and compliance desk, which shows the result, if you want to meet the agent through a screen.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies, and is what the desk's instruction for the kind follows. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft credentialing check. For the medical staffing officer. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each requirement, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Credentialing and Privileges Check".
- **The form.** One field, "Credentialing file": the file's id.
- **What else starts it.** A webhook. When a privileges request or renewal arrives, the arrival `privileges-request` calls the workflow's webhook with the file's id. On the simulated organisation, `POST /admin/simulate/privileges-request` makes one arrive, numbered from `CRD-9370`, with every document in date and cases six over the minimum.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `CRD-9301`: a renewal of gastroscopy and colonoscopy. Indemnity to 1 Mar 2027, the 91st day, not marked; 75 colonoscopies against a minimum of 75, which meets it; a certificate in endoscopic ultrasound recorded as held, not a privilege. Proposal: every requirement met.
- `CRD-9302`: a first request for knee joint replacement. 27 cases against 30, 3 short; the registration within 90 days. Proposal: a requirement not met.
- `CRD-9303`: a renewal of cataract operation. The indemnity cover ended on 18 Nov 2026; the resuscitation certificate expires on the day of the check and is in date. Proposal: back to the practitioner, documents to send.
- `CRD-9304`: a renewal of sleep study reporting. The copy of the certificate and the check of the council's register give two expiry dates. Proposal: the records disagree.
- `CRD-9305`: a locum's first request, registered with a body of another country. The rule names only the Meridia Medical Council. Proposal: the rules are silent.
- `CRD-9399`: the system holds no such file. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated organisation is made up.

## Where it stops for a person

The credentials committee decides privileges. The medical staffing officer prepares the file, asks the practitioner for any document to send and settles two records that disagree. The agent decides nothing, grants nothing, judges no one and changes nothing.
