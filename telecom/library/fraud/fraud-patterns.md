# The fraud patterns (simulated)

Larkstone Telecom (simulated). A document of the fraud desk.

> Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real operator, a real customer or a real procedure.

## What this document is

The seven written patterns the nightly screening measures on an account. A pattern that is met is a reason for the fraud desk to look. It is not a finding that anybody committed fraud.

## The patterns

**FP-1 One line in two places.** One line registers on the network at two sites 50 km or more apart with 20 minutes or fewer between the two registrations. Exactly 50 km and exactly 20 minutes both meet it.

**FP-2 Many lines on one identity document.** 4 or more lines opened on one identity document number in the 7 days of the period. Exactly 4 meets it.

**FP-3 Many lines at one address.** 5 or more lines opened at one service address in the 7 days of the period, as the line-opening records give the address. Exactly 5 meets it.

**FP-4 Bursts of short calls.** 200 or more outgoing calls of 6 seconds or shorter from one line in one hour to numbers in one range of 100 numbers. Exactly 200 calls meets it, and a call of exactly 6 seconds is counted.

**FP-5 A number presented by calls the line did not make.** 10 or more calls in one day that arrive from another operator presenting the line's number, while the line's own records show no outgoing call at those times. Exactly 10 meets it.

**FP-6 A billing anomaly.** The usage charges of the current bill period so far are 5.0 times or more the average usage charges of the last three bills. Exactly 5.0 times meets it.

**FP-7 High-cost calls on a new line.** 60 minutes or more of calls to high-cost destination ranges in one day on a line opened 30 days or fewer before. Exactly 60 minutes meets it, and a line opened exactly 30 days before the day of the calls is counted.
