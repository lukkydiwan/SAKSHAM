CREATE TABLE IF NOT EXISTS internships (
    id integer PRIMARY KEY, title text NOT NULL, company text, location text NOT NULL,
    mode text NOT NULL CHECK (mode IN ('remote','hybrid','on-site')),
    roles text[] NOT NULL, min_education text NOT NULL, required_skills text[] NOT NULL,
    description text NOT NULL, source text NOT NULL, source_url text, application_url text,
    status text NOT NULL CHECK (status IN ('demo','active','archived'))
);
