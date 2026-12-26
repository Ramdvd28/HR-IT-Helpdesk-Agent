INSERT INTO employees VALUES ('E001','Engineering'),('E002','Finance') ON CONFLICT DO NOTHING;
INSERT INTO balances VALUES ('E001',12),('E002',7) ON CONFLICT DO NOTHING;
INSERT INTO tickets(id,employee_id,category,description) VALUES (-1,'E002','device','Replacement keyboard') ON CONFLICT DO NOTHING;
