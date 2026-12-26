CREATE TABLE IF NOT EXISTS employees (id text PRIMARY KEY, department text NOT NULL);
CREATE TABLE IF NOT EXISTS balances (employee_id text PRIMARY KEY REFERENCES employees, days int NOT NULL CHECK(days BETWEEN 0 AND 365));
CREATE TABLE IF NOT EXISTS tickets (
 id serial PRIMARY KEY, employee_id text REFERENCES employees NOT NULL,
 category text NOT NULL CHECK(category IN ('vpn','device','password')),
 description text NOT NULL CHECK(length(description) BETWEEN 5 AND 160)
);
CREATE TABLE IF NOT EXISTS policies (section text PRIMARY KEY, document text NOT NULL, body text NOT NULL, model text NOT NULL);
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT SELECT ON policies TO policy_reader;
GRANT SELECT ON employees,balances TO desk_tools;
GRANT INSERT(employee_id,category,description), SELECT(id) ON tickets TO desk_tools;
GRANT USAGE ON SEQUENCE tickets_id_seq TO desk_tools;
ALTER TABLE employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE balances ENABLE ROW LEVEL SECURITY;
ALTER TABLE tickets ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS own ON employees;
DROP POLICY IF EXISTS own ON balances;
DROP POLICY IF EXISTS own ON tickets;
CREATE POLICY own ON employees FOR SELECT TO desk_tools USING (id='E001');
CREATE POLICY own ON balances FOR SELECT TO desk_tools USING (employee_id='E001');
CREATE POLICY own ON tickets TO desk_tools USING (employee_id='E001') WITH CHECK (employee_id='E001');
CREATE TABLE IF NOT EXISTS drafts (
 token text PRIMARY KEY, employee_id text REFERENCES employees NOT NULL, category text NOT NULL,
 expires timestamptz DEFAULT now()+interval '5 minutes'
);
GRANT INSERT,DELETE,SELECT ON drafts TO desk_tools;
ALTER TABLE drafts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS own ON drafts;
CREATE POLICY own ON drafts TO desk_tools USING (employee_id='E001') WITH CHECK (employee_id='E001');
