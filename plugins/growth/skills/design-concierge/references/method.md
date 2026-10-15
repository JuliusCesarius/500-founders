# Wizard of Oz / Concierge method

## Step 1. Front stage

- Number the steps from the first touch to the result the customer receives. Each step is one thing the customer does or receives.
- Use the minimum interface, in this order of preference:
  1. email
  2. form
  3. shared doc or sheet
  4. chat
  5. a simple web page or Artifact

  Choose whatever already exists over whatever must be built.
- State the promise and the timing in one line, for example "Your readiness report within 24 hours of upload". The promise must be something the back stage can meet at the capacity the script computes.

## Step 2. Back stage

For each step, record:

- **Done by**:
  - **AI**: only for steps where an error cannot reach the customer.
  - **Person**.
  - **AI + review**: the AI drafts and a person approves before anything is sent.
- **Inputs**: what data the step needs and where it comes from.
- **Tool**: what exists today, such as email, the CRM, a sheet, Claude, or the product's admin panel.
- **Minutes per customer**: from the productize delivery map if it has the step; otherwise mark it `ESTIMATE`.
- **Quality check**: what the reviewer checks before the customer sees anything, and the reject rule.

### Operator script and templates

- The checklist the operator follows for each customer, in order.
- The message templates, with `[slots]` for customer-specific data.
- The AI prompts, complete and ready to paste. Each prompt states:
  - the input it receives
  - the output format
  - what it must never do (invent numbers, promise dates, give advice outside scope)
  - that a person reviews the output before it is sent

### Capacity

Get capacity from `concierge_log.py`, which loads operators at 80% only. Past capacity, quality drops. Take fewer customers rather than miss the promise.

## Step 3. Disclosure and safety

### Disclosure

Disclosure is **required** in health, finance and legal work, wherever local rules ask for it, and whenever a customer asks. If in doubt, disclose.

> "A specialist on our team reviews every [report] before it reaches you. We use AI tools to prepare drafts; nothing is sent without human review."

Concierge is disclosed by design. A Wizard of Oz in a regulated domain must disclose human review and AI use; that does not break the test, because the customer is still judging the outcome.

### Data handling

Cover four things:

- which customer data we touch
- where it is stored (name the tool)
- who can see it
- how long we keep it after the test

Never paste customer data into tools the customer has not agreed to.

### Missed timing

Decide in advance what happens when the promise is missed: tell the customer before the deadline, give a new time, and log the miss.

## Step 4. Measurement

**Log per customer**, per cycle (the workbook columns):

- operator minutes
- AI minutes
- errors caught in review
- turnaround, against the promise
- the behavior metric from the Impact Map
- whether the customer asked to pay

**Automate signal.** Set it before launch, as counts from the log. For example: "4 of 6 customers use the result weekly for 3 weeks and 2 ask to pay."

**Kill signal.** Also set before launch. For example: "Fewer than 2 of 6 use it after 2 weeks", or "operator time per customer stays above X".

**Iterate.** Use iterate when usage exists but the behavior metric is not moving. Change one variable: the format, the timing or the content.

**Automate first.** Use the script's ranking:

1. rule-based steps with the most operator minutes first
2. judgment-heavy steps stay human until the log shows a pattern

## Hypothesis link

The behavior metric in the log must be the Target Metric of the experiment row. If they differ, fix the row through `growth:shape-hypothesis` before launch.
