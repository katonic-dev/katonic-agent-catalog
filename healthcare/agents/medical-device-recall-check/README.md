# Medical Device Recall Check

For a maker's recall notice, sets every device of the notice's maker and model in the device register against the notice's range of serial numbers by the recall rules MD-1 to MD-4, one row for each device, so that the medical devices officer sees at once which devices are affected and where they are: affected, on a ward or on loan outside the hospital; not affected; or cannot tell where no serial number is recorded. It takes no device out of use and tells no one; the medical devices officer decides what is done with each affected device.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the quality system when a recall notice is logged, or the medical devices officer by hand |
| How people meet it | A device recall check in Work Room, Automations |
| Reads from | The organisation's quality system: the notice's maker, model and range of serial numbers, the action the maker asks, and the system's check of every device of the model in the register, in one read |
| Changes | Saves a draft check. No device is taken out of use and the register stays as it was |

## What it does

- Reads the notice, every time, by its id.
- Writes one row for each device of the notice's model, with the system's sentence and its standing as the mark: affected; affected, on loan; not affected; or cannot tell.
- Counts both ends of the range as in it, and gives where each affected device is: the ward, or the place it is on loan to and since when.
- Where a device has no serial number recorded, says it cannot be checked and names no serial number of its own.
- Quotes the action the maker asks, whole.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the medical devices officer.

## What it does not do

- Take a device out of use, move or return a device, contact a maker, tell a ward, or change the device register.
- Give a clinical view on the use of a device.

## What you set up

- No model: the workflow has no model step.
- The organisation's quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`instructions.md`](instructions.md) sets the reply's shape: a "Summary" whose last line starts "Saved:", the heading "Draft device recall check. For the medical devices officer. Not issued.", a five-column table (#, Device, What the records show, Source, Mark), and a last line that starts "Proposal:".

- **The form.** One field, "Recall notice".
- **No approval step.** The run saves a draft and changes nothing else.

## Try it

Against the simulated organisation, started with `HEALTH_TODAY=2026-11-30`.

- `RCL-7701`: two Infusa 300 infusion pumps held, neither in the range. Proposal: nothing held is affected.
- `RCL-7702`: three Vigil M5 patient monitors in the range VM5-04100 to VM5-04250, two of them at its ends, on Kestrel, Osprey and Tern Wards; a fourth, VM5-04251, just outside it. Proposal: affected devices to act on.
- `RCL-7703`: an Airlo 2 portable suction unit in the range, on loan to Port Ilvane Hospice since 2 Nov 2026. Proposal: affected devices to act on.
- `RCL-7704`: a Glidebed 7 mattress pump outside the range, and one on Heron Ward with no serial number recorded. Proposal: serial numbers to find first.
- `RCL-7799`: the system holds no such notice. The run ends at the read with the system's own words, and nothing is saved.

## Where it stops for a person

The medical devices officer decides what is done with each affected device and tells the ward or the place it is on loan to, and has a missing serial number found. The agent decides nothing and changes nothing.
