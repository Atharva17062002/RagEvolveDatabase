-- Sources to be scraped
CREATE TABLE IF NOT EXISTS library_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid (),
    name TEXT NOT NULL,
    version TEXT DEFAULT 'latest',
    documentation_url TEXT NOT NULL UNIQUE,
    description TEXT,
    crawl_frequency_hours INTEGER DEFAULT 24,
    last_crawled_at TIMESTAMPTZ,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for querying active jobs
CREATE INDEX IF NOT EXISTS idx_library_sources_active ON library_sources (is_active)
WHERE
    is_active = TRUE;