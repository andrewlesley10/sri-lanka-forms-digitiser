# Problem brief

20 December 2026

## The form

The Grama Niladhari character certificate request. A citizen fills it in to ask for a certificate confirming who they are and where they live, usually because an employer, school or another office has asked for one.

It is a good first form because it is short, common, and carries the same core details as most other requests: name, NIC number, date of birth and address.

## Who uses it

- **The citizen** fills in the paper form by hand, in Sinhala or English, and hands it over in person.
- **The clerk** reads the form, copies the details into a ledger or an office system, and files the paper.
- **The officer** checks the details and signs the certificate.

This tool is for the clerk.

## What happens today

1. The citizen hands in the completed form.
2. The clerk retypes or rewrites each detail.
3. The paper form goes into a physical file.
4. When the record is needed again, someone searches the files by hand.

## What slows it down

- **Retyping.** Every detail is entered by hand a second time.
- **Typos.** A wrong digit in a NIC number is easy to make and hard to spot later.
- **Finding old records.** A paper file can only be searched by the order it was filed in.

## Constraints

- **Languages.** Forms are filled in Sinhala, Tamil and English, often mixed. Version 1 covers Sinhala and English.
- **Internet.** Many offices have a weak connection or none, so the tool must work fully offline.
- **Personal data.** The forms hold citizens' details, which must not leave the office machine. No cloud services.
- **Habits.** Staff know the current process. The tool has to fit into it: the clerk still receives paper and still checks every record.

## What success looks like

Measured on test photos the tool has not seen before:

- The clerk corrects **at most one field per form** on average.
- **Under 2%** of fields are wrong without being flagged for the clerk to check.
- A form is read in **under 10 seconds** on an ordinary laptop.
- Any saved record can be found by name or NIC number.

These are targets. The measured results will be in `reports/accuracy.md`.

## Out of scope for version 1

Real handwriting, Tamil, other form types, cloud deployment, and logins and roles.

## Assumptions to confirm

This brief is written from general knowledge of how these offices work, not from visiting one. Before a real deployment, these would be checked with a clerk:

- The steps in "What happens today", and how long each takes.
- Which details the clerk needs to record, and where they record them.
- How often old records are looked up, and by what.
