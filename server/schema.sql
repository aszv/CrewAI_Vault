-- 1. Enable the pgvector extension to work with embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. Create the main table for storing reports
CREATE TABLE IF NOT EXISTS vault_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    query_text TEXT NOT NULL,
    response_content TEXT NOT NULL,
    query_vector VECTOR(768), -- Match with Google Gemini-001 dimensions
    metadata JSONB,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Create the table for consensus voting
CREATE TABLE IF NOT EXISTS vault_votes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    record_id UUID REFERENCES vault_records(id) ON DELETE CASCADE,
    voter_email TEXT,
    vote_type TEXT CHECK (vote_type IN ('upvote', 'downvote')),
    reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    -- Prevent duplicate voting from the same email on the same record
    UNIQUE(record_id, voter_email)
);

-- 4. Create the RPC function for Consensus-Aware Vector Search
-- This function handles similarity calculation and vote aggregation
CREATE OR REPLACE FUNCTION match_vault_records(
  query_embedding vector(768),
  match_threshold float,
  match_count int
)
RETURNS TABLE (
  id uuid,
  query_text text,
  response_content text,
  metadata jsonb,
  similarity float,
  upvote_count bigint,
  downvote_count bigint,
  vote_details jsonb
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    v.id,
    v.query_text,
    v.response_content,
    v.metadata,
    (1 - (v.query_vector <=> query_embedding))::float AS similarity,
    -- Count positive feedback
    (SELECT count(*) FROM vault_votes vv 
     WHERE vv.record_id = v.id AND vv.vote_type = 'upvote')::bigint AS upvote_count,
    -- Count negative feedback
    (SELECT count(*) FROM vault_votes vv 
     WHERE vv.record_id = v.id AND vv.vote_type = 'downvote')::bigint AS downvote_count,
    -- Aggregate detailed feedback for human review
    (SELECT jsonb_agg(jsonb_build_object(
        'email', vv.voter_email,
        'type', vv.vote_type,
        'reason', vv.reason,
        'time', to_char(vv.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')
      )) 
     FROM vault_votes vv 
     WHERE vv.record_id = v.id
    ) AS vote_details
  FROM vault_records v
  WHERE (1 - (v.query_vector <=> query_embedding)) > match_threshold
  ORDER BY similarity DESC
  LIMIT match_count;
END;
$$;