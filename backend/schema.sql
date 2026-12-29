CREATE TABLE IF NOT EXISTS users (
 id serial PRIMARY KEY, username text UNIQUE NOT NULL, name text NOT NULL,
 role text NOT NULL CHECK(role IN ('teacher','academic_office','admin')), password text NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
 token text PRIMARY KEY, uid int REFERENCES users NOT NULL, expires timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS rooms (
 id serial PRIMARY KEY, name text UNIQUE NOT NULL, building text NOT NULL, floor int NOT NULL,
 capacity int NOT NULL CHECK(capacity>0), equipment text NOT NULL, description text DEFAULT '',
 status text NOT NULL DEFAULT 'available' CHECK(status IN ('available','maintenance','disabled'))
);
CREATE TABLE IF NOT EXISTS bookings (
 id serial PRIMARY KEY, teacher int REFERENCES users NOT NULL, room int REFERENCES rooms NOT NULL,
 day date NOT NULL, period int NOT NULL CHECK(period BETWEEN 1 AND 10),
 subject text NOT NULL, class_name text NOT NULL, student_count int NOT NULL, note text NOT NULL,
 status text NOT NULL CHECK(status IN ('confirmed','pending','reserved','cancelled'))
);
CREATE UNIQUE INDEX IF NOT EXISTS active_slot ON bookings(room,day,period) WHERE status!='cancelled';
CREATE INDEX IF NOT EXISTS by_day ON bookings(day);
CREATE TABLE IF NOT EXISTS events (
 id serial PRIMARY KEY, actor int REFERENCES users, recipient int REFERENCES users,
 message text NOT NULL, seen boolean DEFAULT false, created timestamptz DEFAULT now()
);
