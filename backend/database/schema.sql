CREATE TABLE IF NOT EXISTS conversations (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL DEFAULT 'New conversation',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS messages (
    id SERIAL PRIMARY KEY,
    conversation_id INTEGER NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL
        CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id SERIAL PRIMARY KEY,
    conversation_id INTEGER
        REFERENCES conversations(id) ON DELETE SET NULL,
    module VARCHAR(100) NOT NULL,
    input_type VARCHAR(50) NOT NULL,
    input_summary TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'pending',
    findings JSON NOT NULL DEFAULT '[]'::json,
    evidence JSON NOT NULL DEFAULT '[]'::json,
    limitations JSON NOT NULL DEFAULT '[]'::json,
    result_text TEXT,
    execution_metadata JSON NOT NULL DEFAULT '{}'::json,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages(conversation_id);

CREATE INDEX IF NOT EXISTS idx_analysis_conversation
    ON analysis_results(conversation_id);

CREATE INDEX IF NOT EXISTS idx_analysis_created
    ON analysis_results(created_at DESC);
