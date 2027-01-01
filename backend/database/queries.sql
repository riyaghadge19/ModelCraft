-- Create a conversation
INSERT INTO conversations (title)
VALUES ('New conversation')
RETURNING *;

-- Retrieve conversation history
SELECT *
FROM conversations
ORDER BY updated_at DESC;

-- Save a message
INSERT INTO messages (conversation_id, role, content)
VALUES (1, 'user', 'Example message')
RETURNING *;

-- Retrieve messages in a conversation
SELECT *
FROM messages
WHERE conversation_id = 1
ORDER BY created_at ASC;

-- Save an analysis result
INSERT INTO analysis_results
(conversation_id, module, input_type, input_summary,
 findings, evidence, limitations, status, result_text, execution_metadata)
VALUES
(1, 'general', 'text', 'Example input',
 '[]'::json, '[]'::json, '[]'::json,
 'incomplete', 'No findings generated', '{}'::json)
RETURNING *;

-- Retrieve analysis results
SELECT *
FROM analysis_results
ORDER BY created_at DESC;

-- Retrieve one analysis result
SELECT *
FROM analysis_results
WHERE id = 1;
