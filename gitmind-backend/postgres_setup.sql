-- Run this file in pgAdmin Query Tool after creating the `gitmind` database.
-- It matches the backend auth/history design:
-- users -> auth_sessions -> repos -> user_repos -> code_files

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(512) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'user',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS auth_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_user_id ON auth_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_token ON auth_sessions(token);

CREATE TABLE IF NOT EXISTS repos (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255),
    github_url VARCHAR(1000) UNIQUE,
    local_path VARCHAR(2000),
    status VARCHAR(100) DEFAULT 'pending',
    user_repo_title TEXT,
    user_overview TEXT,
    user_purpose TEXT,
    user_architecture_summary TEXT
);

CREATE INDEX IF NOT EXISTS idx_repos_name ON repos(name);
CREATE INDEX IF NOT EXISTS idx_repos_github_url ON repos(github_url);

CREATE TABLE IF NOT EXISTS user_repos (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repo_id INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_viewed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_user_repo UNIQUE (user_id, repo_id)
);

CREATE INDEX IF NOT EXISTS idx_user_repos_user_id ON user_repos(user_id);
CREATE INDEX IF NOT EXISTS idx_user_repos_repo_id ON user_repos(repo_id);

CREATE TABLE IF NOT EXISTS code_files (
    id SERIAL PRIMARY KEY,
    repo_id INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    file_path VARCHAR(2000),
    language VARCHAR(255),
    summary TEXT,
    user_summary TEXT
);

CREATE INDEX IF NOT EXISTS idx_code_files_repo_id ON code_files(repo_id);
CREATE INDEX IF NOT EXISTS idx_code_files_file_path ON code_files(file_path);

-- -------------------------------------------------------------------
-- Manual user creation
-- -------------------------------------------------------------------
-- 1. Generate a password hash with:
--    .\.venv\Scripts\python.exe scripts\generate_password_hash.py your_password
--
-- 2. Paste the generated hash below:
--
-- INSERT INTO users (username, password_hash, role)
-- VALUES ('admin1', '<PASTE_GENERATED_HASH>', 'admin');
--
-- INSERT INTO users (username, password_hash, role)
-- VALUES ('user1', '<PASTE_GENERATED_HASH>', 'user');
