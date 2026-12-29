-- PostgreSQL: structured data that must stay consistent.
CREATE TABLE technicians (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, skills TEXT[] NOT NULL
);
CREATE TABLE customers (
    id SERIAL PRIMARY KEY, name TEXT NOT NULL, phone TEXT UNIQUE NOT NULL,
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE visits (
    id TEXT PRIMARY KEY,
    customer_id INT REFERENCES customers(id),
    appliance TEXT NOT NULL,
    technician_id TEXT REFERENCES technicians(id),
    slot TEXT NOT NULL,
    visit_date DATE NOT NULL,
    status TEXT NOT NULL DEFAULT 'booked',
    -- The same technician slot can never be booked twice:
    UNIQUE (technician_id, visit_date, slot)
);
CREATE TABLE waiting_list (
    id SERIAL PRIMARY KEY, customer_id INT REFERENCES customers(id),
    appliance TEXT NOT NULL, preferred_slot TEXT, created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE call_responses (
    id SERIAL PRIMARY KEY, visit_id TEXT REFERENCES visits(id),
    keypress TEXT,               -- '1','2','3', any wrong key, NULL = no answer
    outcome TEXT NOT NULL, created_at TIMESTAMPTZ DEFAULT now()
);

-- Demo query: tomorrow's schedule by technician
SELECT t.name AS technician, v.slot, c.name AS customer, v.appliance, v.status
FROM visits v
JOIN technicians t ON t.id = v.technician_id
JOIN customers c ON c.id = v.customer_id
WHERE v.visit_date = CURRENT_DATE + 1
ORDER BY t.name, v.slot;
