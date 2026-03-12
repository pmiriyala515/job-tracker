CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT OR IGNORE INTO settings (key, value) VALUES ('ai_provider', 'openrouter');
INSERT OR IGNORE INTO settings (key, value) VALUES ('ai_model',    'anthropic/claude-sonnet-4-6');
