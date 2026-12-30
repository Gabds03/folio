CREATE TABLE IF NOT EXISTS staff (
  name text PRIMARY KEY, password_hash text NOT NULL,
  role text NOT NULL CHECK(role IN ('manager','clerk'))
);
CREATE TABLE IF NOT EXISTS sessions (
  token text PRIMARY KEY, employee text NOT NULL REFERENCES staff,
  expires timestamptz NOT NULL DEFAULT now() + interval '1 hour'
);
CREATE TABLE IF NOT EXISTS items (
  sku text PRIMARY KEY, title text NOT NULL, stock integer NOT NULL CHECK(stock>=0),
  cents integer NOT NULL CHECK(cents>0)
);
INSERT INTO items VALUES
('PA-01','Grid notebook',18,850),('PA-02','Kraft envelopes',4,425),
('DE-01','Brass clips',36,320),('DE-02','Graphite set',0,670),
('WR-01','Ink roller',12,550),('WR-02','Chisel markers',5,720)
ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS orders (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  employee text NOT NULL REFERENCES staff, sku text NOT NULL REFERENCES items,
  qty integer NOT NULL CHECK(qty>0), cents integer NOT NULL,
  placed timestamptz NOT NULL DEFAULT now()
);
