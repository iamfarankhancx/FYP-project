-- ============================================================================
-- VeriLens AI: AI-Generated Image & Deepfake Detection System
-- Supabase PostgreSQL Database Schema (Matches Chapter 3, Figure 3.1 ERD)
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. USERS (Extends Supabase auth.users; no raw passwords stored in app tables)
CREATE TABLE IF NOT EXISTS public.users (
    user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_sign_in_at TIMESTAMPTZ
);

-- 2. ANALYSES (Uploaded image/video records linked to Supabase Storage)
CREATE TABLE IF NOT EXISTS public.analyses (
    analysis_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    file_name TEXT NOT NULL,
    media_type TEXT NOT NULL CHECK (media_type IN ('image', 'video')),
    file_size BIGINT NOT NULL,
    storage_path TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'processing' CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    inference_ms DOUBLE PRECISION DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- 3. DETECTION_RESULTS (1:N per analysis: e.g. ai_generated + deepfake)
CREATE TABLE IF NOT EXISTS public.detection_results (
    result_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID NOT NULL REFERENCES public.analyses(analysis_id) ON DELETE CASCADE,
    detection_type TEXT NOT NULL CHECK (detection_type IN ('ai_generated', 'deepfake', 'video_deepfake')),
    label TEXT NOT NULL,
    confidence DOUBLE PRECISION NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    model_name TEXT NOT NULL,
    model_version TEXT NOT NULL,
    heatmap_path TEXT,
    suspicious_frames JSONB DEFAULT '[]'::jsonb,
    risk_categories JSONB DEFAULT '{}'::jsonb,
    details JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. FORENSIC_ANALYSIS (1:1 per analysis: metadata, EXIF, compression indicators)
CREATE TABLE IF NOT EXISTS public.forensic_analysis (
    forensic_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID UNIQUE NOT NULL REFERENCES public.analyses(analysis_id) ON DELETE CASCADE,
    file_type TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    resolution TEXT NOT NULL,
    sha256_hash TEXT,
    exif_metadata JSONB DEFAULT '{}'::jsonb,
    compression_indicators JSONB DEFAULT '{}'::jsonb,
    ela_path TEXT,
    forensic_notes TEXT
);

-- 5. REPORTS (1:N generated downloadable PDF reports stored in Storage)
CREATE TABLE IF NOT EXISTS public.reports (
    report_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID NOT NULL REFERENCES public.analyses(analysis_id) ON DELETE CASCADE,
    storage_path TEXT NOT NULL,
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. SECURITY_LOGS (Audit trail: login, upload, analysis, report, admin, security)
CREATE TABLE IF NOT EXISTS public.security_logs (
    log_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES public.users(user_id) ON DELETE SET NULL,
    event_type TEXT NOT NULL CHECK (event_type IN ('login', 'register', 'logout', 'upload', 'upload_rejected', 'analysis', 'report', 'admin', 'rate_limit', 'security')),
    description TEXT NOT NULL,
    ip_address TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for fast queries
CREATE INDEX IF NOT EXISTS idx_analyses_user_id ON public.analyses(user_id);
CREATE INDEX IF NOT EXISTS idx_analyses_created_at ON public.analyses(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_detection_results_analysis_id ON public.detection_results(analysis_id);
CREATE INDEX IF NOT EXISTS idx_forensic_analysis_analysis_id ON public.forensic_analysis(analysis_id);
CREATE INDEX IF NOT EXISTS idx_reports_analysis_id ON public.reports(analysis_id);
CREATE INDEX IF NOT EXISTS idx_security_logs_created_at ON public.security_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_security_logs_event_type ON public.security_logs(event_type);

-- ============================================================================
-- Row-Level Security (RLS) Policies for Role-Based Access Control
-- ============================================================================
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.detection_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.forensic_analysis ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.security_logs ENABLE ROW LEVEL SECURITY;

-- Users can read their own profile; admins can read/update all profiles
CREATE POLICY "Users read own profile" ON public.users
    FOR SELECT USING (auth.uid() = user_id OR EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.role = 'admin'));

-- Users can manage their own analyses; admins can view all
CREATE POLICY "Users manage own analyses" ON public.analyses
    FOR ALL USING (auth.uid() = user_id OR EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.role = 'admin'));

CREATE POLICY "Users view own detection results" ON public.detection_results
    FOR SELECT USING (EXISTS (SELECT 1 FROM public.analyses a WHERE a.analysis_id = detection_results.analysis_id AND (a.user_id = auth.uid() OR EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.role = 'admin'))));

CREATE POLICY "Users view own forensics" ON public.forensic_analysis
    FOR SELECT USING (EXISTS (SELECT 1 FROM public.analyses a WHERE a.analysis_id = forensic_analysis.analysis_id AND (a.user_id = auth.uid() OR EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.role = 'admin'))));

CREATE POLICY "Users view own reports" ON public.reports
    FOR SELECT USING (EXISTS (SELECT 1 FROM public.analyses a WHERE a.analysis_id = reports.analysis_id AND (a.user_id = auth.uid() OR EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.role = 'admin'))));

-- Only admins can view security logs
CREATE POLICY "Admins view security logs" ON public.security_logs
    FOR SELECT USING (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.role = 'admin'));

-- Supabase Storage Bucket creation (run in Supabase SQL editor)
INSERT INTO storage.buckets (id, name, public)
VALUES ('media-analyses', 'media-analyses', FALSE)
ON CONFLICT (id) DO NOTHING;
