# Flow diagram

```mermaid
flowchart TD
    A[Calling agent<br/>Press 1 confirm / 2 cancel / 3 reschedule] --> B{Key pressed?}
    B -->|1 or 3| C[Detail agent<br/>problem, landmark, slot<br/>Hindi/English -> JSON]
    B -->|2 cancel| F[Decision agent]
    B -->|wrong key / no answer| F
    C --> D{Urgent, opt-out,<br/>or unknown question?}
    D -->|yes| E[Human handoff]
    D -->|no| F
    E --> F
    F --> G[Final schedule<br/>freed slots -> waiting list<br/>one-line reason each]
```

State (customer, keypress, reply, extracted JSON, outcome, transcript,
decision log) flows through every node. Conditional edges route
confirm/reschedule to the detail agent and urgent/unknown cases to a human.
